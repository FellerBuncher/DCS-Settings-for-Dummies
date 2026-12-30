import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from dummies import advice, aircraft, bindings, demo, options, selfsetup, view
from dummies.app import App
from dummies.devices import FakeDevices
from dummies.lua import Lua, LuaError, dump, load_data
from dummies.modules import find_roles, load_profile, template_name
from dummies.store import Refused, Store

STICK, THR, COL, PED = FakeDevices().snap


def ax(dev, key, **f):
    return {"device": dev, "key": key, "filter": f}


AXES = {"roll": ax(STICK, "JOY_X", curvature=[0.15]), "pitch": ax(STICK, "JOY_Y"), "rudder": ax(PED, "JOY_RZ"),
        "throttle": ax(THR, "JOY_Z"), "throttle_right": ax(THR, "JOY_RZ"), "collective": ax(COL, "JOY_Z"),
        "brake_left": ax(PED, "JOY_X"), "brake_right": ax(PED, "JOY_Y")}
HW = {"gpu": "NVIDIA GeForce RTX 4070", "vram": 12, "ram": 32, "width": 2560, "height": 1440}


class Base(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.install, self.saved = demo.build(self.t.name)
        self.app = App(Store(Path(self.t.name) / "tool", self.saved, self.install, True), FakeDevices(), HW)
        self.app.store.update({"axes": AXES, "levers": "both", "first_run_done": True})

    def tearDown(self):
        self.t.cleanup()

    def use(self, name, use):
        self.app.store.profile["modules"][name] = {"use": use}

    def bound(self, name):
        """{axis name: [(device, key)]} as DCS would see it, over all devices."""
        out = {}
        for d in FakeDevices().snap:
            axis, _, _ = self.app.layout(name, d)
            for h, cs in bindings.effective(axis, self.app.old_diff(name, d).get("axisDiffs")).items():
                out.setdefault(axis[h]["name"], []).extend((d, c["key"]) for c in cs)
        return out


class LuaTests(unittest.TestCase):
    def test_language(self):
        run = lambda s: Lua().run(s)
        self.assertEqual(run("local t={1,2,x=3} t[#t+1]=9 local s=0 for i,v in ipairs(t) do s=s+v end return s, t.x"), [12, 3])
        self.assertEqual(run("local function f(...) local a,b=... return b,a end return f(1,2)"), [2, 1])
        self.assertEqual(run("local r='' for i=3,1,-1 do r=r..i end return r, ('x.y'):gsub('%.','-')"), ["321", "x-y", 1])
        self.assertEqual(run("return 2^3^2, -2^2, 1 and nil or 'z', not nil == true"), [512, -4, "z", True])
        self.assertEqual(run("--[[ c ]] local o={n=1} function o:get(k) return self.n+k end return o:get(2)"), [3])

    def test_runaway_and_garbage_stop(self):
        with self.assertRaises(LuaError):
            Lua(max_steps=1000).run("while true do end")
        with self.assertRaises(LuaError):
            load_data("options = {{{")

    def test_text_survives(self):
        v = {"a": 'q"\\\n', "n": 1.3333333333333, "b": False, 1: {"x": -5}}
        self.assertEqual(load_data("return " + dump(v))[1], v)


class BindingTests(Base):
    def test_ids_match_dcs(self):
        axis, keys, _ = load_profile(self.app.modules()["UH-1H"], STICK, self.install, self.saved)
        self.assertEqual(axis["a2087cdnil"]["name"], "Flight Control Collective")
        self.assertEqual(axis["a3026cd3"]["name"], "Throttle")
        self.assertEqual(keys["d3001pnilu3001cd2vd1vpnilvu0"]["name"], "Force trim button")

    def test_no_doubles_in_any_module_or_choice(self):
        for name in self.app.modules():
            for use in ("collective", "throttle", "both", "throttle", "collective"):
                self.use(name, use)
                self.app.apply([name])
                b = self.bound(name)
                for axis, cs in b.items():
                    self.assertLessEqual(len(cs), 1, (name, use, axis, cs))
                all_ = [c for cs in b.values() for c in cs]
                self.assertEqual(len(all_), len(set(all_)), (name, use, b))
                self.assertEqual(b["Roll"], [(STICK, "JOY_X")])
                self.assertEqual(b["Rudder"], [(PED, "JOY_RZ")])

    def test_helicopter_choice(self):
        want = {"collective": (COL, None), "throttle": (THR, None), "both": (COL, THR)}
        for use, (lift, engine) in want.items():
            self.use("UH-1H", use)
            self.app.apply(["UH-1H"])
            b = self.bound("UH-1H")
            self.assertEqual(b["Flight Control Collective"], [(lift, "JOY_Z")])
            self.assertEqual(b.get("Throttle"), [(engine, "JOY_Z")] if engine else None, use)

    def test_planes(self):
        self.use("FA-18C_hornet", "throttle")
        self.app.apply(["FA-18C_hornet"])
        b = self.bound("FA-18C_hornet")
        self.assertEqual((b["Thrust Left"], b["Thrust Right"], b.get("Thrust")), ([(THR, "JOY_Z")], [(THR, "JOY_RZ")], None))
        self.use("F-16C_50", "collective")
        self.app.apply(["F-16C_50"])
        self.assertEqual(self.bound("F-16C_50")["Thrust"], [(COL, "JOY_Z")])
        self.assertEqual(self.bound("F-16C_50")["Wheel Brake"], [(PED, "JOY_X")])
        self.use("AV8BNA", "both")
        self.app.apply(["AV8BNA"])
        b = self.bound("AV8BNA")
        self.assertEqual((b["Thrust"], b["Nozzle Angle"]), ([(THR, "JOY_Z")], [(COL, "JOY_Z")]))

    def test_second_apply_changes_nothing(self):
        self.app.apply(["UH-1H"])
        self.assertEqual(self.app.apply(["UH-1H"])["files"], 0)

    def test_user_work_is_kept(self):
        p = self.app.diff_path("F-16C_50", THR)
        demo.put(p, 'local diff = {["axisDiffs"]={["a2012cdnil"]={["name"]="Zoom View",["added"]={[1]={["key"]="JOY_X",["reformers"]={[1]="LAlt"}}}},'
                    '["a9999cd7"]={["name"]="Gone",["added"]={[1]={["key"]="JOY_RX"}}}},["keyDiffs"]={["k"]={["name"]="Mine"}},["ffDiffs"]={["shake"]=1}}\nreturn diff')
        axis, _, _ = self.app.layout("F-16C_50", THR)
        zoom = next(h for h, c in axis.items() if c["name"] == "Zoom View")
        p.write_text(p.read_text().replace("a2012cdnil", zoom))
        self.app.apply(["F-16C_50"])
        d = load_data(p.read_text())[1]
        self.assertEqual(d["keyDiffs"], {"k": {"name": "Mine"}})
        self.assertEqual(d["ffDiffs"], {"shake": 1})
        self.assertEqual(d["axisDiffs"]["a9999cd7"]["added"][1]["key"], "JOY_RX")
        self.assertEqual(d["axisDiffs"][zoom]["added"][1]["reformers"], {1: "LAlt"})

    def test_maker_layout_is_starting_point(self):
        f = self.app.modules()["UH-1H"] / "joystick" / f"{template_name(THR)}.diff.lua"
        demo.put(f, 'local diff = {["keyDiffs"]={["d3002pnilu3002cd2vd1vpnilvu0"]={["name"]="Governor",["added"]={[1]={["key"]="JOY_BTN9"}}}}}\nreturn diff')
        self.app.apply(["UH-1H"])
        self.assertIn("keyDiffs", load_data(self.app.diff_path("UH-1H", THR).read_text())[1])

    def test_broken_file_is_not_overwritten(self):
        p = self.app.diff_path("UH-1H", STICK)
        demo.put(p, "local diff = {{{")
        r = self.app.apply(["UH-1H"])
        self.assertTrue(r["report"][0]["error"])
        self.assertEqual((r["files"], p.read_text()), (0, "local diff = {{{"))

    def test_buttons(self):
        _, keys, _ = self.app.layout("UH-1H", STICK)
        trim = next(h for h, c in keys.items() if c["name"] == "Force trim button")
        b = {"module": "UH-1H", "device": STICK, "hash": trim, "key": "JOY_BTN1"}
        self.assertEqual(self.app.api_button(b), {"taken": ["Trigger"]})
        self.app.api_button({**b, "replace": True})
        eff = bindings.effective(keys, self.app.old_diff("UH-1H", STICK)["keyDiffs"])
        self.assertEqual([keys[h]["name"] for h, cs in eff.items() if any(c["key"] == "JOY_BTN1" for c in cs)], ["Force trim button"])
        self.app.api_button({**b, "remove": True})
        self.assertNotIn(trim, bindings.effective(keys, self.app.old_diff("UH-1H", STICK).get("keyDiffs")))

    def test_new_aircraft(self):
        s = self.app.store
        s.update({"known": list(self.app.modules()), "levers": "throttle"})
        self.assertEqual(self.app.auto_new(), [])
        demo.add_module(self.install, "Mi-8MTV2", "mi-8mt", demo.CORE + demo.COLL, demo.keys("Trimmer"))
        self.assertEqual(self.app.auto_new(), ["mi-8mt"])
        self.assertEqual(self.bound("mi-8mt")["Flight Control Collective"], [(THR, "JOY_Z")])
        self.assertEqual(self.app.auto_new(), [])
        demo.add_module(self.install, "CH-47F", "CH-47F", demo.CORE + demo.COLL, "")
        s.update({"levers": "both"})
        self.assertEqual(self.app.auto_new(), [])      # must ask first

    def test_which_aircraft(self):
        mods = lambda: set(self.app.modules())
        self.assertIn("A-4E-C", mods())                                         # the one mod
        self.assertEqual(self.app.api_modules({})["skipped"], [])
        demo.add_module(self.saved, "UH-60L", "UH-60L", demo.CORE + demo.COLL, "")
        demo.add_module(self.saved, "JF-17", "JF-17", demo.CORE + demo.THRUST, "")    # a mod with an official name
        demo.add_module(self.install, "VSN_F35A", "VSN_F35A", demo.CORE + demo.THRUST, "")
        demo.add_module(self.install, "NS430", "NS430", demo.CORE, "")
        demo.add_module(self.install, "Brand-New", "Brand-New", demo.CORE + demo.THRUST, "", "BRAND-NEW")
        self.assertEqual(mods() & {"UH-60L", "JF-17", "VSN_F35A", "NS430", "Brand-New"}, set())
        self.assertEqual(self.app.api_modules({})["skipped"], ["Brand-New", "JF-17", "UH-60L", "VSN_F35A"])
        demo.put(self.install / "autoupdate.cfg", '{"modules": ["brand-new"]}')      # DCS says it is official
        self.assertIn("Brand-New", mods())
        demo.put(self.install / "autoupdate.cfg", "broken")
        self.assertNotIn("Brand-New", mods())
        demo.add_module(self.install, "Uh-1H", "UH-1H", demo.CORE + demo.COLL, "")
        demo.add_module(self.saved, "Fake", "UH-1H", demo.CORE, "")               # must not replace the real one
        self.assertIn("DCS World", str(self.app.modules()["UH-1H"]))

    def test_real_axis_names(self):
        """Names and numbers as the real aircraft have them."""
        f = lambda **ax: {r: s for r, (h, s) in find_roles({f"a{n[1:]}cd{'nil' if int(n[1:]) < 3000 else 1}": {"name": x, "action": int(n[1:]), "combos": []} for n, x in ax.items()}).items()}
        self.assertEqual(f(a2004="Thrust", a2087="Nozzle Angle"), {"thrust": True, "nozzle": True})                 # Harrier
        self.assertEqual(f(a2013="Flight Control Cyclic Pitch", a2014="Flight Control Cyclic Roll", a2015="Flight Control Rudder", a2087="Flight Control Collective"),
                         {"pitch": True, "roll": True, "rudder": True, "collective": True})                         # Gazelle
        self.assertEqual(f(a3005="Throttle (analog)", a3008="Engine RPM (analog)"), {"thrust": False})             # Spitfire, P-47, Yak
        self.assertEqual(f(a3017="Wheel Brake Left (analog)", a3020="Wheel Brake Right (analog)"), {"brake_left": False, "brake_right": False})
        self.assertEqual(f(a73="Wheel Brakes Lever"), {"brake": False})                                            # MiG-21
        self.assertEqual(f(a3038="Throttle, left engine - axis", a3041="Throttle, right engine - axis"), {"thrust_left": False, "thrust_right": False})
        self.assertEqual(f(a3041="Engine RPM / Propeller Pitch, starboard - axis", a3044="Mixture - axis"), {})

    def test_emergency_buttons_are_never_the_weapon_button(self):
        keys = {f"d{i}": {"name": n, "category": ""} for i, n in enumerate(("Emergency Stores Release Handle", "EMER STORES JETTISON Button", "Bomb Release Button"))}
        rows = {r["title"]: [c["name"] for c in r["commands"]] for r in advice.for_module("F-5E-3", "plane", keys)["rows"]}
        self.assertEqual(rows["Weapon release"], ["Bomb Release Button"])

    def test_every_aircraft_has_its_own_advice(self):
        for name, (title, kind) in aircraft.KNOWN.items():
            hit = [t for rx, (t, _) in advice.SPECIAL.items() if advice.re.search(rx, name, advice.re.I)]
            self.assertTrue(hit, title)
            a = advice.for_module(name, kind, {})
            self.assertEqual(a["intro"], hit[0])
            self.assertTrue(a["rows"], title)

    def test_module_scripts_cannot_leave_dcs(self):
        demo.put(Path(self.t.name) / "secret.lua", "return {}")
        demo.put(self.app.modules()["UH-1H"] / "joystick/default.lua", 'dofile(folder.."../../../../../../../secret.lua") return {}')
        with self.assertRaises(LuaError):
            load_profile(self.app.modules()["UH-1H"], STICK, self.install, self.saved)

    def test_name_rules(self):
        f = lambda *n: {r: s for r, (h, s) in find_roles({f"a{i}cd1": {"name": x, "action": i, "combos": []} for i, x in enumerate(n)}).items()}
        self.assertEqual(f("Throttle Left", "Throttle Right", "Throttle Friction"), {"thrust_left": False, "thrust_right": False})
        self.assertEqual(f("Throttle Designator Controller - Vertical Axis"), {})

    def test_advice(self):
        for name in self.app.modules():
            a = self.app.api_module({"name": name})
            self.assertTrue(a["rows"] and a["intro"], name)
            self.assertTrue(all(r["commands"] for r in a["rows"]))
        self.assertTrue(advice.for_module("AH-64D_BLK_II_PLT", "helicopter", {})["rows"])


class OptionTests(Base):
    def test_change_and_restore(self):
        p = options.path_of(self.saved)
        before = p.read_bytes()
        self.app.api_options({"changes": {"graphics.shadows": 2, "views.cockpit.mirrors": False}})
        v = options.values(options.load(self.saved))
        self.assertEqual((v["graphics.shadows"], v["views.cockpit.mirrors"]), (2, False))
        self.app.api_restore({"id": self.app.store.backups()[0]["id"]})
        self.assertEqual(p.read_bytes(), before)

    def test_restore_removes_new_files(self):
        self.app.apply(["UH-1H"])
        p = self.app.diff_path("UH-1H", THR)
        self.assertTrue(p.is_file())
        self.app.store.restore(self.app.store.backups()[0]["id"])
        self.assertFalse(p.is_file())

    def test_bad_values(self):
        for k, v in (("graphics.shadows", 99), ("graphics.shadows", True), ("graphics.maxFPS", "x"), ("graphics.maxFPS", float("nan")),
                     ("graphics.nope", 1), ("views.cockpit.mirrors", 1)):
            with self.assertRaises(Refused):
                options.check(k, v)

    def test_outside_folder_refused(self):
        with self.assertRaises(Refused):
            self.app.store.write({Path(self.t.name) / "x.lua": "x"}, "no")

    def views(self, hw):
        yield view.describe(hw, {"display": "monitor", "screen": {"w": 1920, "h": 1080, "hz": 60}})
        yield view.describe(hw, {"display": "track", "screen": {"w": 3840, "h": 2160, "hz": 144}})
        for name in view.HEADSETS:
            yield view.describe(hw, {"display": "vr", "headset": name})
        yield view.describe(hw, {"display": "vr", "headset": "Other", "headset_own": {"w": 3000, "h": 3000}, "headset_hz": 100})

    def test_advice_is_always_valid(self):
        for gpu, vram in (("Intel UHD", 0), ("AMD Radeon RX 7900 XTX", 24), ("NVIDIA GeForce RTX 3060", 12), ("NVIDIA GeForce GTX 1060", 6), ("NVIDIA GeForce RTX 5090", 32)):
            hw = {"gpu": gpu, "vram": vram, "ram": 32}
            for v in self.views(hw):
                for goal in options.GOALS:
                    r = options.recommend(hw, goal, v)
                    for k, x in r.items():
                        options.check(k, x)
                    vals = {s["key"]: r.get(s["key"]) for s in options.SETTINGS}
                    self.assertEqual([d["title"] for d in options.doctor(vals, hw, v) if d["level"] == "warn"], [], (gpu, goal, v))
                    self.assertTrue(view.tips(v, goal))
                    self.assertEqual(set(view.impacts(options.SETTINGS, v, goal, hw)), set(options.BY_KEY))

    def test_more_pixels_or_hz_never_costs_less(self):
        hw = {"gpu": "NVIDIA GeForce RTX 4070", "vram": 12, "ram": 32}
        words = view.WORDS

        def cost(w, h, hz, goal="balanced"):
            v = view.describe(hw, {"display": "monitor", "screen": {"w": w, "h": h, "hz": hz}})
            i = view.impacts(options.SETTINGS, v, goal, hw)
            return view.load(v, goal), sum(words.index(x) for r in i.values() for x in r if x in words)
        a, b, c, d = cost(1920, 1080, 60), cost(2560, 1440, 60), cost(3840, 2160, 60), cost(3840, 2160, 144)
        self.assertEqual(sorted([a, b, c, d]), [a, b, c, d])
        self.assertLess(a[1], d[1])
        lo = view.describe(hw, {"display": "vr", "headset": "Valve Index", "headset_hz": 90})
        hi = view.describe(hw, {"display": "vr", "headset": "Pimax Crystal Super", "headset_hz": 90})
        self.assertGreater(view.load(hi, "balanced"), 3 * view.load(lo, "balanced"))

    def test_card_names(self):
        f = lambda n: view.card_strength({"gpu": n, "vram": 8})
        self.assertEqual(f("NVIDIA GeForce RTX 4070 Ti SUPER"), (62, True))
        self.assertEqual(f("AMD Radeon(TM) RX 6800 XT"), (45, True))
        self.assertLess(f("NVIDIA GeForce RTX 4070 Laptop GPU")[0], 47)
        self.assertFalse(f("Something new")[1])

    def test_display_choices(self):
        self.app.api_profile({"display": "vr", "headset": "Pimax Crystal Light", "headset_hz": 72})
        s = self.app.state()
        self.assertEqual((s["view"]["w"], s["view"]["hz"], s["recommend"]["graphics.sync"]), (2880, 72, False))
        self.app.api_profile({"display": "track", "screen": {"w": 3440, "h": 1440, "hz": 100}})
        s = self.app.state()
        self.assertEqual((s["view"]["w"], s["view"]["fps"], s["recommend"]["graphics.maxFPS"]), (3440, 75, 75))
        for bad in ({"display": "tv"}, {"headset": "Toaster"}, {"screen": {"w": 1, "h": 1, "hz": 1}}):
            with self.assertRaises(Refused):
                self.app.api_profile(bad)

    def test_pictures_and_terms_exist(self):
        img = Path(options.__file__).parent / "web/img"
        gloss = json.loads((options.DATA / "glossary.json").read_text("utf8"))
        terms = {g["term"] for g in gloss}
        for s in options.SETTINGS:
            self.assertLessEqual(set(s["terms"]), terms)
            for n in (s["img"] or [])[:2]:
                self.assertTrue((img / f"{n}.webp").is_file(), n)
        for g in gloss:
            for n in g["img"] or []:
                self.assertTrue((img / f"{n}.webp").is_file(), n)


class UpdateTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.exe = Path(self.t.name) / selfsetup.EXE
        self.exe.write_bytes(b"MZ old")
        self.new = b"MZ new"

    def tearDown(self):
        self.t.cleanup()

    def go(self, tag="v9.0.0", digest=None, url=None, version="0.3.0", data=None, **extra):
        asset = {"name": selfsetup.EXE, "browser_download_url": url or selfsetup.FILES + tag + "/" + selfsetup.EXE,
                 "digest": digest or "sha256:" + hashlib.sha256(self.new).hexdigest()}
        rel = json.dumps({"tag_name": tag, "assets": [asset], **extra}).encode()
        u = selfsetup.Updater(version, self.exe, lambda a, limit: rel if a == selfsetup.API else data or self.new)
        u.run()
        return u.state, self.exe.read_bytes(), sorted(p.name for p in Path(self.t.name).iterdir())

    def test_update(self):
        self.assertEqual(self.go(), ("ready", b"MZ new", [selfsetup.EXE, selfsetup.EXE + ".old"]))

    def test_nothing_to_do(self):
        for kw in ({"tag": "v0.3.0"}, {"tag": "v0.2.9"}, {"tag": "nightly"}, {"prerelease": True}, {"assets": []}):
            self.assertEqual(self.go(**kw), ("current", b"MZ old", [selfsetup.EXE]), kw)
        self.assertEqual(self.go(tag="v0.10.0", version="0.9.0")[0], "ready")

    def test_bad_downloads_are_refused(self):
        page = b"<html>"
        for kw in ({"data": b"MZ tampered"}, {"digest": "none"}, {"url": "https://evil.example/x.exe"},
                   {"data": page, "digest": "sha256:" + hashlib.sha256(page).hexdigest()}):
            self.assertEqual(self.go(**kw), ("failed", b"MZ old", [selfsetup.EXE]), kw)

    def test_no_internet(self):
        def down(*a):
            raise OSError("offline")
        u = selfsetup.Updater("0.3.0", self.exe, down)
        u.run()
        self.assertEqual((u.state, self.exe.read_bytes()), ("failed", b"MZ old"))

    def test_failed_swap_puts_the_old_one_back(self):
        with self.assertRaises(OSError):
            selfsetup.swap_in(Path(self.t.name) / "missing.tmp", self.exe)
        self.assertEqual(self.exe.read_bytes(), b"MZ old")


class ServerTests(Base):
    def test_only_this_page_gets_in(self):
        import http.client
        import threading
        from http.server import ThreadingHTTPServer
        from dummies.app import Handler
        Handler.app, Handler.token = self.app, "tok"
        srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def ask(method, path, body=None, **headers):
            c = http.client.HTTPConnection("127.0.0.1", srv.server_port, timeout=10)
            c.request(method, path, body, headers)
            r = c.getresponse()
            data = r.read()
            c.close()
            return r.status, data
        try:
            t = {"X-Token": "tok"}
            self.assertEqual(ask("GET", "/api/state")[0], 403)
            self.assertEqual(ask("GET", "/api/state", **t)[0], 200)
            self.assertEqual(ask("GET", "/api/state", Host="evil.example", **t)[0], 403)
            self.assertEqual(ask("POST", "/api/options", "{}")[0], 403)
            self.assertEqual(ask("POST", "/api/options", "not json", **t)[0], 400)
            self.assertEqual(ask("GET", "/api/auto_new", **t)[0], 404)
            self.assertEqual(ask("GET", "/..%2fapp.py")[0], 404)
            self.assertEqual(ask("GET", "/shots/..%2fprofile.json")[0], 404)
            self.assertEqual(ask("POST", "/api/shot?key=graphics.shadows&slot=a", b"MZ evil", **t)[0], 400)
            self.assertEqual(ask("POST", "/api/restart", "{}", **t)[0], 404)      # nothing to restart for
            self.assertEqual(ask("GET", "/")[0], 200)
        finally:
            srv.shutdown()
            srv.server_close()


if __name__ == "__main__":
    unittest.main()
