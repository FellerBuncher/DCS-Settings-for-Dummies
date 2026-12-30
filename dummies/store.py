"""Folders, the user's profile, and safe writing with backups."""
import ctypes
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

APP = "DCS Settings for Dummies"
LOCK = threading.RLock()


class Refused(Exception):
    """A plain-language reason why we will not do something."""


def saved_games():
    if sys.platform == "win32":
        class GUID(ctypes.Structure):
            _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16), ("d", ctypes.c_ubyte * 8)]
        g = GUID.from_buffer_copy(uuid.UUID("4C5C32FF-BB9D-43b0-B5B4-2D72E54EAAA4").bytes_le)
        p = ctypes.c_wchar_p()
        if ctypes.windll.shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(p)) == 0:
            try:
                return Path(p.value)
            finally:
                ctypes.windll.ole32.CoTaskMemFree(p)
    return Path.home() / "Saved Games"


def find_installs():
    out = []

    def add(p):
        p = Path(p)
        if is_install(p) and p not in out:
            out.append(p)
    if sys.platform == "win32":
        import winreg

        def reg(root, key, name):
            try:
                with winreg.OpenKey(root, key) as k:
                    return winreg.QueryValueEx(k, name)[0]
            except OSError:
                return None
        for v in ("DCS World", "DCS World OpenBeta"):
            p = reg(winreg.HKEY_CURRENT_USER, rf"Software\Eagle Dynamics\{v}", "Path")
            if p:
                add(p)
        steam = reg(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam", "SteamPath")
        libs = [steam] if steam else []
        try:
            libs += [x.replace("\\\\", "\\") for x in re.findall(
                r'"path"\s+"(.+?)"', (Path(steam) / "steamapps/libraryfolders.vdf").read_text("utf8", "replace"))]
        except (OSError, TypeError):
            pass
        for lib in libs:
            add(Path(lib) / "steamapps/common/DCSWorld")
        for d in "CDEFGH":
            for sub in (r"Program Files\Eagle Dynamics\DCS World", r"Program Files\Eagle Dynamics\DCS World OpenBeta",
                        r"Eagle Dynamics\DCS World", "DCS World", r"Games\DCS World"):
                add(f"{d}:\\{sub}")
    return out


def is_install(p):
    try:
        return (Path(p) / "Mods/aircraft").is_dir() and (Path(p) / "Scripts").is_dir()
    except OSError:
        return False


def dcs_running():
    if sys.platform != "win32":
        return False
    try:
        o = subprocess.run(["tasklist", "/FI", "IMAGENAME eq DCS.exe", "/NH", "/FO", "CSV"], capture_output=True,
                           text=True, timeout=10, creationflags=0x08000000).stdout
        return "dcs.exe" in o.lower()
    except (OSError, subprocess.TimeoutExpired):
        return False


def hardware():
    hw = {"gpu": "", "vram": 0, "ram": 0, "cpu": "", "width": 0, "height": 0, "hz": 0}
    if sys.platform != "win32":
        return hw
    import winreg
    base = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"
    for i in range(12):
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, f"{base}\\{i:04d}") as k:
                name = winreg.QueryValueEx(k, "DriverDesc")[0]
                try:
                    mem = int(winreg.QueryValueEx(k, "HardwareInformation.qwMemorySize")[0])
                except (OSError, TypeError, ValueError):
                    mem = 0
        except OSError:
            continue
        if mem >= hw["vram"] * 2**30 and "Basic" not in name:
            hw["gpu"], hw["vram"] = name, round(mem / 2**30)
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            hw["cpu"] = winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    except OSError:
        pass

    class Mem(ctypes.Structure):
        _fields_ = [("len", ctypes.c_uint32), ("load", ctypes.c_uint32)] + [(f"x{i}", ctypes.c_uint64) for i in range(7)]
    m = Mem()
    m.len = ctypes.sizeof(m)
    if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        hw["ram"] = round(m.x0 / 2**30)
    try:
        ctypes.windll.user32.SetProcessDPIAware()
        hw["width"], hw["height"] = (ctypes.windll.user32.GetSystemMetrics(i) for i in (0, 1))
        dc = ctypes.windll.user32.GetDC(None)
        hz = ctypes.windll.gdi32.GetDeviceCaps(dc, 116)       # VREFRESH; 0 and 1 mean "default"
        ctypes.windll.user32.ReleaseDC(None, dc)
        hw["hz"] = hz + 1 if hz in (59, 119, 143, 239) else hz if hz > 1 else 60
    except OSError:
        pass
    return hw


DEFAULT = {"version": 1, "first_run_done": False, "levers": None, "axes": {}, "flip_throttle_heli": False,
           "modules": {}, "known": [], "auto_new": True, "auto_update": True, "display": "monitor", "screen": None, "headset": "", "headset_hz": 0, "headset_own": None, "goal": "balanced", "install": "", "saved": ""}


