"""Find installed aircraft and read their real controls, the way DCS itself does."""
import json
import re
from pathlib import Path

from . import aircraft
from .lua import Lua, LuaError, Table, load_data, to_py, tostr

ICOMMANDS = json.loads((Path(__file__).parent / "data" / "icommands.json").read_text("utf8"))

# The numbers come from DCS's own command list; they are the same in every aircraft.
ROLE_ACTIONS = {2001: "pitch", 2002: "roll", 2003: "rudder", 2004: "thrust", 2005: "thrust_left", 2006: "thrust_right",
                2087: "collective", 2101: "brake", 2112: "brake_left", 2113: "brake_right",
                2013: "pitch", 2014: "roll", 2015: "rudder"}
# Some makers use their own numbers. Then we go by name, and say so in the preview.
ROLE_NAMES = [
    ("nozzle", r"nozzle.*(axis|lever|rotation|control)|^nozzles?$"),
    ("thrust_left", r"^(thrust|throttle)s?\W*(lever\W*)?(left|l|1)\b|^left (throttle|thrust)|^(throttle|thrust) \(left\)"),
    ("thrust_right", r"^(thrust|throttle)s?\W*(lever\W*)?(right|r|2)\b|^right (throttle|thrust)|^(throttle|thrust) \(right\)"),
    ("thrust_left", r"power levers?\W*(left|l|1)\b|left (engine )?power lever"),
    ("thrust_right", r"power levers?\W*(right|r|2)\b|right (engine )?power lever"),
    ("thrust", r"^(thrust|throttle)( axis| - axis| lever| both| \(both\)| \(analog\))?$|^flight control throttle"),
    ("brake_left", r"^(wheel |gear )?brakes?,? \(?left\)?( \(analog\)| - axis)?$|^left (wheel )?brake$"),
    ("brake_right", r"^(wheel |gear )?brakes?,? \(?right\)?( \(analog\)| - axis)?$|^right (wheel )?brake$"),
    ("brake", r"^wheel brakes?( lever| - axis)?$"),
    ("pitch", r"^pitch$"), ("roll", r"^roll$"), ("rudder", r"^rudder$|^yaw$"),
]


def read(path):
    raw = Path(path).read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("cp1251", "replace")


def safe_unit(name):
    return re.sub(r'[*/?<>|\\:"]', "", name)


def strip_comments(s):
    return re.sub(r"--\[\[.*?\]\]|--[^\n]*", "", s, flags=re.S)


def find_modules(install, saved):
    """({profile name: input folder}, [names of mods we leave alone])."""
    out, skipped = {}, set()
    modules = aircraft.bought(Path(install)) if install else set()
    for root, from_dcs in ((Path(install) / "Mods/aircraft" if install else None, True),
                           (Path(install) / "CoreMods/aircraft" if install else None, True),
                           (Path(saved) / "Mods/aircraft" if saved else None, False)):
        if not root or not root.is_dir():
            continue
        for entry in sorted(root.glob("*/entry.lua")):
            try:
                s = strip_comments(read(entry))
            except OSError:
                continue
            uid = re.search(r"""update_id\s*=\s*["'](.+?)["']""", s)
            for block in re.finditer(r"InputProfiles\s*=\s*\{(.*?)\}", s, re.S):
                for name, sub in re.findall(r"""\[\s*["'](.+?)["']\s*\]\s*=\s*current_mod_path\s*\.\.\s*["'](.+?)["']""",
                                            block.group(1)):
                    folder = entry.parent / sub.strip("/\\")
                    if aircraft.NOT_AIRCRAFT.search(name) or not (folder / "joystick").is_dir():
                        continue
                    if not aircraft.supported(name, uid and uid.group(1), from_dcs, modules):
                        skipped.add(name)
                    elif name not in out:
                        out[name] = folder
    return out, sorted(skipped - set(out), key=str.lower)


def default_assignments(install):
    base = {"default": {"pitch": "JOY_Y", "roll": "JOY_X", "rudder": "JOY_RZ", "thrust": "JOY_Z", "fire": "JOY_BTN1"}}
    try:
        _, r = load_data(read(Path(install) / "Scripts/Input/DefaultAssignments.lua"))
        return r or base
    except (OSError, LuaError, TypeError):
        return base


def template_name(device):
    """'Stick {GUID}' -> 'Stick', keeping odd trailing spaces some makers have."""
    return re.sub(r"^(.*)\s\{.*\}", r"\1", device)


