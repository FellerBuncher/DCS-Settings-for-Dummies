"""A pretend DCS in a temporary folder, for trying the tool and for the tests."""
from pathlib import Path

COMMON = '''thrust_common, thrust_left, thrust_right = MultiEngineDefaultDeviceAssignmentForThrust()
return { forceFeedback = defaultFFB(), keyCommands = {
 {down = iCommandViewZoomIn, name = _('Zoom in'), category = _('View')},
 {pressed = iCommandPlaneTrimUp, up = iCommandPlaneTrimStop, name = _('Trim: nose up'), category = _('Flight Control')},
 {pressed = iCommandPlaneTrimDown, up = iCommandPlaneTrimStop, name = _('Trim: nose down'), category = _('Flight Control')},
 {down = iCommandPlaneGear, name = _('Landing gear up/down'), category = _('Systems')},
}, axisCommands = { {action = iCommandViewZoomAbs, name = _('Zoom View')} } }
'''
HEAD = '''local cockpit = folder.."../../../Cockpit/Scripts/"
dofile(cockpit.."devices.lua")
dofile(cockpit.."command_defs.lua")
local res = external_profile("Config/Input/Aircrafts/common_joystick_binding.lua")
'''
DEVICES = '''local count = 0
local function counter() count = count + 1 return count end
devices = {}
devices["ELEC"] = counter()
devices["HOTAS"] = counter()
devices["ENGINE"] = counter()
'''
COMMANDS = '''device_commands = {}
for i = 1, 40 do device_commands["Button_"..i] = 3000 + i end
'''
CORE = '''{combos = defaultDeviceAssignmentFor("roll"), action = iCommandPlaneRoll, name = _('Roll')},
{combos = defaultDeviceAssignmentFor("pitch"), action = iCommandPlanePitch, name = _('Pitch')},
{combos = defaultDeviceAssignmentFor("rudder"), action = iCommandPlaneRudder, name = _('Rudder')},
'''
BRAKES = '''{action = iCommandLeftWheelBrake, name = _('Wheel Brake Left')},
{action = iCommandRightWheelBrake, name = _('Wheel Brake Right')},
'''
THRUST = "{combos = thrust_common, action = iCommandPlaneThrustCommon, name = _('Thrust')},\n"
TWIN = THRUST + '''{combos = thrust_left, action = iCommandPlaneThrustLeft, name = _('Thrust Left')},
{combos = thrust_right, action = iCommandPlaneThrustRight, name = _('Thrust Right')},
'''
COLL = "{combos = defaultDeviceAssignmentFor(\"thrust\"), action = iCommandPlaneCollective, name = _('Flight Control Collective')},\n"


def key(n, name, dev="HOTAS"):
    return (f"{{down = device_commands.Button_{n}, up = device_commands.Button_{n}, cockpit_device_id = devices.{dev}, "
            f"value_down = 1, value_up = 0, name = _('{name}'), category = {{_('Stick'), _('HOTAS')}}}},\n")


def keys(*names):
    s = "{combos = {{key = defaultDeviceAssignmentFor(\"fire\") and 'JOY_BTN1'}}, down = iCommandPlaneFire, up = iCommandPlaneFireOff, name = _('Trigger')},\n"
    return s + "".join(key(i + 1, n) for i, n in enumerate(names))


