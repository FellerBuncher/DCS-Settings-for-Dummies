"""Builds dummies/data/settings.json. Edit here, then run: python tools/make_catalog.py

Values come from DCS's own options list. 'rec' has five steps:
weakest PC, smooth, balanced, pretty, best looking. 'vr' caps the step in VR.
Impact 0-3 is a rule of thumb for (GPU, CPU, video memory), not a measurement.
view.py turns it into a cost for the user's own screen or headset.
A minus means the setting gains speed.
"""
import json
from pathlib import Path

G, S = "graphics.", []
ONOFF = [[0, "Off"], [1, "On"]]
BOOL = [[False, "Off"], [True, "On"]]
LMH = [[0, "Low"], [1, "Medium"], [2, "High"]]


def add(group, key, name, what, tip, impact, rec=None, opts=None, rng=None, vr=None, img=None, terms=()):
    S.append(dict(key=key, group=group, name=name, what=what, tip=tip, impact=impact, rec=rec, options=opts,
                  range=rng, vr=vr, img=img, terms=list(terms)))


g = "Sharpness and smooth edges"
add(g, G + "Upscaling", "Upscaling", "Draws the picture smaller and blows it up cleverly. The biggest free speed boost there is.",
    "NVIDIA RTX card: choose DLSS. Any other card: FSR. NIS is the simplest and blurriest.", [-3, 0, 1], None,
    [["OFF", "Off"], ["DLSS", "DLSS (NVIDIA RTX only)"], ["FSR", "FSR (any card)"], ["NIS", "NIS (any card)"]],
    img=["native", "dlss_quality", "Drawn at full size", "Drawn at 67% and upscaled"], terms=["DLSS", "FSR", "NIS"])
add(g, G + "DLSS_PerfQuality", "DLSS quality", "How small the picture is drawn before DLSS enlarges it: Quality 67%, Balanced 58%, Performance 50%, Ultra Performance 33%.",
    "Quality keeps cockpit text readable. Performance is really meant for 4K screens and sharp VR headsets. Only used when Upscaling is DLSS.", [3, 0, 0], None,
    [[1, "Quality"], [2, "Balanced"], [3, "Performance"], [4, "Ultra Performance"]],
    img=["dlss_quality", "dlss_ultra", "Quality (67%)", "Ultra Performance (33%)"], terms=["DLSS"])
add(g, G + "AA", "Anti-aliasing", "Removes the staircase edges on wings, wires and runways.",
    "DLAA looks best on an RTX card. MSAA is very sharp but heavy in DCS. With DLSS on, leave this off: DLSS already does it.", [3, 0, 1], None,
    [["OFF", "Off"], ["MSAA", "MSAA"], ["TAA", "TAA"], ["DLAA", "DLAA (NVIDIA RTX only)"]],
    img=["aa_off", "native", "Off", "On"], terms=["MSAA", "TAA", "DLAA"])
add(g, G + "MSAA", "MSAA strength", "How many samples MSAA takes at every edge. Only used when Anti-aliasing is MSAA.",
    "2x is enough for most people. 4x costs a lot.", [3, 0, 2], [1, 1, 1, 1, 2], [[1, "2x"], [2, "4x"]], vr=1, img=["msaa2", "native", "2x", "4x"], terms=["MSAA"])
add(g, G + "Scaling", "Upscaling size (FSR and NIS)", "How big the picture is drawn before FSR or NIS enlarges it. 0.66 means 66%.",
    "Not used by DLSS. Below 0.6 cockpit text gets hard to read.", [3, 0, 0], [0.59, 0.66, 0.66, 0.77, 0.77], rng=[0.5, 0.9, 0.01],
    img=["dlss_quality", "dlss_perf", "0.67", "0.50"], terms=["FSR", "NIS"])
