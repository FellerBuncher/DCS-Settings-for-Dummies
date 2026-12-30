"""What to put on which button, per aircraft.

'find' is a search pattern for the real command names in the installed module,
so the tool can show and set the exact control.
"""
import re

MUST, GOOD, NICE = 1, 2, 3
COMMON = [
    ("Trim, four directions", "Hat on top of the stick", MUST, "Takes the pressure off your hand. You use it all flight.", r"\btrim(mer)?\b.*(up|down|left|right|push|pull|nose|wing|climb|descend)"),
    ("Wheel brake", "Paddle, or toe pedals", MUST, "Not needed if your pedals have toe brakes.", r"^wheel brakes?( -)?( on.*)?$|wheel brake.*both"),
    ("Talk on the radio", "Throttle, thumb", MUST, "Opens the radio menu, for example for the tower.", r"communication menu|call radio menu|push.to.talk|\bPTT\b|comm switch|radio trigger|mic (switch|button)"),
    ("Landing gear", "Throttle base or a panel", GOOD, "G on the keyboard also works.", r"landing gear.*(up|down)|^gear (lever|handle)"),
    ("Zoom the view", "A spare axis or hat", GOOD, "Helps to read displays and spot aircraft.", r"zoom (in|out)"),
    ("Reset VR view", "Any button you can find blind", GOOD, "Only for VR.", r"recenter|center (vr|view)|vr.*(center|reset)"),
]
JET = [
    ("Gun trigger", "Trigger", MUST, "", r"(gun|cannon).*(trigger|fire)|trigger.*(second|2nd|gun|fire)|^trigger"),
    ("Weapon release", "Red button, stick thumb", MUST, "Bombs and most missiles.", r"weapons? release|pickle|bomb.*(release|button)|release button"),
    ("Speed brake", "Throttle, thumb slider", MUST, "", r"speed ?brake|air ?brake"),
    ("Flares and chaff", "Where your thumb already is", MUST, "You need this without looking.", r"dispens|chaff|flare|countermeasure|\bcms\b|\bcmd"),
    ("Flaps", "Throttle base", GOOD, "", r"\bflaps?\b"),
]
HELI = [
    ("Force trim", "Stick, top hat pressed or index finger", MUST, "The most important helicopter button: it holds the stick where it is.", r"force trim|trimmer|trim(mer)? button|cyclic.*trim"),
    ("Fire weapon", "Trigger", MUST, "", r"^(?!.*radio).*(trigger|weapon.*(release|fire|launch)|fire (gun|weapon|rocket)|armament fire)"),
    ("Flares", "Stick, pinky or thumb", MUST, "", r"flare|chaff|dispens|countermeasure"),
    ("Autopilot or hover hold", "Stick hat", GOOD, "Lets you look down at your systems.", r"autopilot|hold mode|hover"),
    ("Collective brake or friction", "Collective, index finger", GOOD, "Holds the collective where you leave it, if the helicopter has one.", r"collective.*(brake|friction|clutch)|friction.*collective"),
]
PROP = [
    ("Guns", "Trigger", MUST, "", r"(gun|cannon|weapon|mg).*(fire|trigger|button)|^fire|trigger"),
    ("Flaps", "Throttle side", MUST, "", r"\bflaps?\b"),
    ("Drop bombs or rockets", "Stick thumb", GOOD, "", r"bomb|rocket|release"),
    ("Propeller speed", "Second lever or rotary", MUST, "An axis is best. Wrong rpm breaks engines.", r"(propeller|prop|rpm|governor)"),
    ("Radiator", "Rotary or two buttons", GOOD, "Watch the temperature on hot days.", r"radiator|coolant|oil cooler"),
    ("Tail wheel lock", "Any button", NICE, "Keeps you straight on take-off.", r"tail ?wheel"),
]
SPECIAL = {
    r"FA-18C": ("The Hornet is flown with thumbs: three hats matter most.", [
        ("Sensor Control Switch, four ways", "Stick, lower hat", MUST, "Chooses which display you control.", r"^Sensor Control Switch"),
        ("Weapon select, four ways", "Stick, side hat", MUST, "Forward Sparrow, down Sidewinder, right AMRAAM, back gun.", r"weapon select|Select (Sparrow|Sidewinder|AMRAAM|Gun)"),
        ("TDC move and press", "Throttle mini-stick", MUST, "Moves the cursor. An axis is nicer: set that one in DCS itself.", r"Throttle Designator Controller"),
        ("Undesignate and nose wheel steering", "Stick, pinky", MUST, "Also gives sharper steering on the ground.", r"undesignate|nose ?wheel steer"),
        ("Cage/Uncage", "Throttle, index finger", GOOD, "Seeker lock, and cages the HUD.", r"Cage/Uncage Button"),
        ("Arresting hook", "Panel or spare button", GOOD, "Carrier landings.", r"Arresting Hook Handle")]),
    r"F-16C": ("Copy the real stick: four hats, each with a clear job.", [
        ("TMS, four ways", "Stick, right hat", MUST, "Up locks a target, down lets go.", r"\bTMS\b"),
        ("DMS, four ways", "Stick, lower hat", MUST, "Switches displays.", r"\bDMS\b"),
        ("CMS, four ways", "Stick, left hat", MUST, "Chaff and flares.", r"\bCMS\b"),
        ("Dogfight / missile override", "Throttle, three-way switch", MUST, "Jumps straight to gun or missile mode.", r"dogfight|\bDOG"),
        ("Radar cursor", "Throttle mini-stick", MUST, "", r"cursor|RDR.*(enable|x|y)"),
        ("Nose wheel steering / refuel release", "Stick, pinky", MUST, "Without it you cannot steer on the ground.", r"NWS|nose ?wheel")]),
    r"A-10C": ("Lots of hats. Start with TMS, DMS and slew, add the rest later.", [
        ("TMS, four ways", "Stick, upper right hat", MUST, "Marks a target.", r"\bTMS\b"),
        ("DMS, four ways", "Stick, lower left hat", MUST, "Zoom and next target.", r"\bDMS\b"),
        ("Coolie hat, four ways", "Throttle, thumb", MUST, "Chooses the display in control.", r"coolie"),
        ("Slew", "Throttle mini-stick", MUST, "Moves the targeting pod.", r"slew"),
        ("China hat", "Throttle, thumb slider", GOOD, "Slaves sensors together.", r"china"),
        ("Master mode", "Stick button", GOOD, "Cycles the HUD modes.", r"master mode")]),
    r"AH-64D.*(CPG|Copilot)": ("The front seat works with the hand grips of the big display. A gamepad or second stick helps.", [
        ("Sight select, four ways", "Stick or collective hat", MUST, "HMD or TADS.", r"sight select"),
        ("Laser", "Trigger, first stage", MUST, "", r"LRFD|laser"),
        ("Weapon action switch", "Hat", MUST, "Gun, rockets, missiles.", r"weapons? action"),
        ("Sight manual tracker", "Mini-stick, on two axes", MUST, "Moves the TADS.", r"manual tracker|MAN TRK")]),
    r"AH-64D": ("Force trim first. Then weapon action and the helmet symbology.", [
        ("Force trim / hold mode, four ways", "Stick, top hat", MUST, "Up is force trim release, left attitude hold, right altitude hold.", r"Force Trim/Hold Mode"),
        ("Weapon action switch, four ways", "Stick, second hat", MUST, "Up gun, left rockets, right missiles.", r"Weapons Action Switch"),
        ("Trigger, both stages", "Trigger", MUST, "The second stage overrides safety limits.", r"Weapons Trigger Switch"),
        ("Symbology select", "Stick hat", GOOD, "Hover, transition and cruise pages in your eye piece.", r"Symbology Select"),
        ("Cursor", "Collective mini-stick", GOOD, "For the displays.", r"Cursor (Controller|Enter)"),
        ("Tail wheel lock", "Collective button", GOOD, "Lock it before a rolling take-off.", r"Tail Wheel")]),
    r"UH-1H": ("Simple and honest: trim, trigger, radio.", [
        ("Force trim", "Stick thumb", MUST, "Hold, move, let go.", r"force trim|trimmer|trim"),
        ("Engine rpm +/-", "Collective hat", GOOD, "The governor switch on the real collective.", r"governor|rpm"),
        ("Twist grip throttle", "An axis, if you chose 'both'", GOOD, "Fully open in flight. DCS calls this axis Throttle.", r"throttle"),
        ("Searchlight and landing light", "Collective hat", NICE, "", r"(landing|search) ?light")]),
    r"Ka-50": ("You fly and shoot alone, so the autopilot is your co-pilot.", [
        ("Trimmer", "Stick, index finger or thumb", MUST, "Press after every change of attitude, or the autopilot fights you.", r"trimmer"),
        ("Shkval slew", "Stick hat or mini-stick", MUST, "Moves the camera.", r"shkval|slew"),
        ("Uncage Shkval", "Stick button", MUST, "", r"uncage"),
        ("Lock target", "Collective or stick button", MUST, "", r"lock.*target|target.*lock"),
        ("Auto-hover", "Collective button", GOOD, "", r"hover")]),
    r"mi-8|Mi-24": ("Russian helicopters trim with one button. Give it the best place.", [
        ("Trimmer", "Stick thumb", MUST, "", r"trimmer|trim"),
        ("Wheel brake", "Stick paddle", MUST, "One lever for both wheels.", r"wheel ?brake"),
        ("Engine rpm correction", "Collective hat", GOOD, "", r"(engine|rpm|readjust|turboshaft)")]),
    r"F-14(?!.*RIO)": ("The pilot needs few buttons: Jester does the radar.", [
        ("Weapon selector", "Stick hat", MUST, "Gun, Sidewinder, Sparrow or Phoenix.", r"weapon selector|weapon select"),
        ("Jester menu", "Stick or throttle button", MUST, "Talk to your back-seater.", r"jester|crew"),
        ("Direct lift control", "Stick thumbwheel", GOOD, "Makes carrier landings much easier.", r"\bDLC\b|direct lift"),
        ("Wing sweep auto", "Throttle hat", NICE, "", r"wing sweep")]),
    r"AV8B": ("The nozzles decide everything. Give them a real lever.", [
        ("Nozzle lever", "A second lever: your collective is perfect", MUST, "Choose 'both' for this aircraft.", r"nozzle"),
        ("Sensor select", "Stick hat", MUST, "", r"sensor select"),
        ("TDC", "Throttle mini-stick", MUST, "", r"\bTDC\b"),
        ("Water switch", "Panel", NICE, "Extra thrust for a hover.", r"water")]),
    r"F-15E": ("Two people's work. Learn 'take command' first.", [
        ("Castle switch", "Stick hat", MUST, "Chooses the display in control.", r"castle"),
        ("Auto acquisition", "Stick hat", MUST, "Quick radar locks.", r"auto acq|acquisition"),
        ("Radar cursor", "Throttle mini-stick", MUST, "", r"\bTDC\b|cursor")]),
    r"F-4E": ("Old school, and Jester helps.", [
        ("Jester menu", "Throttle button", MUST, "", r"jester|crew|context"),
        ("Pinky switch", "Throttle, outer switch", MUST, "Radar, heat or gun.", r"pinky|dogfight|weapon select"),
        ("Auto-focus / nose gun", "Stick button", GOOD, "", r"auto.?acq|CAGE")]),
    r"M-2000C": ("Clean and friendly.", [
        ("Weapon system command", "Stick hat", MUST, "Quick modes.", r"weapon system command|WSC"),
        ("Magic slave", "Stick button", MUST, "", r"magic"),
        ("Radar cursor", "Throttle mini-stick", MUST, "", r"TDC|cursor")]),
}
PROPS = r"P-51|P-47|TF-51|Spitfire|Bf-109|FW-190|Mosquito|I-16|F4U|Yak-52|Christen"


