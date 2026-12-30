"""Which aircraft this tool supports: every official DCS module, and one mod, the Community A-4E-C."""
import json
import re

# control profile name, as DCS uses it: name for people
PLANES = {
    "A-10A": "A-10A Warthog", "A-10C": "A-10C Warthog", "A-10C II": "A-10C II Tank Killer", "AJS37": "AJS-37 Viggen",
    "AV8BNA": "AV-8B Harrier", "C-101CC": "C-101CC Aviojet", "C-101EB": "C-101EB Aviojet", "C-130J": "C-130J Super Hercules",
    "C-130J_LoadMaster": "C-130J Super Hercules, loadmaster", "F-100D": "F-100D Super Sabre", "F-14": "F-14 Tomcat, pilot",
    "F-14B": "F-14B Tomcat, pilot", "F-14_RIO": "F-14 Tomcat, back seat", "F-14B_RIO": "F-14B Tomcat, back seat",
    "F-14BU": "F-14B(U) Tomcat, pilot", "F-14BU_RIO": "F-14B(U) Tomcat, back seat", "F-15C": "F-15C Eagle",
    "F-15E": "F-15E Strike Eagle, pilot", "F-15E_WSO": "F-15E Strike Eagle, back seat", "F-16C_50": "F-16C Viper",
    "F-4E-45MC": "F-4E Phantom II, pilot", "F-4E-45MC_WSO": "F-4E Phantom II, back seat", "F-5E-3": "F-5E Tiger II",
    "F-5E-3_FC": "F-5E Tiger II (Flaming Cliffs)", "F-86F": "F-86F Sabre", "F-86F Sabre": "F-86F Sabre", "F-86F_FC": "F-86F Sabre (Flaming Cliffs)",
    "FA-18C_hornet": "F/A-18C Hornet", "FA-18C": "F/A-18C Hornet", "Hawk": "Hawk T.1A", "J-11A": "J-11A", "JF-17": "JF-17 Thunder",
    "L-39C": "L-39C Albatros", "L-39ZA": "L-39ZA Albatros", "M-2000C": "Mirage 2000C", "MB-339A": "MB-339A", "MB-339APAN": "MB-339A PAN",
    "MiG-15bis": "MiG-15bis", "MiG-15bis_FC": "MiG-15bis (Flaming Cliffs)", "MiG-19P": "MiG-19P Farmer", "MiG-21Bis": "MiG-21bis Fishbed",
    "MiG-29-Fulcrum": "MiG-29A Fulcrum", "MiG-29 Fulcrum": "MiG-29A Fulcrum", "MiG-29": "MiG-29A (Flaming Cliffs)", "MiG-29A": "MiG-29A (Flaming Cliffs)",
    "MiG-29C": "MiG-29S (Flaming Cliffs)", "MiG-29S": "MiG-29S (Flaming Cliffs)", "MiG-29G": "MiG-29G (Flaming Cliffs)",
    "Mirage-F1BE": "Mirage F1BE", "Mirage-F1CE": "Mirage F1CE", "Mirage-F1EE": "Mirage F1EE", "Mirage-F1M-EE": "Mirage F1M", "Mirage-F1M-CE": "Mirage F1M-CE",
    "Su-25": "Su-25 Frogfoot", "Su-25T": "Su-25T Frogfoot", "Su-27": "Su-27 Flanker", "Su-33": "Su-33 Flanker-D",
}
PROPS = {
    "Bf-109K-4": "Bf 109 K-4", "Christen Eagle II": "Christen Eagle II", "F4U-1D": "F4U-1D Corsair", "F4U-1D_CW": "F4U-1D Corsair, clipped wings",
    "FW-190A8": "Fw 190 A-8", "FW-190D9": "Fw 190 D-9", "I-16": "I-16", "La-7": "La-7", "MosquitoFBMkVI": "Mosquito FB VI",
    "P-47D-30": "P-47D Thunderbolt", "P-47D-30bl1": "P-47D Thunderbolt", "P-47D-40": "P-47D-40 Thunderbolt", "P-51D": "P-51D Mustang",
    "P-51D-30-NA": "P-51D-30 Mustang", "SpitfireLFMkIX": "Spitfire LF Mk IX", "SpitfireLFMkIXCW": "Spitfire LF Mk IX, clipped wings",
    "TF-51D": "TF-51D Mustang", "Yak-52": "Yak-52",
}
HELIS = {
    "AH-64D_BLK_II_PLT": "AH-64D Apache, pilot", "AH-64D_BLK_II_CPG": "AH-64D Apache, gunner", "CH-47F": "CH-47F Chinook", "CH-47F_GUN": "CH-47F Chinook, door gunner",
    "Ka-50": "Ka-50 Black Shark", "Ka-50 III": "Ka-50 Black Shark 3", "Ka-50_3": "Ka-50 Black Shark 3", "Mi-24P_pilot": "Mi-24P Hind, pilot",
    "Mi-24P_operator": "Mi-24P Hind, gunner", "Mi-24P_AimingStation": "Mi-24P Hind, aiming sight", "Mi-24P_Gunner": "Mi-24P Hind, door gunner",
    "Mi-24P_TrackIR_Gunner": "Mi-24P Hind, door gunner with head tracking", "Mi-8MT": "Mi-8MTV2 Hip", "Mi-8MTV2": "Mi-8MTV2 Hip", "Mi-8MT_Gunner": "Mi-8MTV2 Hip, door gunner",
    "Mi-8MT_TrackIR_Gunner": "Mi-8MTV2 Hip, door gunner with head tracking", "OH-58D": "OH-58D Kiowa Warrior", "OH-58D Pilot": "OH-58D Kiowa Warrior, pilot",
    "OH-58D Copilot": "OH-58D Kiowa Warrior, copilot", "OH-58D Copilot Personal Weapon": "OH-58D Kiowa Warrior, copilot's rifle",
    "SA342": "SA342 Gazelle", "SA342 Pilot": "SA342 Gazelle, pilot", "SA342 Copilot": "SA342 Gazelle, copilot", "SA342 Gunner": "SA342 Gazelle, door gunner",
    "UH-1H": "UH-1H Huey", "UH-1H_Gunner": "UH-1H Huey, door gunner", "UH-1H_TrackIR_Gunner": "UH-1H Huey, door gunner with head tracking",
}
MOD = "A-4E-C"
KNOWN = {n.lower(): (title, kind) for kind, table in (("plane", {**PLANES, MOD: "A-4E-C Skyhawk (free mod)"}), ("prop", PROPS), ("helicopter", HELIS))
         for n, title in table.items()}
# These have controls of their own, but you do not fly them.
NOT_AIRCRAFT = re.compile(r"^NS430|_AI_Menu$|^Supercarrier|LSO|Airboss", re.I)


def title(name):
    return KNOWN.get(name.lower(), (name, None))[0]


def kind(name):
    """'plane', 'prop', 'helicopter', or None for an aircraft that is newer than this list."""
    return KNOWN.get(name.lower(), (None, None))[1]


def bought(install):
    """The modules that DCS itself says are installed. A mod is never in this list."""
    try:
        got = json.loads((install / "autoupdate.cfg").read_text("utf8", "replace")).get("modules") or []
        return {str(m).lower() for m in got}
    except (OSError, ValueError, AttributeError):
        return set()


def supported(name, update_id, from_dcs, modules):
    """from_dcs: found in the DCS folder itself, not in the Saved Games mods folder."""
    if name.lower() == MOD.lower():
        return True
    return from_dcs and (name.lower() in KNOWN or bool(update_id) and update_id.lower() in modules)
