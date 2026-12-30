"""The local web server behind the page. Only this PC can reach it."""
import argparse
import json
import re
import secrets
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

from . import advice, aircraft, bindings, demo, options, selfsetup, view
from .devices import Devices, FakeDevices, names_from_dcs
from .lua import LuaError, dump, load_data
from .modules import find_modules, load_profile, read, safe_unit, template_name
from .store import APP, DEFAULT, Refused, Store, dcs_running, hardware

VERSION = "0.4.0"
WEB = Path(__file__).parent / "web"
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".webp": "image/webp", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml"}
GENERIC = "Any joystick {00000000-0000-0000-0000-000000000000}"
MAX_BODY = 25_000_000


class App:
    def __init__(self, store, devices, hw=None):
        self.store, self.devices, self.hw = store, devices, hw or hardware()
        self.cache = {}
        self.updater = selfsetup.Updater(VERSION, None)
        if store.demo:
            self.updater.target = None       # the demo changes nothing, itself included

    # -- modules

    def modules(self):
        return find_modules(self.store.install, self.store.saved)[0]

    def kind(self, name, axis):
        return aircraft.kind(name) or bindings.module_kind(axis)

    def layout(self, name, device):
        mods = self.modules()
        if name not in mods:
            raise Refused(f"{name} is not installed.")
        f = mods[name] / "joystick/default.lua"
        key = (name, device, str(mods[name]), f.stat().st_mtime if f.is_file() else 0)
        if key not in self.cache:
            try:
                self.cache[key] = load_profile(mods[name], device, self.store.install or mods[name], self.store.saved)
            except LuaError as e:
                raise Refused(f"The controls of {name} could not be read ({e}). Nothing was changed.")
        return self.cache[key]

    def diff_path(self, name, device):
        return self.store.saved / "Config/Input" / safe_unit(name) / "joystick" / f"{device}.diff.lua"

    def old_diff(self, name, device):
        """The user's file, or else the maker's ready-made layout that DCS would use."""
        p = self.diff_path(name, device)
        if p.is_file():
            try:
                return load_data(read(p))[1] or {}
            except LuaError as e:
                raise Refused(f"{p.name} for {name} could not be read ({e}). Nothing was changed.")
        return self.layout(name, device)[2]

    def module_list(self):
        prof, out = self.store.profile, []
        for name in sorted(self.modules(), key=str.lower):
            m = {"name": name, "title": aircraft.title(name), "use": prof["modules"].get(name, {}).get("use"), "applied": prof["modules"].get(name, {}).get("applied"),
                 "new": name not in prof["known"], "error": None, "kind": aircraft.kind(name) or "plane"}
            try:
                axis, keys, _ = self.layout(name, GENERIC)
                m["kind"] = self.kind(name, axis)
                m["has_axes"] = bool(bindings.find_roles(axis))
            except Refused as e:
                m["error"] = str(e)
            m["use"] = m["use"] or self.default_use(m["kind"])
            out.append(m)
        return out

    def default_use(self, kind):
        lv = self.store.profile["levers"]
        if lv == "both":
            return "collective" if kind == "helicopter" else "throttle"
        return lv if lv in ("collective", "throttle") else "throttle"

    def own_devices(self):
        """Connected joysticks plus those in the profile."""
        live = list(self.devices.read())
        return live, list(dict.fromkeys(live + [a["device"] for a in self.store.profile["axes"].values() if a]))

    def plan(self, names):
        """What would change. Returns (files, report)."""
        prof = self.store.profile
        if not any(prof["axes"].values()):
            raise Refused("Set up your axes first.")
        live, devs = self.own_devices()
        files, report = {}, []
        kinds = {m["name"]: m for m in self.module_list()}
        for name in names:
            if name not in kinds:
                raise Refused(f"{name} is not installed.")
            m = kinds[name]
            r = {"module": name, "title": m["title"], "use": m["use"], "devices": [], "notes": [], "error": m["error"]}
            report.append(r)
            if m["error"]:
                continue
            if not m["has_axes"]:
                r["notes"].append("This seat has no flight controls.")
                continue
            mfiles = {}
            try:
                for d in devs:
                    axis, _, _ = self.layout(name, d)
                    old = self.old_diff(name, d)
                    new, changes, notes = bindings.plan_device(axis, prof, m["use"], d, old.get("axisDiffs"))
                    r["notes"] += [n for n in notes if n not in r["notes"]]
                    if changes:
                        r["devices"].append({"device": template_name(d).strip(), "changes": changes})
                        full = dict(old)
                        full["axisDiffs"] = new
                        mfiles[self.diff_path(name, d)] = diff_text(full)
            except Refused as e:
                r["error"], r["devices"], mfiles = str(e), [], {}
            files.update(mfiles)
        return files, report

    def apply(self, names, why="Axes"):
        files, report = self.plan(names)
        if files:
            self.store.write(files, f"{why}: {', '.join(names)}")
        p = self.store.profile
        for r in report:
            if not r["error"]:
                p["modules"].setdefault(r["module"], {})["use"] = r["use"]
                p["modules"][r["module"]]["applied"] = time.strftime("%Y-%m-%d %H:%M")
                if r["module"] not in p["known"]:
                    p["known"].append(r["module"])
        self.store.save()
        return {"files": len(files), "report": report}

    def auto_new(self):
        """Set up aircraft that appeared since last time. Asks nothing it cannot know."""
        p = self.store.profile
        if not (p["auto_new"] and p["first_run_done"] and any(p["axes"].values()) and self.store.saved and self.store.install):
            return []
        todo = []
        for m in self.module_list():
            if not m["new"] or m["error"]:
                continue
            if p["levers"] == "both":
                continue                          # the page asks which lever to use
            folder = self.diff_path(m["name"], "x").parent
            if folder.is_dir() and any(folder.glob("*.diff.lua")):
                continue                          # the user already made a layout: never touch it unasked
            todo.append(m["name"])
        if todo:
            self.apply(todo, "New aircraft")
        return todo

    # -- requests

    def state(self):
        s = self.store
        out = {"version": VERSION, "demo": s.demo, "profile": s.profile, "hardware": self.hw, "note": s.note,
               "install": str(s.install or ""), "installs": [str(p) for p in s.installs],
               "saved": str(s.saved or ""), "saves": [str(p) for p in s.saves], "home": str(s.home), "update": self.updater.info(),
               "running": not s.demo and dcs_running(), "settings": options.SETTINGS, "values": None, "options_error": None,
               "glossary": json.loads((options.DATA / "glossary.json").read_text("utf8")), "doctor": [], "recommend": {}}
        size = None
        try:
            o = options.load(s.saved)
            out["values"], size = options.values(o), options.dcs_size(o)
        except (Refused, LuaError) as e:
            out["options_error"] = str(e)
        me, goal = view.describe(self.hw, s.profile, size), s.profile["goal"]
        if out["values"]:
            out["doctor"] = options.doctor(out["values"], self.hw, me)
        out["view"] = {**me, **view.summary(me, goal), "tips": view.tips(me, goal)}
        out["impact"] = view.impacts(options.SETTINGS, me, goal, self.hw)
        out["recommend"] = options.recommend(self.hw, goal, me)
        out["headsets"] = {k: {"w": h[0], "h": h[1], "rates": h[2]} for k, h in view.HEADSETS.items()}
        out["shots"] = sorted(p.name for p in (s.home / "screenshots").glob("*")) if (s.home / "screenshots").is_dir() else []
        return out

    def api_state(self, q):
        return self.state()

    def api_modules(self, q):
        return {"modules": self.module_list(), "skipped": find_modules(self.store.install, self.store.saved)[1]}

    def api_devices(self, q):
        snap = self.devices.read()
        links = {}
        for role, a in self.store.profile["axes"].items():
            if a and a["device"] not in snap:
                same = [d for d in snap if template_name(d).strip() == template_name(a["device"]).strip()]
                links[role] = same[0] if len(same) == 1 else None
        return {"devices": snap, "error": self.devices.error, "missing": links}

    def api_profile(self, b):
        p = {k: v for k, v in b.items() if k in DEFAULT}
        if "levers" in p and p["levers"] not in ("collective", "throttle", "both", "none"):
            raise Refused("Choose collective, throttle, both or neither.")
        for role, a in (p.get("axes") or {}).items():
            if a and not (isinstance(a.get("device"), str) and re.fullmatch(r"JOY_(R?[XYZ]|SLIDER[12])", a.get("key", ""))
                          and not re.search(r'[\\/:*?"<>|]', a["device"])):
                raise Refused(f"That axis is not valid: {role}")
        for k in ("goal", "display"):
            if k in p and p[k] not in (options.GOALS if k == "goal" else ("monitor", "track", "vr")):
                raise Refused("Unknown choice.")
        for k in ("screen", "headset_own"):
            v = p.get(k)
            if v and not all(isinstance(v.get(x), int) and lo <= v[x] <= hi for x, lo, hi in
                             (("w", 640, 16000), ("h", 480, 16000)) + ((("hz", 30, 540),) if k == "screen" else ())):
                raise Refused("Fill in a normal width, height and refresh rate.")
        if p.get("headset") and p["headset"] not in view.HEADSETS and p["headset"] != "Other":
            raise Refused("Unknown headset.")
        if "headset_hz" in p and not (isinstance(p["headset_hz"], int) and 0 <= p["headset_hz"] <= 240):
            raise Refused("That refresh rate is not possible.")
        for name, m in (p.get("modules") or {}).items():
            if m.get("use") not in (None, "collective", "throttle", "both"):
                raise Refused("Unknown lever choice.")
        self.store.update(p)
        return {"profile": self.store.profile}

    def api_setup(self, b):
        """Pick the DCS folders by hand."""
        from .store import is_install
        if b.get("install") and not is_install(b["install"]):
            raise Refused("That is not a DCS folder. Pick the one that has 'Mods' and 'Scripts' in it.")
        if b.get("saved") and not (Path(b["saved"]) / "Config").is_dir():
            raise Refused("That is not a DCS settings folder. It is usually Saved Games\\DCS.")
        self.store.update({k: b[k] for k in ("install", "saved") if k in b})
        return self.state()

    def api_options(self, b):
        ch = b.get("changes") or {}
        if not ch:
            raise Refused("There is nothing to change.")
        text = options.changed_text(self.store.saved, ch)
        names = [options.BY_KEY[k]["name"] for k in ch]
        self.store.write({options.path_of(self.store.saved): text}, "Graphics: " + ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else ""))
        return self.state()

    def api_preview(self, b):
        return {"report": self.plan(b["modules"])[1]}

    def api_apply(self, b):
        return self.apply(b["modules"])

    def api_seen(self, b):
        self.store.update({"known": sorted(set(self.store.profile["known"]) | set(b["modules"]))})
        return {}

    def api_module(self, q):
        name = q["name"]
        axis, keys, _ = self.layout(name, GENERIC)
        kind = self.kind(name, axis)
        out = advice.for_module(name, kind, keys)
        out["title"], out["bound"] = aircraft.title(name), {}
        for d in self.own_devices()[0]:
            try:
                _, k, _ = self.layout(name, d)
                eff = bindings.effective(k, self.old_diff(name, d).get("keyDiffs"))
            except Refused:
                continue
            for h, cs in eff.items():
                out["bound"].setdefault(h, []).extend({"device": d, "label": template_name(d).strip(), "key": c["key"], "show": bindings.show(c)} for c in cs)
        q_ = (q.get("search") or "").strip().lower()
        if q_:
            out["found"] = [{"hash": h, "name": c["name"], "category": c["category"]} for h, c in keys.items()
                            if all(w in (c["name"] + " " + c["category"]).lower() for w in q_.split())][:60]
        return out

    def api_button(self, b):
        name, d, h, key = b["module"], b["device"], b["hash"], b["key"]
        if d not in self.devices.read():
            raise Refused("That joystick is not connected.")
        if not re.fullmatch(r"JOY_BTN(\d{1,3}|_POV[1-4]_(U|D|L|R|UL|UR|DL|DR))", key):
            raise Refused("That is not a button.")
        _, keys, _ = self.layout(name, d)
        if h not in keys:
            raise Refused("This aircraft does not have that control.")
        old = self.old_diff(name, d)
        eff = bindings.effective(keys, old.get("keyDiffs"))
        cur = [c for c in eff.get(h, []) if c.get("reformers") or c["key"] != key]
        taken = [keys[x]["name"] for x, cs in eff.items() if x != h and any(c["key"] == key and not c.get("reformers") for c in cs)]
        if b.get("remove"):
            new, _ = bindings.merge(keys, old.get("keyDiffs"), {h: cur})
        else:
            if taken and not b.get("replace"):
                return {"taken": taken}
            new, _ = bindings.merge(keys, old.get("keyDiffs"), {h: cur + [{"key": key}]})
        full = dict(old)
        full["keyDiffs"] = new
        self.store.write({self.diff_path(name, d): diff_text(full)}, f"Button in {name}: {keys[h]['name']}")
        return {"ok": True}

    def api_backups(self, q):
        return {"backups": self.store.backups()}

    def api_update(self, q):
        return self.updater.info()

    def api_check(self, b):
        """Look for a new version now."""
        self.updater.run()
        return self.updater.info()

    def api_restore(self, b):
        self.store.restore(b["id"])
        return self.state()


