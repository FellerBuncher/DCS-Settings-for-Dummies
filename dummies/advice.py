"""What to put on which button, per aircraft.

'find' is a search pattern for the real command names in the installed module,
so the tool can show and set the exact control.
"""
import re

MUST, GOOD, NICE = 1, 2, 3
NV = r"^(?!.*(VOIP|VoIP)).*"                     # DCS's own voice chat buttons are a different thing
COMMON = [
    ("Trim, four directions", "Hat on top of the stick", MUST, "Takes the pressure off your hand. You use it all flight.", r"\btrim(mer)?\b.*(up|down|left|right|push|pull|nose|wing|climb|descend|fwd|aft|forward)"),
    ("Wheel brake", "Paddle, or toe pedals", MUST, "Not needed if your pedals have toe brakes.", r"^wheel brakes?( -)?( on.*)?$|wheel brake.*both|^brake lever"),
    ("Talk on the radio", "Throttle, thumb", MUST, "Opens the radio menu, for example for the tower.", NV + r"(communication menu|call radio|push.to.talk|\bPTT\b|comm switch|radio trigger|mic(rophone)? (switch|button)|XMIT/ICS|transmit radio)"),
    ("Landing gear", "Throttle base or a panel", GOOD, "G on the keyboard also works.", r"landing gear.*(up|down|toggle)|^gears? (up|down|lever|handle)|^LG handle"),
    ("Zoom the view", "A spare axis or hat", GOOD, "Helps to read displays and spot aircraft.", r"zoom (in|out)"),
    ("Reset VR view", "Any button you can find blind", GOOD, "Only for VR.", r"recenter|center (vr|view)|vr.*(center|reset)"),
]
JET = [
    ("Gun trigger", "Trigger", MUST, "", r"(gun|cannon).*(trigger|fire|button)|trigger.*(second|2nd|gun|fire)|^trigger|^cannon$|fire.*\bgun"),
    ("Weapon release", "Red button, stick thumb", MUST, "Bombs and most missiles.", r"^(?!.*(emer|jettison|cover|safety)).*((weapons?|stores?) (release|fire)|WPN REL|pickle|bomb.*(release|button)|^release (button|weapons)|fire weapons|weapon launch)"),
    ("Speed brake", "Throttle, thumb slider", MUST, "", r"speed ?brake|air ?brake|spd brk"),
    ("Flares and chaff", "Where your thumb already is", MUST, "You need this without looking.", r"^(?!.*DLC).*(dispens|chaff|flare|countermeasure|\bcms\b|\bcmd)"),
    ("Nose wheel steering", "Stick, pinky", GOOD, "Without it many jets will not turn on the ground.", r"nose ?(wheel|gear).*steer|\bNWS\b"),
    ("Flaps", "Throttle base", GOOD, "", r"^(?!.*(cowl|radiator)).*\bflaps?\b"),
]
HELI = [
    ("Force trim", "Stick, top hat pressed or index finger", MUST, "The most important helicopter button: it holds the stick where it is.", r"force trim|trimmer$|trim(mer)? button|trim control$|cyclic.*trim"),
    ("Fire weapon", "Trigger", MUST, "", r"^(?!.*(radio|xmit|laser|cover|guard)).*(trigger|weapons?.*(release|fire|launch)|(release|fire) (gun|weapon|rocket)|gun fire|armament fire)"),
    ("Flares", "Stick, pinky or thumb", MUST, "", r"^(?!.*(jettison|stop)).*(flare|chaff|dispens|countermeasure|UV-26)"),
    ("Autopilot or hover hold", "Stick hat", GOOD, "Lets you look down at your systems.", r"autopilot|hold mode|hover|heading hold"),
    ("Collective brake or friction", "Collective, index finger", GOOD, "Holds the collective where you leave it, if the helicopter has one.", r"collective.*(brake|friction|clutch)|friction.*collective"),
]
PROP = [
    ("Guns", "Trigger", MUST, "", r"^(?!.*(sight|safety|charge|cover|rocket)).*((guns?|cannons?|weapon|mg|machine ?guns?).*(fire|trigger|button)|fire.*(gun|cannon)|^trigger)"),
    ("Flaps", "Throttle side", MUST, "", r"^(?!.*(cowl|radiator)).*\bflaps?\b"),
    ("Drop bombs or rockets", "Stick thumb", GOOD, "", r"^(?!.*(gear|jettison)).*(bomb|rocket|weapons? release)"),
    ("Propeller speed", "Second lever or rotary", MUST, "An axis is best: set it in DCS. Wrong rpm breaks engines.", r"(propeller|\bprop\b|\brpm\b|governor)"),
    ("Radiator and cowl flaps", "Rotary or two buttons", GOOD, "Watch the temperature on hot days.", r"radiator|coolant|oil cooler|cowl|louver"),
    ("Tail wheel lock", "Any button", NICE, "Keeps you straight on take-off.", r"tail ?wheel"),
]
FC = [  # the simple aircraft of Flaming Cliffs all use the same names
    ("Lock and unlock a target", "Stick, thumb", MUST, "", r"^target lock|^target unlock|return to search|unlock TWS"),
    ("Cannon", "Trigger", MUST, "", r"^cannon$"),
    ("Weapon release", "Red button, stick thumb", MUST, "One button for every weapon you have chosen.", r"^weapon (fire|release)"),
    ("Change weapon", "Stick button", MUST, "", r"^weapon change"),
    ("Flares and chaff", "Throttle, thumb", MUST, "Hold it when a missile comes.", r"^countermeasures"),
    ("Move the radar cursor", "Throttle mini-stick", MUST, "An axis is nicer: TDC Slew, set in DCS.", r"scan zone|target designator|IT-23.*slew"),
    ("Combat modes", "Stick hat or throttle", GOOD, "Long range, close combat and ground.", r"^\(\d\)|visual range|close air combat|air-to-ground mode"),
    ("Radar and heat sensor", "Throttle buttons", GOOD, "The heat sensor finds targets without warning them.", r"^radar on|electro-optical|laser (ranger|designator)"),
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
        ("TMS (target), four ways", "Stick, right hat", MUST, "Up locks a target, down lets go.", r"\bTMS\b|Target Management"),
        ("DMS (display), four ways", "Stick, lower hat", MUST, "Switches displays.", r"\bDMS\b|Display Management"),
        ("CMS (countermeasures), four ways", "Stick, left hat", MUST, "Chaff and flares.", r"\bCMS\b|Countermeasures Management"),
        ("Dogfight / missile override", "Throttle, three-way switch", MUST, "Jumps straight to gun or missile mode.", r"dogfight"),
        ("Radar cursor", "Throttle mini-stick", MUST, "", r"cursor|RDR.*(enable|x|y)|^ENABLE Switch"),
        ("Nose wheel steering / missile step", "Stick, pinky", MUST, "Without it you cannot steer on the ground.", r"NWS|nose ?wheel")]),
    r"^A-10C": ("Lots of hats. Start with TMS, DMS and slew, add the rest later.", [
        ("TMS (target), four ways", "Stick, upper right hat", MUST, "Marks a target.", r"\bTMS\b"),
        ("DMS (display), four ways", "Stick, lower left hat", MUST, "Zoom and next target.", r"\bDMS\b"),
        ("Coolie hat, four ways", "Throttle, thumb", MUST, "Chooses the display in control.", r"coolie"),
        ("Slew", "Throttle mini-stick", MUST, "Moves the targeting pod.", r"slew"),
        ("China hat", "Throttle, thumb slider", GOOD, "Slaves sensors together.", r"china"),
        ("Boat switch", "Throttle, three-way switch", GOOD, "Hot or cold picture for pod and Maverick.", r"boat switch"),
        ("Master mode", "Stick button", GOOD, "Cycles the HUD modes.", r"master mode")]),
    r"AH-64D.*CPG": ("The front seat works with the hand grips of the big display. A gamepad or second stick helps.", [
        ("Sight select, four ways", "Stick or collective hat", MUST, "HMD or TADS.", r"sight select"),
        ("Laser", "Trigger, first stage", MUST, "", r"LRFD|laser"),
        ("Weapon action switch", "Hat", MUST, "Gun, rockets, missiles.", r"weapons? action"),
        ("Fire", "Trigger", MUST, "The left hand grip fires what you chose.", r"weapons trigger"),
        ("Field of view", "Hat", MUST, "Zooms the TADS.", r"FOV Switch"),
        ("Image autotrack", "Button", GOOD, "Keeps the sight on a moving target.", r"AutoTrack|\bLMC\b"),
        ("George", "Hat", GOOD, "Your computer pilot.", r"George")]),
    r"AH-64D": ("Force trim first. Then weapon action and the helmet symbology.", [
        ("Force trim / hold mode, four ways", "Stick, top hat", MUST, "Up is force trim release, left attitude hold, right altitude hold.", r"Force Trim/Hold Mode"),
        ("Weapon action switch, four ways", "Stick, second hat", MUST, "Up gun, left rockets, right missiles.", r"Weapons Action Switch"),
        ("Trigger, both stages", "Trigger", MUST, "The second stage overrides safety limits.", r"Weapons Trigger Switch"),
        ("Symbology select", "Stick hat", GOOD, "Hover, transition and cruise pages in your eye piece.", r"Symbology Select"),
        ("Cursor", "Collective mini-stick", GOOD, "For the displays.", r"Cursor (Controller|Enter)"),
        ("George", "Hat", GOOD, "Your computer gunner.", r"George"),
        ("Tail wheel lock", "Collective button", GOOD, "Lock it before a rolling take-off.", r"Tail Wheel")]),
    r"(UH-1H|mi-8mt|Mi-24P|CH-47F?|SA342).*(Gun(ner)?$)|Personal Weapon": ("You only aim and shoot here. Mouse or head tracking is easiest.", [
        ("Fire", "Trigger", MUST, "", r"fire|trigger|shoot"),
        ("Aim", "Mini-stick, mouse or head tracking", MUST, "", r"(gun|aim|weapon).*(left|right|up|down)")]),
    r"UH-1H": ("Simple and honest: trim, trigger, radio.", [
        ("Force trim", "Stick thumb", MUST, "Hold, move, let go.", r"force trim|trimmer$"),
        ("Engine rpm +/-", "Collective hat", GOOD, "The governor switch on the real collective.", r"governor|rpm"),
        ("Weapon choice", "Hat or panel", GOOD, "Rockets or guns.", r"armament selector|gun selector"),
        ("Cargo hook", "Collective button", NICE, "For sling loads.", r"cargo.*hook"),
        ("Searchlight and landing light", "Collective hat", NICE, "", r"(landing|search) ?light")]),
    r"Ka-50": ("You fly and shoot alone, so the autopilot is your co-pilot.", [
        ("Trimmer", "Stick, index finger or thumb", MUST, "Press after every change of attitude, or the autopilot fights you.", r"trim control$|trimmer$"),
        ("Shkval slew", "Stick hat or mini-stick", MUST, "Moves the camera.", r"shkval.*(slew|center)|slew.*shkval"),
        ("Uncage Shkval", "Stick button", MUST, "", r"uncage"),
        ("Lock target", "Collective or stick button", MUST, "", r"lock.*target|target.*lock"),
        ("Auto-hover", "Collective button", GOOD, "", r"hover"),
        ("Collective clutch", "Collective, index finger", GOOD, "Hold it while you move the collective with altitude hold on.", r"collective clutch|collective brake"),
        ("Target frame size", "Rotary or two buttons", GOOD, "The lock works better when the frame fits the target.", r"target frame")]),
    r"Mi-24P_(operator|Aiming)": ("The front seat aims the missiles through the 9K113 sight.", [
        ("Look through the sight", "Button", MUST, "", r"9K113.*(profile|station)|OBSERV"),
        ("Fire missile", "Trigger", MUST, "", r"fire ATG|missile.*(fire|launch)"),
        ("Zoom the sight", "Hat, up and down", MUST, "", r"9K113.*zoom"),
        ("Weapon choice", "Hat or rotary", GOOD, "", r"weapon select|LNCHR")]),
    r"Mi-24P": ("Russian helicopters trim with one button. Give it the best place.", [
        ("Trimmer", "Stick thumb", MUST, "Hold, move, let go.", r"trim button|trimmer$"),
        ("Weapon choice", "Hat or rotary", MUST, "", r"weapon select"),
        ("Petrovich", "Hat", GOOD, "Your computer gunner.", r"AI (helper|wheel|menu)"),
        ("Wheel brake", "Stick paddle", MUST, "One lever for both wheels.", r"wheel ?brake"),
        ("Hover and altitude hold", "Stick or panel buttons", GOOD, "", r"autopilot.*(hover|altitude)")]),
    r"mi-8mt": ("Russian helicopters trim with one button. Give it the best place.", [
        ("Trimmer", "Stick thumb", MUST, "Hold, move, let go.", r"trim button|trimmer$"),
        ("Wheel brake", "Stick paddle", MUST, "One lever for both wheels.", r"wheel ?brake"),
        ("Engine rpm correction", "Collective hat", GOOD, "", r"readjust|turboshaft|engine.*rpm"),
        ("Release a sling load", "Collective button", NICE, "", r"cargo|sling")]),
    r"CH-47": ("A big helicopter that nearly flies itself: learn its hold modes.", [
        ("Force trim release (centering device)", "Stick, index finger", MUST, "Hold, move, let go.", r"CD REL"),
        ("Trim hat, four ways", "Stick, top hat", MUST, "Small corrections in a hover.", r"AFCS TRIM Hat"),
        ("Hold modes, four ways", "Thrust lever hat", MUST, "Height, position and slow speed hold.", r"AFCS Mode Hat|GO AROUND"),
        ("Flares and chaff", "Stick thumb", MUST, "", r"FLARE/CHAFF"),
        ("Display cursor", "Stick mini-stick", GOOD, "", r"CRSR"),
        ("Ground steering", "Rotary or an axis", GOOD, "The rear wheels steer with a knob.", r"steering"),
        ("Ramp", "Two buttons", GOOD, "", r"\bramp\b"),
        ("Cargo hooks", "Button", GOOD, "Lets go of a sling load.", r"cargo.*hook|hook.*(rel|open)")]),
    r"OH-58D Copilot": ("You run the ball on the mast: the camera and the laser.", [
        ("Move the sight", "Mini-stick, on two axes", MUST, "Set it as an axis in DCS: MMS Line of Sight.", r"line of sight|LOS slew"),
        ("Laser", "Trigger", MUST, "", r"laser"),
        ("Field of view", "Hat, up and down", MUST, "", r"MMS FOV"),
        ("Point track", "Button", MUST, "Keeps the sight on the target.", r"point.?track"),
        ("TV or heat picture", "Button", GOOD, "", r"sensor select"),
        ("Slave or manual", "Button", GOOD, "", r"slave")]),
    r"OH-58D": ("Fly low and slow, and let the copilot look.", [
        ("Force trim", "Stick, index finger", MUST, "Hold, move, let go.", r"force trim"),
        ("Fire", "Trigger", MUST, "", r"fire weapon"),
        ("Weapon choice, four ways", "Stick hat", MUST, "Left weapon, right weapon.", r"weapon select switch"),
        ("Display pages, four ways", "Stick, second hat", GOOD, "", r"display select switch"),
        ("Heading hold", "Stick button", GOOD, "", r"heading hold"),
        ("Tell the computer to hover or fly", "Collective hat", GOOD, "When you want to be the copilot.", r"pilot AI|perform hover|bob up")]),
    r"SA342": ("Very light controls. Trim often and use small movements.", [
        ("Trimmer", "Stick, index finger", MUST, "Hold, move, let go.", r"trimmer$"),
        ("Fire", "Trigger", MUST, "", r"missile launch|fire gun"),
        ("Move the sight", "Mini-stick or hat", MUST, "For the Viviane camera of the missile versions.", r"slew (up|down|left|right)|viviane"),
        ("Auto-hover", "Collective button", GOOD, "", r"auto-hover"),
        ("Slave the nose to the sight", "Button", GOOD, "", r"auto-slave")]),
    r"F-14.*RIO": ("You are the radar. The hand control unit is your main tool.", [
        ("Hand control, half and full press", "Trigger, two stages", MUST, "Half looks, full locks.", r"HCU (half|full)"),
        ("Hand control thumb wheel", "Hat, up and down", MUST, "", r"HCU (thumb|offset)"),
        ("Radar up and down", "Hat or rotary", MUST, "", r"radar elevation"),
        ("Radar left, right and width", "Hat", GOOD, "", r"radar azimuth"),
        ("Chaff and flares", "Hat, four ways", MUST, "", r"ALE-39"),
        ("IFF", "Button", GOOD, "Friend or foe.", r"friend or foe|\bIFF\b")]),
    r"F-14": ("The pilot needs few buttons: Jester does the radar.", [
        ("Weapon selector", "Stick hat", MUST, "Gun, Sidewinder, Sparrow or Phoenix.", r"weapon selector"),
        ("Jester menu", "Stick or throttle button", MUST, "Talk to your back-seater.", r"jester|^toggle menu"),
        ("Quick radar locks", "Throttle hat", MUST, "Pilot lock modes for a dogfight.", r"target designate|\bPLM\b"),
        ("Direct lift control", "Stick thumbwheel", GOOD, "Makes carrier landings much easier.", r"\bDLC\b|direct lift"),
        ("Cage / SEAM", "Throttle button", GOOD, "Sidewinder seeker.", r"cage"),
        ("Nose wheel steering", "Stick button", GOOD, "", r"nosewheel steering"),
        ("Wing sweep", "Throttle hat", NICE, "Leave it on automatic.", r"wing sweep")]),
    r"AV8B": ("The nozzles decide everything. Have a second lever? Choose 'both' for this aircraft and it turns the nozzles.", [
        ("Nozzles", "A second lever: your collective is perfect", MUST, "Buttons work too, but a lever is much better.", r"nozzle"),
        ("Sensor select, five ways", "Stick hat", MUST, "", r"sensor select"),
        ("TDC", "Throttle mini-stick", MUST, "", r"^TDC\b"),
        ("Air combat modes", "Stick, second hat", MUST, "Gun or Sidewinder.", r"A/A Mode"),
        ("Undesignate and nose wheel steering", "Stick, pinky", MUST, "", r"undesignate"),
        ("Cage/Uncage", "Throttle button", GOOD, "", r"cage/uncage"),
        ("Water switch", "Panel", NICE, "Extra thrust for a hover.", r"water")]),
    r"F-15E_WSO": ("Two hand controllers, one per hand. Give each its own hat.", [
        ("Castle switch", "Hat", MUST, "Chooses the display in control.", r"castle"),
        ("Laser", "Button", MUST, "", r"laser fire"),
        ("Trigger, half and full", "Trigger", MUST, "Designates with the pod.", r"trigger"),
        ("Coolie switch", "Hat", GOOD, "", r"coolie"),
        ("Auto acquisition", "Hat", GOOD, "", r"auto acquisition")]),
    r"F-15E": ("Two people's work. Learn 'take command' first.", [
        ("Castle switch", "Stick hat", MUST, "Chooses the display in control.", r"castle"),
        ("Auto acquisition", "Stick hat", MUST, "Quick radar locks.", r"auto acquisition"),
        ("Weapon mode", "Throttle, three-way switch", MUST, "Gun, short or medium range missile.", r"weapons/mode switch"),
        ("TDC", "Throttle mini-stick", MUST, "", r"\bTDC\b"),
        ("Coolie and boat switch", "Throttle hats", GOOD, "", r"coolie|boat switch"),
        ("Nose wheel steering", "Stick, pinky", MUST, "", r"NWS")]),
    r"F-4E.*WSO": ("Old radar, real work: the antenna stick is your main tool.", [
        ("Antenna stick", "A second stick, on two axes", MUST, "Set it as an axis in DCS: Antenna Hand Control.", r"antenna hand control.*(slew|up|down|left|right)"),
        ("Lock", "Trigger, two stages", MUST, "", r"antenna hand control.*(trigger|action)"),
        ("Challenge (friend or foe)", "Button", GOOD, "", r"challenge")]),
    r"F-4E": ("Old school, and Jester helps.", [
        ("Jester", "Throttle buttons", MUST, "Opens his menu and points him at a target.", r"jester"),
        ("Pinky switch", "Throttle, outer switch", MUST, "Radar, heat or gun.", r"pinky"),
        ("Auto acquisition / nose gear steering", "Stick button", MUST, "Locks what is in front of you. Steers on the ground.", r"auto acquisition"),
        ("Cage", "Throttle button", GOOD, "Boresight for a dogfight.", r"^cage"),
        ("Drag parachute", "Button", GOOD, "Shorter landings.", r"parachute")]),
    r"F-5E(?!.*FC)": ("A small fighter with few buttons. Good to learn on.", [
        ("Dogfight switch", "Throttle, three-way switch", MUST, "Missile or gun sight at once.", r"dogfight"),
        ("Radar lock", "Throttle button", MUST, "", r"ACQ"),
        ("Missile uncage", "Throttle button", GOOD, "", r"uncage")]),
    r"F-100D": ("Heavy on the stick. Trim, and be careful with rudder and slow flight.", [
        ("Afterburner", "Throttle button", MUST, "", r"afterburner"),
        ("Gun or missile", "Hat, left and right", MUST, "", r"gun selector"),
        ("Sight cage", "Throttle button", GOOD, "", r"sight.*cage"),
        ("Drag chute", "Button", GOOD, "Landings are fast: use it.", r"drag chute")]),
    r"AJS37": ("Plan first, then fly fast and low. The radar stick and the fix trigger matter most.", [
        ("Trigger safety", "Trigger guard or switch", MUST, "Nothing fires until it is open.", r"trigger safety"),
        ("Radar stick", "Throttle mini-stick", MUST, "", r"radar ?stick (aft|forward|left|right)"),
        ("Fix trigger, T1 and TV", "Trigger or two-stage button", MUST, "Marks targets and corrects your position.", r"^(T0|T1|TV) Fix"),
        ("Radar modes A0, A1, A2", "Hat or three-way switch", GOOD, "", r"^A[012] Mode"),
        ("Quick missile select", "Throttle button", GOOD, "", r"fast select|IR-missile"),
        ("Autothrottle", "Throttle button", GOOD, "Great for landing.", r"autothrottle"),
        ("Thrust reverser", "Button", GOOD, "Pull it before touchdown: it works by itself when the nose is down.", r"reverser"),
        ("Fast countermeasures", "Stick button", MUST, "", r"countermeasure")]),
    r"M-2000C": ("Clean and friendly.", [
        ("Weapons system command", "Stick hat", MUST, "Quick modes for a dogfight.", r"weapons system ?(cmd|command)"),
        ("Magic slave / designate", "Stick button", MUST, "", r"magic slave|magic unlock"),
        ("Radar cursor and lock", "Throttle mini-stick", MUST, "", r"^TDC|target lock"),
        ("Radar up and down", "Hat or rotary", GOOD, "", r"radar antenna"),
        ("Nose wheel steering / IFF", "Stick, pinky", MUST, "", r"nosewheel")]),
    r"Mirage-F1": ("Your left hand works a small radar stick. A mini-stick or hat fits well.", [
        ("Radar stick, move", "Throttle mini-stick", MUST, "Left, right, nearer and farther.", r"radar control stick (bearing|range)"),
        ("Radar lock and unlock", "Throttle button", MUST, "", r"radar control stick.*(lock-on|unlocking)|missile lock/unlock"),
        ("Radar up and down", "Hat", GOOD, "", r"radar control stick elevation"),
        ("Bombs, rockets, missiles", "Red button", MUST, "", r"^bombs, rockets"),
        ("Combat flaps", "Throttle button", GOOD, "Turns tighter.", r"combat flap")]),
    r"JF-17": ("Every button on the stick and throttle has a number: S on the stick, T on the throttle.", [
        ("S1: choose display", "Stick hat", MUST, "", r"^S1"),
        ("S2: radar and dogfight modes", "Stick, second hat", MUST, "", r"^S2"),
        ("T1: master mode", "Throttle, three-way switch", MUST, "Air to air, navigation, ground.", r"^T1"),
        ("T2: flares", "Throttle, thumb", MUST, "", r"^T2"),
        ("T5: lock target", "Throttle button", MUST, "Its slew works best as an axis: set it in DCS.", r"^T5"),
        ("S5: change weapon / steering", "Stick, pinky", MUST, "", r"^S5")]),
    r"A-4E": ("A simple, light jet. The switches on the weapons panel do the thinking.", [
        ("Gun and rockets", "Trigger", MUST, "", r"gun-rocket"),
        ("Bomb release", "Red button, stick thumb", MUST, "", r"bomb release"),
        ("Master arm", "Panel switch", MUST, "Nothing fires without it.", r"master armament"),
        ("Weapon choice", "Hat, left and right", GOOD, "Rockets, bombs or missiles.", r"weapon function selector"),
        ("Autopilot off", "Stick, pinky", GOOD, "", r"autopilot override"),
        ("Chaff", "Throttle, thumb", GOOD, "", r"JATO firing|chaff auto"),
        ("Catapult and hook", "Panel or spare buttons", GOOD, "For carriers.", r"catapult|hook"),
        ("Spoilers", "Switch", NICE, "Arm them for landing.", r"spoiler")]),
    r"C-130J_Load": ("The loadmaster works with menus and the ramp, not with a stick.", [
        ("Ramp", "Two buttons", GOOD, "", r"\bramp\b"),
        ("Cargo menu", "Button", GOOD, "", r"cargo menu")]),
    r"C-130J": ("Fly it like an airliner: autopilot, autothrottle and checklists.", [
        ("Autopilot off", "Stick, pinky", MUST, "", r"autopilot disconnect"),
        ("Autothrottle off", "Throttle button", MUST, "", r"autothrottle disconnect"),
        ("Display cursor", "Mini-stick", GOOD, "", r"^cursor"),
        ("Ground steering", "Two buttons or an axis", MUST, "The small wheel on the left. Not the pedals.", r"nosewheel"),
        ("Ramp", "Three-way switch", GOOD, "", r"\bramp\b"),
        ("Checklist and cargo menu", "Buttons", GOOD, "", r"(checklist|cargo) menu")]),
    r"MiG-29-Fulcrum|MiG-29 Fulcrum": ("The full Fulcrum. Its helmet sight and lock button win dogfights.", [
        ("Lock on / nose wheel steering", "Stick or throttle button", MUST, "", r"lockon"),
        ("Break lock", "Stick button", MUST, "", r"break lock"),
        ("Missile trigger", "Trigger or red button", MUST, "", r"missile trigger"),
        ("Weapon control modes", "Rotary or two buttons", MUST, "Radar, heat, close combat, helmet.", r"WCS modes"),
        ("Radar zone and height", "Hat", GOOD, "", r"zone switch|target elevation"),
        ("Radar mode", "Rotary or two buttons", GOOD, "", r"radar mode")]),
    r"MiG-21": ("Fast and thirsty. It needs brakes on a button and an eye on fuel.", [
        ("Lock target", "Stick button", MUST, "", r"target lock"),
        ("Next and previous weapon", "Hat, left and right", MUST, "", r"select (next|previous) weapon"),
        ("Fixed radar beam", "Throttle button", GOOD, "Finds targets low over the ground.", r"locked beam"),
        ("Radar or heat missiles", "Two-way switch", GOOD, "", r"weapon AA mode"),
        ("Drag chute", "Button", GOOD, "", r"chute"),
        ("Drop fuel tank", "Spare button", NICE, "", r"fuel pod")]),
    r"MiG-19": ("Two engines, big guns, no computer.", [
        ("Afterburner", "Throttle button", MUST, "", r"afterburner"),
        ("Sight mode", "Hat", GOOD, "Guns, rockets, bombs or missiles.", r"aiming mode"),
        ("Sight cage", "Stick button", GOOD, "", r"sight cage|temporary cage"),
        ("Drag chute", "Button", GOOD, "", r"chute")]),
    r"MiG-15bis(?!_FC)": ("Two kinds of guns, each with its own button.", [
        ("Small guns (NR-23)", "Trigger", MUST, "", r"NR-23 cannon fire"),
        ("Big gun (N-37)", "Second trigger or thumb", MUST, "Few rounds, big holes.", r"N-37D? cannon fire")]),
    r"F-86F(?!.*FC)": ("Pure stick and guns. Keep it fast.", [
        ("Lock the gunsight", "Throttle button", GOOD, "Cage it before you turn hard.", r"sight.*cag"),
        ("Radar sight target", "Stick button", GOOD, "", r"radar target selector"),
        ("Guns or missiles", "Two-way switch", GOOD, "", r"gun-missile selector"),
        ("Nose wheel steering", "Stick button", MUST, "Hold it on the ground.", r"nosewheel steering"),
        ("Drop tanks", "Spare button", NICE, "", r"drop tank")]),
    r"L-39|C-101|MB-339|Hawk": ("A trainer: few buttons, forgiving, good to learn on.", [
        ("Weapon safety", "Panel switch", GOOD, "Armed versions only.", r"weapon fire button safety|master arm"),
        ("Nose wheel steering", "Stick, pinky", GOOD, "", r"nose ?wheel steering")]),
    r"Su-25T": ("Attack with the TV camera. Its cursor deserves a mini-stick.", [("Autopilot", "Hat or buttons", GOOD, "Holds you level while you aim.", r"^autopilot"), *FC]),
    r"^A-10A|^F-15C|^J-11|^Su-|^MiG-29|_FC$": ("Flaming Cliffs aircraft share their buttons. Learn one and you know them all.", FC),
    r"Mosquito": ("Two engines and four cannon. Set two throttles if you have them.", [
        ("Cannon and machine guns", "Trigger and thumb", MUST, "", r"^fire (cannons|machineguns)"),
        ("Bombs and rockets", "Second button", GOOD, "", r"release bomb|fire rockets"),
        ("Wheel brakes", "Paddle", MUST, "Brakes with rudder: that is how it steers.", r"^wheel brakes")]),
    r"Spitfire": ("Gentle in the air, tricky on the ground. Brake softly.", [
        ("Cannon and machine guns", "Trigger and thumb", MUST, "", r"^fire (cannons|machineguns)"),
        ("Wheel brakes", "Paddle or an axis", MUST, "Brakes with rudder: that is how it steers.", r"^wheel brakes")]),
    r"Bf-109|FW-190": ("The engine runs itself. Hold the tail wheel by pulling the stick on take-off.", [
        ("Machine guns and cannon", "Trigger and thumb", MUST, "", r"^fire (cannon|machinegun)|^MG ?\d+.*fire"),
        ("Stabilizer or elevator trim", "Hat, up and down", MUST, "Trim the nose down when you go fast.", r"trim (stabilizer|elevator)")]),
    r"P-47": ("Heavy and strong. The turbo helps you high up.", [
        ("Water injection", "Throttle button", GOOD, "Extra power for a short time.", r"water injection"),
        ("Trim, all directions", "Hats", MUST, "", r"^trim (elevator|rudder|aileron)")]),
    r"P-51|TF-51": ("Trim the rudder every time you change power.", [
        ("Trim, all directions", "Hats", MUST, "", r"^trim (elevator|rudder|aileron)"),
        ("Gunsight distance and span", "Rotary, on axes", GOOD, "Set them in DCS: K-14.", r"K-14")]),
    r"F4U": ("Big propeller, short temper. Add power slowly.", [
        ("Rockets", "Second button", GOOD, "", r"rockets fire"),
        ("Cowl flaps", "Two buttons", MUST, "Open on the ground, nearly closed in a fight.", r"cowl flaps"),
        ("Water injection", "Throttle button", GOOD, "", r"water"),
        ("Arresting hook and wing fold", "Spare buttons", GOOD, "For carriers.", r"hook|wing fold")]),
    r"I-16": ("Tiny and nervous. You wind the wheels up by hand.", []),
    r"La-7": ("You run the engine yourself: rpm, mixture and cooling.", []),
    r"Yak-52": ("Starts with air and brakes with air: watch the pressure.", [
        ("Wheel brakes", "Paddle or an axis", MUST, "", r"^wheel brakes$"),
        ("Cooling louvers", "Two buttons", GOOD, "", r"louvers"),
        ("Smoke", "Any button", NICE, "", r"smoke")]),
    r"Christen": ("Built for aerobatics. No flaps, no weapons.", [
        ("Wheel brakes", "Pedals, or two buttons", MUST, "", r"^brake, (left|right)"),
        ("Smoke", "Any button", NICE, "", r"smoke")]),
}


def for_module(name, kind, keys):
    """List of advice rows with the module's own commands attached."""
    intro, rows = "", []
    for rx, (text, special) in SPECIAL.items():
        if re.search(rx, name, re.I):
            intro, rows = text, list(special)
            break
    own = len(rows)
    rows += {"helicopter": HELI, "prop": PROP}.get(kind, JET)
    rows += COMMON
    out, taken, claimed = [], [], set()
    for i, (title, where, prio, why, rx) in enumerate(rows):
        words = set(re.findall(r"\w{4,}", title.lower()))
        if i >= own and any(len(words & t) >= max(1, min(len(words), len(t))) for t in taken):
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
               "prop": "Engine care comes first in a warbird: propeller, radiator, flaps."}.get(kind,
               "Put what you need in a fight on the stick. Put the rest on the throttle.")
    return {"intro": intro or default, "rows": out}
