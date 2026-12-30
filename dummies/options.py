"""Read, advise on and change options.lua."""
import json
import math
from pathlib import Path

from . import view as V
from .lua import dump, load_data
from .modules import read
from .store import Refused

DATA = Path(__file__).parent / "data"
SETTINGS = json.loads((DATA / "settings.json").read_text("utf8"))
BY_KEY = {s["key"]: s for s in SETTINGS}
GOALS = {"smooth": -1, "balanced": 0, "pretty": 1}


def path_of(saved):
    return saved / "Config/options.lua"


def load(saved):
    if not saved or not path_of(saved).is_file():
        raise Refused("No options.lua yet. Start DCS once, then come back.")
    g, _ = load_data(read(path_of(saved)))
    if not isinstance(g.get("options"), dict):
        raise Refused("options.lua looks damaged. DCS makes a new one if you rename it.")
    return g["options"]


def pick(o, key):
    for k in key.split("."):
        o = o.get(k) if isinstance(o, dict) else None
    return o


def values(o):
    return {**{s["key"]: pick(o, s["key"]) for s in SETTINGS}, "VR.enable": pick(o, "VR.enable")}


def dcs_size(o):
    g = o.get("graphics") or {}
    w, h = g.get("width"), g.get("height")
    return (int(w), int(h)) if isinstance(w, (int, float)) and isinstance(h, (int, float)) and w >= 640 and h >= 480 else None


def check(key, v):
    s = BY_KEY.get(key)
    if not s:
        raise Refused(f"Unknown setting: {key}")
    if s["options"]:
        for val, _ in s["options"]:
            if val == v and isinstance(val, bool) == isinstance(v, bool):
                return val
    elif isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and s["range"][0] <= v <= s["range"][1]:
        return int(v) if float(v).is_integer() else round(v, 4)
    raise Refused(f"{s['name']}: that value is not possible in DCS.")


def changed_text(saved, changes):
    o = load(saved)
    for key, v in changes.items():
        v = check(key, v)
        *parents, last = key.split(".")
        d = o
        for p in parents:
            d = d.setdefault(p, {})
        d[last] = v
    src = path_of(saved).read_bytes()
    text = "options = " + dump(o) + "\n"
    return text.replace("\n", "\r\n") if b"\r\n" in src else text


def recommend(hw, goal, view):
    """{key: value}. A sensible start, not a benchmark."""
    vr, rtx = view["kind"] == "vr", "RTX" in hw.get("gpu", "").upper()
    room = V.headroom(view, goal)
    helped = V.headroom(view, goal, .6)            # with upscaling
    native = not vr and goal != "smooth" and room >= 65
    step = sum((room if native else helped) >= x for x in (20, 40, 65, 100))
    step = max(0, min(4, step + GOALS[goal]))
    out = {}
    for s in SETTINGS:
        if s["group"] == "VR" and not vr:
            continue
        r = s["rec"][step] if s["rec"] else None
        if vr and s["vr"] is not None:
            opts = [x[0] for x in s["options"]] if s["options"] else None
            if r is None:
                r = s["vr"]
            elif opts:
                order = ["Low", "Medium", "High", "Ultra", "Extreme"] if s["key"].endswith("visibRange") else None
                cap = order[s["vr"]] if order else s["vr"]
                r = r if (order.index(r) <= order.index(cap) if order else r <= cap) else cap
                if s["key"] == "graphics.flatTerrainShadows" and step > 0:
                    r = 1                      # here a bigger number means cheaper
            else:
                r = min(r, s["vr"])
        if r is not None:
            out[s["key"]] = r
    v, big = hw.get("vram") or 0, view["mp"] > 8
    out["graphics.textures"] = 0 if v < 8 else 1 if v < 12 or (big and v < 16) else 2
    out["graphics.terrainTextures"] = "max" if v >= (16 if big else 12) else "min"
    out["graphics.preloadRadius"] = 60000 if (hw.get("ram") or 0) < 30 else 150000
    if not vr:
        # head tracking: a limit you can hold. Otherwise: no more than the screen can show.
        out["graphics.maxFPS"] = int(max(30, min(300, 5 * round((V.target_fps(view, goal) if view["kind"] == "track" else view["hz"]) / 5))))
    if native:
        out["graphics.Upscaling"], out["graphics.AA"] = "OFF", "DLAA" if rtx else "MSAA"
        out["graphics.Sharpening"] = 0
        out["graphics.MSAA"] = 1
    elif rtx:
        out["graphics.Upscaling"], out["graphics.AA"] = "DLSS", "OFF"
        # a small picture blown up from few pixels looks poor, so only go down on sharp displays
        out["graphics.DLSS_PerfQuality"] = 1 if view["mp"] < 3.5 or helped >= 40 else 2 if helped >= 20 or view["mp"] < 8 else 3
    else:
        out["graphics.Upscaling"], out["graphics.AA"] = "FSR", "TAA"
    return out