def diff_text(d):
    d = {k: v for k, v in d.items() if v}
    return "local diff = " + dump(d) + "\nreturn diff"


class Handler(BaseHTTPRequestHandler):
    app = token = None
    restart = False
    last = time.time()
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(body)

    def ok_host(self):
        return self.headers.get("Host", "") in (f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}")

    def reply(self, fn, arg):
        try:
            self.send(200, json.dumps(fn(arg)).encode("utf8"))
        except (Refused, LuaError) as e:
            self.send(400, json.dumps({"error": str(e)}).encode("utf8"))
        except (KeyError, TypeError, ValueError, AttributeError) as e:
            traceback.print_exc()
            self.send(400, json.dumps({"error": f"Something in that request was wrong ({type(e).__name__})."}).encode("utf8"))
        except OSError as e:
            self.send(500, json.dumps({"error": f"Windows would not allow it: {e.strerror or e}"}).encode("utf8"))

    def do_GET(self):
        Handler.last = time.time()
        if not self.ok_host():
            return self.send(403, b"{}")
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        path = unquote(u.path)
        if path.startswith("/api/"):
            fn = getattr(self.app, "api_" + path[5:], None)
            if not secrets.compare_digest(self.headers.get("X-Token", ""), self.token):
                return self.send(403, b'{"error":"Open the tool again from its own window."}')
            if path[5:] not in ("state", "modules", "devices", "module", "backups", "update"):
                return self.send(404, b'{"error":"Not found"}')
            return self.reply(fn, q)
        if path.startswith("/shots/"):
            root, rel = self.app.store.home / "screenshots", path[7:]
        else:
            root, rel = WEB, path.lstrip("/") or "index.html"
        f = (root / rel).resolve()
        if not f.is_relative_to(root.resolve()) or not f.is_file() or f.suffix not in TYPES:
            return self.send(404, b"Not found", "text/plain")
        self.send(200, f.read_bytes(), TYPES[f.suffix])

    def do_POST(self):
        Handler.last = time.time()
        size = int(self.headers.get("Content-Length") or 0)
        if not 0 <= size <= MAX_BODY:
            self.close_connection = True
            return self.send(413, b'{"error":"That file is too big."}')
        body = self.rfile.read(size)
        if not self.ok_host() or not secrets.compare_digest(self.headers.get("X-Token", ""), self.token):
            return self.send(403, b'{"error":"Not allowed"}')
        path = urlparse(self.path).path
        if path == "/api/quit":
            self.send(200, b"{}")
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        elif path == "/api/restart" and self.app.updater.state == "ready":
            self.send(200, b"{}")
            Handler.restart = True
            threading.Thread(target=self.server.shutdown, daemon=True).start()
        elif path == "/api/shot":
            self.reply(self.shot, body)
        elif path in ("/api/profile", "/api/setup", "/api/options", "/api/preview", "/api/apply", "/api/seen", "/api/button", "/api/restore", "/api/check"):
            self.reply(lambda b: getattr(self.app, "api_" + path[5:])(json.loads(b)), body)
        else:
            self.send(404, b'{"error":"Not found"}')

    def shot(self, body):
        """The user's own before/after screenshot for one setting."""
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        kind = ".png" if body[:4] == b"\x89PNG" else ".jpg" if body[:2] == b"\xff\xd8" else None
        if q["key"] not in options.BY_KEY or q["slot"] not in ("a", "b") or not kind:
            raise Refused("Pick a PNG or JPG picture.")
        d = self.app.store.home / "screenshots"
        d.mkdir(parents=True, exist_ok=True)
        for old in d.glob(f"{q['key']}.{q['slot']}.*"):
            old.unlink()
        (d / f"{q['key']}.{q['slot']}{kind}").write_bytes(body)
        return {}