def for_module(name, kind, keys):
    """List of advice rows with the module's own commands attached."""
    intro, rows = "", []
    for rx, (text, special) in SPECIAL.items():
        if re.search(rx, name, re.I):
            intro, rows = text, list(special)
            break
    prop = kind != "helicopter" and re.search(PROPS, name, re.I)
    rows += HELI if kind == "helicopter" else PROP if prop else JET
    rows += COMMON
    out, taken, claimed = [], [], set()
    for title, where, prio, why, rx in rows:
        words = set(re.findall(r"\w{4,}", title.lower()))
        if any(len(words & t) >= max(1, min(len(words), len(t))) for t in taken):
            continue                              # the aircraft's own row already covers it
        taken.append(words)
        hits = [(h, c) for h, c in keys.items() if h not in claimed and re.search(rx, c["name"], re.I)]
        if keys and not hits:
            continue                              # this aircraft does not have it
        claimed |= {h for h, _ in hits}
        out.append({"title": title, "where": where, "priority": prio, "why": why,
                    "commands": [{"hash": h, "name": c["name"], "category": c["category"]} for h, c in hits[:24]]})
    out.sort(key=lambda r: r["priority"])
    default = {"helicopter": "Start with trim, trigger and radio. The rest can wait.",
               "prop": "Engine care comes first in a warbird: propeller, radiator, flaps."}.get("prop" if prop else kind,
               "Put what you need in a fight on the stick. Put the rest on the throttle.")
    return {"intro": intro or default, "rows": out}