def load_profile(folder, device, install, saved=None):
    """Run a module's joystick layout for one device. Returns (axis, key, template_diff).

    axis and key are {hash: {name, category, combos, ...}}; the hashes are DCS's own ids.
    """
    install = Path(install).resolve()
    folder = Path(folder).resolve()
    allowed = [install] + ([Path(saved).resolve()] if saved else [])
    defaults = default_assignments(install)
    wizard = {}
    if saved:
        try:
            _, wizard = load_data(read(Path(saved) / "Config/Input/wizard.lua"))
        except (OSError, LuaError):
            pass
    template = template_name(device)
    mine = defaults.get(template) or defaults["default"]
    if not isinstance(wizard, dict):
        wizard = {}

    def lua_table(v):
        return Table({k: lua_table(x) for k, x in v.items()}) if isinstance(v, dict) else v

    def assign(role=None):
        w = (wizard.get(device) or {}).get(role)
        a = w if isinstance(w, dict) and w.get("key") else mine.get(role)
        if a is None:
            return [None]
        return [Table({1: lua_table(a if isinstance(a, dict) else {"key": a})})]

    def multi():
        c, l, r = assign("thrust")[0], assign("thrust_left")[0], assign("thrust_right")[0]
        return [None, l, r] if (l and r) or not c else [c, None, None]

    def resolve(path):
        p = Path(str(path).replace("\\", "/"))
        p = (p if p.is_absolute() else install / p).resolve()
        if not any(p.is_relative_to(a) for a in allowed):
            raise LuaError("file outside the DCS folders")
        return p

    def execute(path, joy_folder):
        p = resolve(path)
        old = L.g.get("folder")
        L.g.set("folder", str(joy_folder).replace("\\", "/").rstrip("/") + "/")
        try:
            return L.run(read(p))
        except OSError:
            raise LuaError(f"missing file {p.name}")
        finally:
            L.g.set("folder", old)

    def loadfile(path, *_):
        try:
            src = read(resolve(path))
        except (OSError, LuaError) as e:
            return [None, str(e)]
        return [lambda *a: L.run(src, a)]

    def join(to, src):
        for v in src.array():
            to.set(to.length() + 1, v)
        return [to]

    def ignore(cmds, feats):
        bad = set(feats.array())
        keep = [c for c in cmds.array()
                if not (isinstance(c.get("features"), Table) and bad & set(c.get("features").array()))]
        cmds.h = {i + 1: c for i, c in enumerate(keep)}

    L = Lua({"_": lambda s=None, *a: [s], "defaultDeviceAssignmentFor": assign, "deviceName": device,
             "MultiEngineDefaultDeviceAssignmentForThrust": multi, "defaultFFB": lambda: [Table()],
             "external_profile": lambda f, d=None: execute(f, d or L.g.get("folder")),
             "dofile": lambda f: execute(f, L.g.get("folder")), "loadfile": loadfile, "join": join,
             "ignore_features": ignore, "require": lambda *a: [Table()]}, fallback=ICOMMANDS.get)
    joy = folder / "joystick"
    own = joy / (template + ".lua")
    r = execute(own if own.is_file() else joy / "default.lua", joy)
    if not r or not isinstance(r[0], Table):
        raise LuaError("layout did not return a table")
    prof = to_py(r[0])
    tdiff = {}
    if (joy / (template + ".diff.lua")).is_file():
        tdiff = load_data(read(joy / (template + ".diff.lua")))[1] or {}
    return (_commands(prof.get("axisCommands"), axis_hash), _commands(prof.get("keyCommands"), key_hash), tdiff)


def axis_hash(c):
    return None if c.get("action") is None else f"a{tostr(c['action'])}cd{tostr(c.get('cockpit_device_id'))}"


def key_hash(c):
    if c.get("down") is None and c.get("pressed") is None and c.get("up") is None:
        return None
    return "".join(p + tostr(c.get(k)) for p, k in (
        ("d", "down"), ("p", "pressed"), ("u", "up"), ("cd", "cockpit_device_id"),
        ("vd", "value_down"), ("vp", "value_pressed"), ("vu", "value_up")))


def _commands(cmds, hasher):
    out = {}
    for _, c in sorted((cmds or {}).items(), key=lambda x: str(x[0]).zfill(6)):
        if not isinstance(c, dict):
            continue
        h = hasher(c)
        if not h or not c.get("name"):
            continue
        cat = c.get("category")
        combos = c.get("combos") or {}
        if h in out:
            continue
        out[h] = {"name": c["name"], "category": ", ".join(str(x) for x in cat.values()) if isinstance(cat, dict) else cat or "",
                  "action": c.get("action"), "combos": [clean(x) for x in combos.values() if isinstance(x, dict) and x.get("key")]}
    return out


def clean(combo):
    c = {"key": combo["key"]}
    if combo.get("reformers"):
        c["reformers"] = combo["reformers"]
    if combo.get("filter"):
        c["filter"] = combo["filter"]
    return c


def find_roles(axis):
    """{role: (hash, sure)}. 'sure' is False when we had to go by the name."""
    out = {}
    for h, c in axis.items():
        r = ROLE_ACTIONS.get(c["action"])
        if r == "collective" and re.search("nozzle", c["name"], re.I):
            r = "nozzle"                          # the Harrier uses DCS's collective for its nozzles
        if c["action"] in (2013, 2014, 2015) and not c["name"].startswith("Flight Control"):
            continue
        if r and h.endswith("cdnil") and r not in out:
            out[r] = (h, True)
    for role, rx in ROLE_NAMES:
        if role in out:
            continue
        # a module with one kind of thrust axis does not need the other kind guessed
        if role.startswith("thrust") and any(k.startswith("thrust") and s for k, (_, s) in out.items()):
            continue
        for h, c in axis.items():
            if re.search(rx, c["name"].strip(), re.I) and not re.search(r"friction|camera|view", c["name"], re.I):
                out[role] = (h, False)
                break
    return out