add(g, G + "Sharpening", "Sharpening", "Makes a soft picture crisper. Too much gives white halos.", "Try 0.2 to 0.5 with upscaling on. Nearly free.",
    [0, 0, 0], [0.3, 0.3, 0.3, 0.2, 0.2], rng=[0, 1, 0.05], img=["dlss_perf", "sharpened", "0", "0.6"])
add(g, G + "anisotropy", "Anisotropic filtering", "Keeps runways and roads sharp where you look along them.", "Practically free on any gaming card. Set 16x and forget it.",
    [0, 0, 0], [3, 4, 4, 4, 4], [[0, "Off"], [1, "2x"], [2, "4x"], [3, "8x"], [4, "16x"]], img=["af_off", "af_on", "Off", "16x"], terms=["AF"])
g = "World"
add(g, G + "visibRange", "Visibility range", "How far away buildings, trees and units are drawn.", "Hits both processor and graphics card, most over cities. Medium is a fine first step down.",
    [3, 3, 2], ["Low", "Medium", "High", "High", "Ultra"], [["Low", "Low"], ["Medium", "Medium"], ["High", "High"], ["Ultra", "Ultra"], ["Extreme", "Extreme"]],
    vr=2, img=["vis_low", "native", "Low", "High"], terms=["LOD", "CPU-bound"])
add(g, G + "textures", "Textures", "Detail of aircraft and cockpit surfaces.", "Costs video memory, not speed, until the memory is full. Then it stutters badly.",
    [0, 0, 3], None, LMH, img=["tex_low", "native", "Low", "High"], terms=["VRAM"])
add(g, G + "terrainTextures", "Terrain textures", "Detail of the ground.", "Same story: free until your video memory is full.", [0, 0, 3], None, [["min", "Low"], ["max", "High"]],
    img=["tex_low", "native", "Low", "High"], terms=["VRAM"])
add(g, G + "clouds", "Clouds", "Quality of the 3D clouds.", "One of the heaviest settings, above all in VR and when you fly inside clouds. Low clouds look grainy.",
    [3, 0, 0], [0, 1, 1, 2, 3], [[0, "Low"], [1, "Standard"], [2, "High"], [3, "Ultra"]], vr=1, img=["clouds_low", "native", "Low", "Ultra"])
add(g, G + "water", "Water", "Waves and reflections on the sea.", "Matters over sea maps and carriers. Little effect over land.", [2, 0, 0], [0, 1, 1, 2, 2], LMH, vr=1,
    img=["water_low", "native", "Low", "High"])
add(g, G + "forestDistanceFactor", "Forest visibility", "How far away forests are drawn.", "Heavy on green maps. 0.5 is a good compromise.", [2, 1, 1], [0.3, 0.5, 0.6, 0.8, 1], rng=[0.3, 1, 0.05], vr=0.5,
    img=["trees_near", "native", "Short", "Far"])
add(g, G + "forestDetailsFactor", "Forest details", "How detailed those trees are.", "Lower it if you mostly fly high.", [2, 0, 0], [0.4, 0.6, 0.8, 1, 1], rng=[0.1, 1, 0.05])
add(g, G + "sceneryDetailsFactor", "Scenery details", "How many small buildings and objects are placed.", "Helps the processor over cities. Helicopter pilots may want it high.", [1, 2, 1], [0.6, 0.8, 1, 1, 1], rng=[0.1, 1, 0.05], terms=["CPU-bound"])
add(g, G + "clutterMaxDistance", "Grass and clutter", "How far away grass and small bushes are drawn.", "You only see it on the ground or in a low helicopter. Jet pilots: 0.", [2, 0, 0], [0, 0, 300, 600, 1000], rng=[0, 1500, 50], vr=300,
    img=["grass_off", "native", "0", "1000"])
add(g, G + "civTraffic", "Civilian traffic", "Cars and trains on the roads.", "Costs processor time and rarely noticed from a jet.", [0, 2, 0], ["", "", "low", "low", "medium"],
    [["", "Off"], ["low", "Low"], ["medium", "Medium"], ["high", "High"]], terms=["CPU-bound"])