def doctor(vals, hw, view):
    """Combinations that waste speed or spoil the picture."""
    g = {"enable": None, **{k.split(".")[-1]: v for k, v in vals.items()}}
    out, display = [], view["kind"]

    def tip(level, title, text, fix=None):
        out.append({"level": level, "title": title, "text": text, "fix": fix})
    if g["Upscaling"] == "DLSS" and g["AA"] not in ("OFF", None):
        tip("warn", "Double anti-aliasing", "DLSS already smooths edges. Extra anti-aliasing costs speed for nothing.", {"graphics.AA": "OFF"})
    if (g["Upscaling"] == "DLSS" or g["AA"] == "DLAA") and hw.get("gpu") and "RTX" not in hw["gpu"].upper():
        tip("warn", "DLSS needs an RTX card", f"This PC has a {hw['gpu']}. Use FSR instead.",
            {"graphics.Upscaling": "FSR", **({"graphics.AA": "TAA"} if g["AA"] == "DLAA" else {})})
    if g["AA"] == "MSAA" and g["MSAA"] == 2 and (display == "vr" or V.headroom(view, "balanced") < 100):
        tip("warn", "MSAA 4x is very heavy", "2x looks nearly the same and is a lot faster.", {"graphics.MSAA": 1})
    v = hw.get("vram") or 0
    if g["textures"] == 2 and 0 < v < 12:
        tip("warn", "Textures may not fit", f"High textures on a {v} GB card often cause stutter.", {"graphics.textures": 1 if v >= 8 else 0})
    if g["terrainTextures"] == "max" and 0 < v < 12:
        tip("warn", "Ground textures may not fit", f"High terrain textures on a {v} GB card often cause stutter.", {"graphics.terrainTextures": "min"})
    if g["avionicsMFDEveryFrame"]:
        tip("warn", "Cockpit screens refresh every frame", "You will not see the difference, but it slows DCS down.", {"views.cockpit.avionicsMFDEveryFrame": False})
    if g["mirrorsEveryFrame"] and g["mirrors"]:
        tip("warn", "Mirrors refresh every frame", "Mirrors are expensive. Let them skip frames.", {"views.cockpit.mirrorsEveryFrame": False})
    if display == "vr" and g["sync"]:
        tip("warn", "VSync is on in VR", "The headset does its own timing.", {"graphics.sync": False})
    if display == "vr" and (g["pixel_density"] or 1) > 1.2:
        tip("warn", "High pixel density", "Set it to 1 and raise the resolution in your headset software if you have speed left.", {"VR.pixel_density": 1})
    if display == "vr" and any(g[k] for k in ("SSAO", "SSLR", "DOF", "motionBlur")):
        tip("warn", "Screen effects in VR", "These cost a lot in VR and can look different in each eye.",
            {"graphics." + k: 0 for k in ("SSAO", "SSLR", "DOF", "motionBlur") if g[k]})
    if display == "track" and (g["DOF"] or g["motionBlur"]):
        tip("warn", "Blur while you look around", "Depth of field and motion blur smear the view when your head moves.",
            {"graphics." + k: 0 for k in ("DOF", "motionBlur") if g[k]})
    if g["maxFPS"] and g["maxFPS"] < view["hz"] and (display == "vr" or g["maxFPS"] < 60):
        tip("warn", "Frame limit is too low", f"DCS stops at {g['maxFPS']} frames per second, but your {'headset' if display == 'vr' else 'screen'} shows {view['hz']}.",
            {"graphics.maxFPS": min(300, 5 * -(-(view["hz"] + (30 if display == "vr" else 0)) // 5))})
    if display == "vr" and g["enable"] is False:
        tip("info", "VR is off in DCS", "You chose VR here, but DCS starts on the screen. Switch it on in DCS under Options, VR.")
    if (g["anisotropy"] or 0) < 3:
        tip("info", "Sharper runways for free", "Anisotropic filtering costs almost nothing.", {"graphics.anisotropy": 4})
    return out