MODULES = {
    "FA-18C": ("FA-18C_hornet", CORE + TWIN + BRAKES, keys(
        "Weapon Release Button", "Sensor Control Switch - Fwd", "Sensor Control Switch - Aft", "Undesignate/Nose Wheel Steer Switch",
        "Speed Brake Switch - EXTEND", "Dispense Switch - Forward(CHAFF)/Center(OFF)", "Dispense Switch - Aft(FLARE)/Center(OFF)",
        "Cage/Uncage Button", "Select Sparrow", "Select Sidewinder")),
    "F-16C": ("F-16C_50", CORE + THRUST + "{action = iCommandWheelBrake, name = _('Wheel Brake')},\n", keys(
        "Weapon Release Button", "Target Management Switch - Up", "Target Management Switch - Down", "Display Management Switch - Up", "Countermeasures Management Switch - Fwd")),
    "AV8BNA": ("AV8BNA", CORE + THRUST + "{action = iCommandPlaneCollective, name = _('Nozzle Angle')},\n",
               keys("Weapon Release", "Sensor Select Switch Forward")),
    "Uh-1H": ("UH-1H", CORE + COLL + "{action = device_commands.Button_26, cockpit_device_id = devices.ENGINE, name = _('Throttle')},\n", keys(
        "Force trim button", "Governor RPM increase", "Landing light on")),
    "AH-64D": ("AH-64D_BLK_II_PLT", CORE + COLL + BRAKES, keys(
        "Force Trim/Hold Mode Switch - R/Up", "Weapons Action Switch - G/Up", "Weapons Trigger Switch - FIRST DETENT",
        "Symbology Select Switch - Up", "Cursor Enter - Depress", "Tail Wheel Lock/Unlock Button - Depress")),
}


def put(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, "utf8")


def add_module(root, folder, unit, axes, keycmds, update_id=""):
    """root: the DCS folder, or Saved Games\\DCS for a mod."""
    m = Path(root) / "Mods/aircraft" / folder
    put(m / "entry.lua", f"declare_plugin(\"{unit}\", {{\nupdate_id = \"{update_id or folder}\",\nInputProfiles = {{ [\"{unit}\"] = current_mod_path .. '/Input/{unit}/', }},\n}})\n")
    put(m / "Cockpit/Scripts/devices.lua", DEVICES)
    put(m / "Cockpit/Scripts/command_defs.lua", COMMANDS)
    put(m / "Input" / unit / "joystick/default.lua",
        HEAD + "join(res.keyCommands, {\n" + keycmds + "})\njoin(res.axisCommands, {\n" + axes + "})\nreturn res\n")


def build(root):
    """Make <root>/DCS World and <root>/Saved Games/DCS. Returns (install, saved)."""
    from .lua import dump
    from .options import SETTINGS
    root = Path(root)
    install, saved = root / "DCS World", root / "Saved Games/DCS"
    put(install / "Scripts/Input/DefaultAssignments.lua",
        'local d = { ["default"] = {pitch="JOY_Y", roll="JOY_X", rudder="JOY_RZ", thrust="JOY_Z", fire="JOY_BTN1"} }\n'
        'd["Demo Throttle"] = {thrust="JOY_Z", thrust_left="JOY_Z", thrust_right="JOY_RZ"}\nreturn d\n')
    put(install / "Config/Input/Aircrafts/common_joystick_binding.lua", COMMON)
    for folder, (unit, axes, k) in MODULES.items():
        add_module(install, folder, unit, axes, k)
    add_module(saved, "A-4E-C", "A-4E-C", CORE + THRUST.replace("Thrust'", "Throttle'"), keys(
        "Bomb Release Button", "Gun-Rocket Trigger", "Master Armament Switch - ON", "Speedbrake Switch - OPEN"))
    put(install / "autoupdate.cfg", '{"modules": ["WORLD", "FA-18C", "F-16C", "AV8BNA", "UH-1H", "AH-64D"]}')
    o = {}
    for s in SETTINGS:
        d = o
        *ps, last = s["key"].split(".")
        for p in ps:
            d = d.setdefault(p, {})
        d[last] = s["options"][-1][0] if s["options"] else s["range"][1]
    o["graphics"].update(width=2560, height=1440, textures=2, visibRange="High", Upscaling="DLSS", AA="MSAA", scaleGui=1, defaultFOV=78, outputGamma=2.2)
    o["graphics"].update(anisotropy=2)
    o["VR"].update(pixel_density=1)
    put(saved / "Config/options.lua", "options = " + dump(o) + "\n")
    return install, saved