add(g, G + "LODmult", "Object detail distance", "How soon far objects switch to a simpler shape. Lower is faster.", "Leave at 1 unless you need speed.", [1, 1, 0], [0.7, 0.9, 1, 1, 1.2], rng=[0.1, 2, 0.1], vr=1, terms=["LOD"])
add(g, G + "preloadRadius", "Preload radius", "How much of the map around you is loaded early.", "Uses normal memory. High is good with 32 GB or more: fewer hiccups. Lower it with 16 GB.", [0, 0, 0], None, rng=[100, 150000, 1000])
add(g, G + "chimneySmokeDensity", "Chimney smoke", "Smoke from chimneys.", "Pure decoration.", [1, 0, 0], [0, 2, 4, 5, 8], rng=[0, 10, 1])
g = "Light and shadow"
add(g, G + "shadows", "Shadows", "Quality of shadows from aircraft and in the cockpit.", "Heavy on both graphics card and processor. Low still shows cockpit shadows. Flat only draws a simple dark spot.",
    [3, 2, 1], [1, 2, 3, 4, 5], [[0, "Off"], [1, "Flat only"], [2, "Low"], [3, "Medium"], [4, "High"], [5, "Ultra"]], vr=2, img=["shadows_off", "native", "Off", "High"])
add(g, G + "flatTerrainShadows", "Terrain object shadows", "Shadows of trees and buildings.", "Flat is much cheaper than Default and hardly different from the air. One of the best trades in DCS.",
    [2, 2, 0], [2, 1, 1, 0, 0], [[2, "Off"], [1, "Flat"], [0, "Default (full)"]], vr=1, img=["shadows_low", "native", "Flat", "Default"])
add(g, G + "BlurFlatShadows", "Blur flat shadows", "Softens the edge of flat shadows.", "Only useful with flat shadows.", [1, 0, 0], [0, 0, 0, 1, 1], ONOFF, vr=0)
add(g, G + "secondaryShadows", "Secondary shadows", "Extra shadows from other light sources.", "Nice at night, skip it if you need speed.", [1, 0, 0], [0, 0, 0, 1, 1], ONOFF, vr=0)
add(g, G + "SSAO", "SSAO (corner shading)", "Darkens corners and gaps so things look solid.", "A subtle effect at a noticeable price. Can shimmer in VR.", [2, 0, 0], [0, 0, 0, 1, 2], [[0, "Off"], [1, "Low"], [2, "High"]], vr=0,
    img=["ao_off", "native", "Off", "On"], terms=["SSAO"])
add(g, G + "SSLR", "SSLR (screen reflections)", "Reflections on wet and shiny surfaces.", "Pretty on wet runways. Leave off in VR.", [2, 0, 0], [0, 0, 0, 1, 1], ONOFF, vr=0,
    img=["sslr_off", "native", "Off", "On"], terms=["SSLR"])
add(g, G + "SSS", "SSS (screen space shadows)", "Tiny contact shadows close to surfaces.", "Not subsurface scattering, though that shares the letters. Hard to notice in flight.", [1, 0, 0], [0, 0, 0, 0, 1], ONOFF, vr=0, terms=["SSS"])
add(g, G + "cockpitGI", "Cockpit global illumination", "Light that bounces around inside the cockpit.", "Makes the cockpit look natural. A moderate cost.", [2, 0, 0], [0, 0, 1, 1, 1], ONOFF, vr=0, terms=["GI"])
add(g, G + "volumetricLights", "Volumetric lights", "Visible light beams in fog and haze.", "Mostly seen at night and in bad weather.", [1, 0, 0], [0, 0, 1, 1, 1], ONOFF, vr=1)
g = "Effects"
add(g, G + "DOF", "DOF (depth of field)", "Blurs what is out of focus, like a camera.", "Pilots need to see everything. Off, except for making films.", [2, 0, 0], [0, 0, 0, 0, 0], [[0, "Off"], [2, "Simple"], [1, "Bokeh"]], vr=0,
    img=["native", "dof_on", "Off", "On"], terms=["DOF"])
