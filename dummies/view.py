"""How much work the user's own screen or VR headset asks of this PC.

Everything here is a rough model: pixels times frames per second, held against
an estimate of how strong the graphics card is. It steers advice; it does not
predict a frame rate.
"""
import re

# name: (width per eye, height per eye, refresh rates, eye tracking usable on a PC, streams video from the PC)
HEADSETS = {
    "Meta Quest 3": (2064, 2208, [72, 80, 90, 120], False, True),
    "Meta Quest 3S": (1832, 1920, [72, 80, 90, 120], False, True),
    "Meta Quest 2": (1832, 1920, [72, 80, 90, 120], False, True),
    "Meta Quest Pro": (1800, 1920, [72, 80, 90], True, True),
    "Pico 4": (2160, 2160, [72, 90], False, True),
    "Pico 4 Ultra": (2160, 2160, [72, 90], False, True),
    "Steam Frame": (2160, 2160, [72, 80, 90, 120, 144], False, True),
    "HP Reverb G2": (2160, 2160, [60, 90], False, False),
    "Valve Index": (1440, 1600, [80, 90, 120, 144], False, False),
    "HTC Vive Pro 2": (2448, 2448, [90, 120], False, False),
    "HTC Vive Pro": (1440, 1600, [90], False, False),
    "Oculus Rift S": (1280, 1440, [80], False, False),
    "PlayStation VR2 (PC adapter)": (2000, 2040, [90, 120], False, False),
    "Bigscreen Beyond": (2560, 2560, [75, 90], False, False),
    "Bigscreen Beyond 2": (2560, 2560, [75, 90], False, False),
    "Bigscreen Beyond 2e": (2560, 2560, [75, 90], True, False),
    "Pimax Crystal": (2880, 2880, [72, 90, 120], True, False),
    "Pimax Crystal Light": (2880, 2880, [72, 90, 120], False, False),
    "Pimax Crystal Super": (3840, 3840, [72, 90], True, False),
    "Pimax Dream Air": (3840, 3552, [72, 90], True, False),
    "Pimax Vision 8K X": (3840, 2160, [75], False, False),
    "MeganeX superlight 8K": (3552, 3840, [72, 75, 90], False, False),
    "Varjo Aero": (2880, 2720, [90], True, False),
    "Varjo XR-4": (3840, 3744, [90], True, False),
}
# Rough strength at 1440p, RTX 5090 = 100. The top of the list follows published test averages;
# the rest are our estimates. Longest name wins, so "4070 Ti SUPER" is not read as "4070".
CARDS = {
    "RTX 5090": 100, "RTX 5080": 78, "RTX 5070 Ti": 70, "RTX 5070": 58, "RTX 5060 Ti": 38, "RTX 5060": 33, "RTX 5050": 22,
    "RTX 4090": 86, "RTX 4080 SUPER": 71, "RTX 4080": 70, "RTX 4070 Ti SUPER": 62, "RTX 4070 Ti": 57, "RTX 4070 SUPER": 54,
    "RTX 4070": 47, "RTX 4060 Ti": 33, "RTX 4060": 27, "RTX 4050": 20, "RTX 3090 Ti": 55, "RTX 3090": 50, "RTX 3080 Ti": 49,
    "RTX 3080": 45, "RTX 3070 Ti": 37, "RTX 3070": 35, "RTX 3060 Ti": 31, "RTX 3060": 24, "RTX 3050": 13, "RTX 2080 Ti": 33,
    "RTX 2080 SUPER": 28, "RTX 2080": 26, "RTX 2070 SUPER": 24, "RTX 2070": 21, "RTX 2060 SUPER": 20, "RTX 2060": 17,
    "GTX 1660": 14, "GTX 1650": 9, "GTX 1080 Ti": 24, "GTX 1080": 18, "GTX 1070": 15, "GTX 1060": 10, "GTX 1050": 6,
    "RX 9070 XT": 70, "RX 9070 GRE": 50, "RX 9070": 62, "RX 9060 XT": 37, "RX 7900 XTX": 73, "RX 7900 XT": 65, "RX 7900 GRE": 52,
    "RX 7800 XT": 48, "RX 7700 XT": 40, "RX 7600": 26, "RX 6950 XT": 52, "RX 6900 XT": 48, "RX 6800 XT": 45, "RX 6800": 39,
    "RX 6750 XT": 32, "RX 6700 XT": 30, "RX 6700": 27, "RX 6650 XT": 25, "RX 6600 XT": 24, "RX 6600": 21, "RX 5700 XT": 22,
    "RX 5700": 19, "RX 580": 10, "ARC B580": 31, "ARC B570": 27, "ARC A770": 26, "ARC A750": 24,
}
BASE_MP = 2560 * 1440 / 1e6
WORDS = ["none", "low", "medium", "high", "very high"]