def main():
    ap = argparse.ArgumentParser(description=APP, allow_abbrev=False)
    ap.add_argument("--demo", action="store_true", help="try it with pretend aircraft and joysticks; touches nothing real")
    ap.add_argument("--install", help="DCS World folder")
    ap.add_argument("--saved", help=r"settings folder, usually Saved Games\DCS")
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--no-browser", action="store_true")
    ap.add_argument("--install-app", action="store_true", help="install the exe for this user without asking, then stop")
    ap.add_argument("--uninstall", action="store_true", help="remove the installed exe")
    ap.add_argument("--quiet", action="store_true", help="with --uninstall: do not ask")
    ap.add_argument("--update-now", action="store_true", help="update the exe from GitHub, then stop")
    ap.add_argument("--restarted", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if selfsetup.FROZEN:
        if a.uninstall:
            return selfsetup.uninstall(a.quiet)
        if a.install_app:
            return selfsetup.install(VERSION)
        if a.update_now:
            u = selfsetup.Updater(VERSION)
            u.run()
            sys.exit(0 if u.state in ("ready", "current") else 1)
        if selfsetup.installed():
            try:
                selfsetup.register(VERSION)
            except OSError:
                pass
        elif len(sys.argv) == 1 and selfsetup.first_choice(VERSION):
            return
    elif a.uninstall or a.install_app or a.update_now:
        sys.exit("That only works with the exe.")
    tmp = None
    if a.demo:
        tmp = tempfile.TemporaryDirectory(prefix="dcs-dummies-demo-")
        install, saved = demo.build(tmp.name)
        app = App(Store(Path(tmp.name) / "tool", saved, install, True), FakeDevices(),
                  {"gpu": "NVIDIA GeForce RTX 4070 (demo)", "vram": 12, "ram": 32, "cpu": "Demo", "width": 2560, "height": 1440, "hz": 144})
    else:
        store = Store(None, a.saved, a.install)
        app = App(store, Devices(lambda: names_from_dcs(store.saved)))
        try:
            app.auto = app.auto_new()
        except (Refused, OSError) as e:
            store.note = f"New aircraft were not set up: {e}"
        else:
            if app.auto:
                store.note = "New aircraft set up for you: " + ", ".join(app.auto)
    Handler.app, Handler.token = app, secrets.token_urlsafe(24)
    srv = ThreadingHTTPServer(("127.0.0.1", a.port), Handler)
    srv.daemon_threads = True
    url = f"http://127.0.0.1:{srv.server_port}/#{Handler.token}"
    if sys.stdout:
        print(f"{APP} {VERSION}\nOpen this page if it does not open by itself:\n{url}", flush=True)

    def watchdog():                               # stop when the page has been closed for a while
        while time.time() - Handler.last < 300:
            time.sleep(10)
        srv.shutdown()
    if selfsetup.FROZEN:
        selfsetup.clean()
    if app.updater.target and app.store.profile["auto_update"]:
        threading.Thread(target=app.updater.run, daemon=True).start()
    if not a.no_browser:
        threading.Thread(target=watchdog, daemon=True).start()
        webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    if Handler.restart:
        srv.server_close()
        selfsetup.start(app.updater.target, "--restarted")
    if tmp:
        tmp.cleanup()