class Store:
    def __init__(self, home=None, saved=None, install=None, demo=False):
        sg = saved_games()
        self.demo = demo
        self.home = Path(home) if home else sg / APP
        self.path = self.home / "profile.json"
        self.profile = json.loads(json.dumps(DEFAULT))
        self.note = ""
        if self.path.is_file():
            try:
                self.profile.update(json.loads(self.path.read_text("utf8")))
            except (ValueError, OSError):
                bad = self.path.with_name(f"profile.broken-{int(time.time())}.json")
                shutil.copy2(self.path, bad)
                self.note = f"Your profile could not be read. A copy was kept as {bad.name}."
        self.installs = [Path(install)] if install else find_installs()
        self.saves = [Path(saved)] if saved else [
            p for p in sorted(sg.glob("DCS*")) if (p / "Config").is_dir()] if sg.is_dir() else []

    @property
    def install(self):
        p = self.profile["install"]
        if p and is_install(p):
            return Path(p)
        return self.installs[0] if self.installs else None

    @property
    def saved(self):
        p = self.profile["saved"]
        if p and (Path(p) / "Config").is_dir():
            return Path(p)
        if self.install and len(self.saves) > 1:      # 'dcs_variant.txt' names the folder: DCS.openbeta
            try:
                v = (self.install / "dcs_variant.txt").read_text().strip()
                for s in self.saves:
                    if s.name.lower() == f"dcs.{v}".lower():
                        return s
            except OSError:
                pass
        for s in self.saves:
            if s.name == "DCS":
                return s
        return self.saves[0] if self.saves else None

    def save(self):
        with LOCK:
            self.home.mkdir(parents=True, exist_ok=True)
            write_file(self.path, json.dumps(self.profile, indent=1).encode("utf8"))

    def update(self, new):
        with LOCK:
            for k, v in new.items():
                if k in DEFAULT and k != "version":
                    self.profile[k] = v
            self.save()

    # -- writing DCS files

    def write(self, files, why):
        """files: {path: text, bytes or None (= delete)}. Backs everything up first."""
        with LOCK:
            if not files:
                raise Refused("There is nothing to change.")
            if not self.demo and dcs_running():
                raise Refused("DCS is running. Close it first: DCS overwrites these files when it exits.")
            root = self.saved
            if not root:
                raise Refused("No DCS folder was found in Saved Games. Start DCS once, or pick the folder in Setup.")
            root = root.resolve()
            for p in files:
                if not Path(p).resolve().is_relative_to(root / "Config"):
                    raise Refused("That file is outside the DCS settings folder.")
            self.backup(list(files), why)
            for p, text in files.items():
                p = Path(p)
                if text is None:
                    p.unlink(missing_ok=True)
                else:
                    p.parent.mkdir(parents=True, exist_ok=True)
                    write_file(p, text if isinstance(text, bytes) else text.encode("utf8"))

    def backup(self, paths, why):
        root = self.saved.resolve()
        name = time.strftime("%Y%m%d-%H%M%S") + f"-{uuid.uuid4().hex[:4]}"
        d = self.home / "backups" / name
        d.mkdir(parents=True)
        items = []
        for i, p in enumerate(paths):
            p = Path(p).resolve()
            had = p.is_file()
            if had:
                shutil.copy2(p, d / str(i))
            items.append({"path": str(p.relative_to(root)), "had": had})
        (d / "manifest.json").write_text(json.dumps({"why": why, "root": str(root), "time": time.strftime("%Y-%m-%d %H:%M:%S"),
                                                     "items": items}, indent=1), "utf8")
        return name

    def backups(self):
        out = []
        for m in sorted((self.home / "backups").glob("*/manifest.json"), reverse=True):
            try:
                j = json.loads(m.read_text("utf8"))
                out.append({"id": m.parent.name, "why": j["why"], "time": j["time"], "files": [i["path"] for i in j["items"]]})
            except (ValueError, OSError, KeyError):
                continue
        return out

    def restore(self, bid):
        if not re.fullmatch(r"[\w-]+", bid):
            raise Refused("Unknown backup.")
        d = self.home / "backups" / bid
        if not (d / "manifest.json").is_file():
            raise Refused("Unknown backup.")
        j = json.loads((d / "manifest.json").read_text("utf8"))
        if not self.saved or Path(j["root"]) != self.saved.resolve():
            raise Refused("This backup belongs to another DCS folder. Pick that folder in Setup first.")
        files = {}
        for i, it in enumerate(j["items"]):
            files[self.saved / it["path"]] = (d / str(i)).read_bytes() if it["had"] else None
        self.write(files, "Before going back to " + j["time"])


def write_file(path, data):
    """Write to a temporary file and swap, so a crash never leaves half a file."""
    path = Path(path)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_bytes(data)
    os.replace(tmp, path)