def card_strength(hw):
    """(strength, known)"""
    name = re.sub(r"\((R|TM)\)", "", hw.get("gpu") or "", flags=re.I)
    name = " ".join(name.upper().split())
    for card in sorted(CARDS, key=len, reverse=True):
        if re.search(re.escape(card.upper()) + r"(?!\d)", name):
            return CARDS[card] * (0.7 if "LAPTOP" in name or "MOBILE" in name else 1), True
    v = hw.get("vram") or 0
    return (5 if v < 5 else 11 if v < 7 else 22 if v < 11 else 32 if v < 15 else 50), False


def clamp(x, a, b):
    return max(a, min(b, x))


def describe(hw, profile, dcs_size=None):
    """The user's display, whatever kind it is."""
    kind = profile.get("display") or "monitor"
    out = {"kind": kind}
    if kind == "vr":
        name, own = profile.get("headset") or "", profile.get("headset_own") or {}
        if name in HEADSETS:
            w, h, rates, eye, stream = HEADSETS[name]
        else:
            w, h, rates, eye, stream = own.get("w") or 2160, own.get("h") or 2160, [], False, False
        hz = profile.get("headset_hz") or (90 if 90 in rates or not rates else rates[0])
        if rates and hz not in rates:
            hz = 90 if 90 in rates else rates[0]
        # Headsets draw more than their panel has, to make up for the lens. 1.3 is a middling guess.
        out.update(name=name, w=w, h=h, hz=hz, rates=rates, eye=eye, stream=stream, chosen=bool(name), mp=2 * w * h / 1e6 * 1.3)
    else:
        s = profile.get("screen") or {}
        dw, dh = dcs_size or (0, 0)
        w, h = s.get("w") or dw or hw.get("width") or 1920, s.get("h") or dh or hw.get("height") or 1080
        out.update(w=w, h=h, hz=s.get("hz") or hw.get("hz") or 60, chosen=bool(s), mp=w * h / 1e6)
    out["strength"], out["card_known"] = card_strength(hw)
    return out


def target_fps(view, goal):
    hz = view["hz"]
    if view["kind"] == "vr":
        return hz / 2 if goal == "pretty" else hz     # half rate: the headset fills in every second frame
    share = {"smooth": 1, "balanced": .75 if view["kind"] == "track" else .6, "pretty": 0}[goal]
    return max(min(hz, 60), hz * share)


def load(view, goal, scale=1.0):
    """Work per second compared with 2560x1440 at 60 frames. Cost grows a bit slower than pixels do."""
    x = (view["mp"] * scale / BASE_MP) ** .8 * target_fps(view, goal) / 60
    return x * (1.1 if view["kind"] == "vr" else 1) * (1.05 if view.get("stream") else 1)


def headroom(view, goal, scale=1.0):
    return view["strength"] / load(view, goal, scale)


def impacts(settings, view, goal, hw):
    """{key: [word for graphics card, processor, video memory]} for this setup."""
    gpu = clamp((55 / headroom(view, goal)) ** .5, .6, 2)
    cpu = clamp(target_fps(view, goal) / 72 * (1.25 if view["kind"] == "vr" else 1), .7, 1.6)
    big = view["mp"] > 8
    mem = clamp((14 if big else 11) / max(hw.get("vram") or 4, 1), .6, 1.7)
    out = {}
    for s in settings:
        row = []
        for base, f in zip(s["impact"], (gpu, cpu, mem)):
            if base < 0:
                row.append("big gain" if -base * f >= 2.5 else "gain")
            else:
                row.append(WORDS[0] if base == 0 else WORDS[int(clamp(round(base * f), 1, 4))])
        out[s["key"]] = row
    return out