add(g, G + "motionBlur", "Motion blur", "Smears the picture when it moves.", "Makes spotting harder. Off.", [1, 0, 0], [0, 0, 0, 0, 0], [[0, "Off"], [1, "Low"], [2, "High"]], vr=0, img=["native", "mblur_on", "Off", "On"])
add(g, G + "heatBlr", "Heat blur", "Shimmering air behind jet engines.", "Can cost a lot right behind an afterburner, for example on a carrier deck.", [2, 0, 0], [0, 0, 1, 1, 2], [[0, "Off"], [1, "Low"], [2, "High"]], vr=0)
add(g, G + "LensEffects", "Lens effects", "Dirt and sun flare, as if you look through a camera.", "Cheap, but your eyes are not a camera.", [0, 0, 0], [0, 0, 0, 2, 2], [[0, "None"], [1, "Dirt"], [2, "Flare"], [3, "Dirt and flare"]], vr=0)
add(g, G + "rainDroplets", "Rain droplets", "Drops running over the canopy.", "Only costs something when it rains.", [1, 0, 0], [0, 0, 1, 1, 2], [[0, "Off"], [1, "Low"], [2, "High"]], vr=1)
add(g, G + "canopyReflections", "Canopy reflections", "How strong the reflections on the glass are.", "A matter of taste. Lower it if glare hides your targets.", [0, 0, 0], None, rng=[0, 1, 0.1])
g = "Cockpit"
C = "views.cockpit."
add(g, C + "avionics", "Cockpit display resolution", "Sharpness of the screens in the cockpit.", "512 is readable. 1024 is sharper and costs extra for every screen.", [2, 1, 1], [0, 1, 1, 3, 3], [[0, "256"], [1, "512"], [3, "1024"]], vr=1,
    img=["mfd_256", "mfd_1024", "256", "1024"], terms=["MFD"])