def summary(view, goal):
    """Plain numbers for the page."""
    fps, now = target_fps(view, goal), load(view, goal)
    alts = []
    if view["kind"] == "vr":
        for hz in view["rates"]:
            if hz != view["hz"]:
                alts.append((f"The same headset at {hz} Hz", load({**view, "hz": hz}, goal)))
    else:
        for w, h, n in ((1920, 1080, "1920×1080"), (2560, 1440, "2560×1440"), (3440, 1440, "3440×1440"), (3840, 2160, "3840×2160 (4K)")):
            if (w, h) != (view["w"], view["h"]):
                alts.append((f"{n} at {view['hz']} Hz", load({**view, "mp": w * h / 1e6}, goal)))
        for hz in (60, 144):
            if hz != view["hz"]:
                alts.append((f"Your resolution at {hz} Hz", load({**view, "hz": hz}, goal)))
    return {"fps": round(fps), "ms": round(1000 / fps, 1), "load": round(now, 1),
            "alternatives": [{"name": n, "times": round(x / now, 2)} for n, x in alts]}


def tips(view, goal):
    k, out = view["kind"], []
    if k == "vr":
        out += ["Set the resolution in your headset software and leave Pixel density at 1. Two resolution sliders on top of each other are hard to judge.",
                f"Every frame must be ready in {1000 / view['hz']:.1f} ms at {view['hz']} Hz. If you cannot hold that, choose a lower refresh rate, or let the headset run at half rate. A steady half beats a jumpy full rate.",
                "The processor works harder in VR. Big missions with many units slow you down even with a fast graphics card.",
                "Put 'Recenter VR' on a button you can find blind."]
        if view.get("stream"):
            out.append("Your headset gets its picture as video. Use a good USB cable, or a 5 or 6 GHz network with the PC on a network cable. Shimmer and blocks can come from the video stream, not from DCS.")
        if view.get("eye"):
            out.append("Your headset can follow your eyes. Quad views may give the biggest gain of all. Whether it works directly in DCS or needs extra software differs per headset, so look that up for yours.")
        elif view["w"] >= 2500:
            out.append("With this many pixels, try Quad views even without eye tracking. The middle stays sharp and the edges cost less.")
        if view["name"] == "HP Reverb G2":
            out.append("The Reverb G2 needs Windows Mixed Reality, which newer versions of Windows 11 no longer include. Check that before you update Windows.")
    elif k == "track":
        out += ["Your view moves all the time, so a steady frame rate matters more than a high one. Set a limit that you can always hold.",
                "Leave motion blur and depth of field off. With head tracking they smear exactly what you turn to look at.",
                "DLSS and TAA can leave a faint trail when you look around. If that bothers you, pick a higher DLSS quality, or DLAA.",
                "Set the curves in your tracking program, not in DCS. Two curves on top of each other feel odd. Make the middle calm, so that you can read gauges.",
                "Give 'centre view' and 'pause tracking' an easy button in the tracking program.",
                "Run one tracking program only: TrackIR or opentrack, not both.",
                "If you zoom with a slider, switch off zoom (forward and back) in the tracking program, or they fight.",
                "Keep sunlight and lamps away from the camera. Infrared light makes the view jump."]
    else:
        out += ["Got a G-Sync or FreeSync screen? Turn it on, and limit DCS to a few frames below your refresh rate.",
                "Always play at your screen's own resolution. If you need speed, use upscaling instead of a lower resolution.",
                "Without head tracking, put a hat switch on 'look around' and a button on 'centre view'. Head tracking is the biggest upgrade for flying on a screen."]
    if k != "vr" and view["hz"] > 100:
        out.append(f"DCS rarely fills {view['hz']} Hz in busy missions. We aim for {round(target_fps(view, goal))} frames per second and give the rest to picture quality.")
    return out