add(g, C + "avionicsMFDEveryFrame", "Update displays every frame", "Refreshes all cockpit screens every single frame.", "Off is nearly always better. The screens stay fine.", [2, 2, 0], [False] * 5, BOOL, vr=False, terms=["MFD"])
add(g, C + "mirrors", "Mirrors", "Working mirrors.", "Every mirror draws the world again. You can also switch them in flight with M.", [3, 2, 1], [False, False, False, True, True], BOOL, vr=False)
add(g, C + "mirrorsResolution", "Mirror resolution", "Sharpness of the mirrors.", "512 is enough.", [1, 0, 0], [0, 0, 1, 1, 1], [[0, "256"], [1, "512"], [3, "1024"]], vr=0)
add(g, C + "mirrorsEveryFrame", "Update mirrors every frame", "Refreshes the mirrors every frame.", "Leave it off.", [2, 2, 0], [False] * 5, BOOL, vr=False)
add(g, C + "reflections", "Instrument glass reflections", "Reflections on the glass of the gauges.", "Small cost.", [1, 0, 0], [False, True, True, True, True], BOOL, vr=False)
g = "Screen"
add(g, G + "sync", "VSync", "Stops the picture tearing by waiting for your screen.", "Adds a little delay. Off if you have a G-Sync or FreeSync screen, and always off in VR.", [0, 0, 0], None, BOOL, vr=False, terms=["VSync"])
add(g, G + "maxFPS", "Frame rate limit", "DCS will not go faster than this.", "A steady 60 feels better than a jumpy 60 to 110. In VR leave it above the speed of your headset.", [0, 0, 0], None, rng=[30, 300, 5], terms=["FPS"])
add(g, G + "scaleGui", "Menu size", "Size of menus and messages.", "Handy on a 4K screen.", [0, 0, 0], None, [[1, "1"], [1.25, "1.25"], [1.5, "1.5"], [1.75, "1.75"], [2, "2"]])
add(g, G + "defaultFOV", "Default field of view", "How wide you look at the start.", "Smaller is zoomed in. Around 78 suits one screen, wider for ultrawide. Not used in VR.", [0, 0, 0], None, rng=[30, 140, 1], terms=["FOV"])
add(g, G + "outputGamma", "Gamma", "Brightness of the dark parts.", "2.2 is normal. Go lower if nights are too bright.", [0, 0, 0], None, rng=[1, 3.5, 0.1])
g = "VR"
add(g, "VR.pixel_density", "Pixel density", "Multiplies the resolution of the headset.", "The most expensive slider in VR. Leave it at 1 and set the resolution in your headset software instead.", [3, 0, 2], None, rng=[0.5, 2.5, 0.05], vr=1, terms=["PD"])
add(g, "VR.openxr_quadView", "Quad views", "Draws the middle of the view sharp and the edges rough.", "Can be a big gain with sharp headsets. Your headset must support it.", [-3, 1, 0], None, BOOL, terms=["Quad views"])
add(g, "VR.openxr_eyeGaze", "Follow my eyes", "The sharp part follows where you look.", "Only for headsets with eye tracking, together with Quad views.", [-2, 0, 0], None, BOOL, terms=["Quad views"])
add(g, "VR.enableHMDMask", "Hide unseen edges", "Skips the corners you cannot see through the lenses.", "Leave it on.", [1, 0, 0], None, BOOL, vr=True)
add(g, "VR.bloom", "Bloom in VR", "Glow around bright lights.", "Turn it off if lights look smeared.", [1, 0, 0], None, BOOL, vr=False)

T = {
    "DLSS": ["Deep Learning Super Sampling", "NVIDIA RTX cards draw a smaller picture and use AI to enlarge it. More speed for a little sharpness. Fast things, such as distant jets or cockpit numbers, can leave a faint trail called ghosting.", "native", "dlss_perf"],
    "DLAA": ["Deep Learning Anti-Aliasing", "The same AI as DLSS, but the picture is drawn at full size. Best looking edges, no speed gain: it costs a little.", "aa_off", "native"],
    "FSR": ["FidelityFX Super Resolution", "AMD's upscaler. Works on every brand of card. A bit softer than DLSS.", None, None],
    "NIS": ["NVIDIA Image Scaling", "Simple enlarging plus sharpening. Works everywhere, looks the least good.", None, None],
    "MSAA": ["Multisample Anti-Aliasing", "Looks several times at every edge to smooth it. Sharp and without ghosting, but heavy in DCS.", "aa_off", "native"],
    "TAA": ["Temporal Anti-Aliasing", "Smooths edges by mixing in earlier frames. Cheap, a bit soft, and moving things can ghost.", "aa_off", "native"],
    "AF": ["Anisotropic Filtering", "Keeps surfaces sharp when you look along them, like a runway on approach.", "af_off", "af_on"],
    "SSAO": ["Screen Space Ambient Occlusion", "Darkens corners and gaps where little light gets in.", "ao_off", "native"],
    "SSLR": ["Screen Space Local Reflections", "Reflects what is already on your screen in water and shiny surfaces. Things outside the picture cannot be reflected.", "sslr_off", "native"],
    "SSS": ["Screen Space Shadows", "Small shadows worked out from what is on screen. Elsewhere SSS can also mean subsurface scattering, light shining through skin.", None, None],
    "GI": ["Global Illumination", "Light that bounces off things and lights up other things.", None, None],
    "DOF": ["Depth Of Field", "Camera-style blur of whatever is not in focus.", "native", "dof_on"],
    "LOD": ["Level Of Detail", "Far objects get a simpler shape to save work. You may see them 'pop' when they change.", "vis_low", "native"],
    "FPS": ["Frames Per Second", "How many pictures you see each second. 60 is smooth on a screen. VR wants 72 to 90, or half of that with help from the headset.", None, None],
    "VRAM": ["Video memory", "The memory on your graphics card. If it is full, DCS stutters hard. Textures are the main user.", "tex_low", "native"],
    "CPU-bound": ["Waiting for the processor", "The processor is the slow part. Lowering resolution does not help then. Fewer units, less traffic and less scenery do.", None, None],
    "VSync": ["Vertical Sync", "Waits for the screen so the picture does not tear.", None, None],
    "FOV": ["Field Of View", "How wide you see, in degrees.", None, None],
    "MFD": ["Multi-Function Display", "The screens in a modern cockpit.", "mfd_256", "mfd_1024"],
    "PD": ["Pixel Density", "Multiplies the resolution of a VR headset. 1.2 already means 44% more pixels.", None, None],
    "Quad views": ["Foveated rendering", "Sharp where you look, rough at the edges, so less work in VR.", None, None],
    "Head tracking": ["TrackIR, opentrack", "A camera follows your head, usually with infrared light. Turn your head a little and the view turns a lot.", None, None],
    "Hz": ["Refresh rate", "How many times per second your screen or headset can show a new picture. More frames than that are wasted.", None, None],
    "Reprojection": ["ASW, motion smoothing", "The headset invents every second frame. Smooth, but fast jets and propellers can wobble.", None, None],
    "HOTAS": ["Hands On Throttle And Stick", "All important switches sit on the stick and throttle, so you never let go.", None, None],
    "Collective": ["Helicopter lever, left hand", "Lifts the helicopter by turning all rotor blades at once. It is not a throttle: engine power usually follows by itself.", None, None],
    "Cyclic": ["Helicopter stick", "Tilts the rotor, so the helicopter leans and moves that way.", None, None],
    "TDC": ["Throttle Designator Controller", "The small stick under your finger that moves the radar or targeting cursor. Called TDC in the Hornet, cursor or slew elsewhere.", None, None],
    "TMS / DMS / CMS": ["Target, Display and Countermeasures switches", "Three four-way hats on the stick of the F-16 and A-10C. TMS picks targets, DMS changes displays, CMS throws chaff and flares.", None, None],
    "SCS": ["Sensor Control Switch", "Hornet hat that tells the aircraft which screen you want to control.", None, None],
    "Deadzone": ["Dead area in the middle", "Small movements around the centre are ignored. Use a little if your aircraft drifts with your hands off.", None, None],
    "Curve": ["Curvature", "Makes the stick calmer near the middle and quicker near the ends. 10 to 20 helps short desk sticks. 0 for long ones.", None, None],
    "Saturation": ["Saturation", "Limits how far an axis goes.", None, None],
    "Slider": ["Slider mode", "For an axis that starts at one end, not in the middle.", None, None],
    "Detent": ["Afterburner or idle notch", "The click you feel on some throttles. Some modules let you match it in their Special options.", None, None],
    "Modifier": ["Shift key for your joystick", "Hold one button and all others get a second job.", None, None],
    "POV": ["Hat switch", "The small mini-stick on top of a joystick with up to eight directions.", None, None],
    "FFB": ["Force Feedback", "A stick with motors, so you feel the forces.", None, None],
}
out = Path(__file__).parent.parent / "dummies/data"
(out / "settings.json").write_text(json.dumps(S, indent=1, ensure_ascii=False), "utf8")
(out / "glossary.json").write_text(json.dumps(
    [dict(term=k, long=v[0], text=v[1], img=[v[2], v[3]] if v[2] else None) for k, v in sorted(T.items(), key=lambda x: x[0].lower())],
    indent=1, ensure_ascii=False), "utf8")
print(len(S), "settings,", len(T), "terms")
