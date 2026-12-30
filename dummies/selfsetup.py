"""Installs the exe for this user, keeps it up to date from GitHub, and removes it again.

No administrator rights needed: everything goes in the user's own folders.
"""
import ctypes
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path

APP = "DCS Settings for Dummies"
EXE = "DCS-Settings-for-Dummies.exe"
REPO = "FellerBuncher/DCS-Settings-for-Dummies"
API = f"https://api.github.com/repos/{REPO}/releases/latest"
FILES = f"https://github.com/{REPO}/releases/download/"
UNINSTALL = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\DCSSettingsForDummies"
MAX = 150_000_000
FROZEN = bool(getattr(sys, "frozen", False))


def home():
    return Path(os.environ["LOCALAPPDATA"]) / "Programs" / APP


def me():
    return Path(sys.executable).resolve()


def installed():
    return FROZEN and me().parent == home().resolve()


def ask(text, buttons=0x4 | 0x20):
    """Yes/No box. Returns True for Yes or OK."""
    return ctypes.windll.user32.MessageBoxW(None, text, APP, buttons | 0x10000) in (1, 6)


def start(exe, *args):
    # The exe unpacks itself; this tells the new copy not to share this one's unpacked files.
    env = {**os.environ, "PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([str(exe), *args], env=env, close_fds=True, cwd=str(Path(exe).parent))


def swap_in(new, target):
    """Put a new exe in place. Windows lets a running exe be renamed, but not overwritten."""
    old = target.with_name(target.name + ".old")
    if target.exists():
        try:
            old.unlink(missing_ok=True)
        except OSError:                      # an older copy is still running
            old = target.with_name(f"{target.name}.{os.getpid()}.old")
        os.replace(target, old)
    try:
        os.replace(new, target)
    except OSError:
        if old.exists():
            os.replace(old, target)
        raise


def clean():
    """Remove what an earlier update left behind."""
    for f in me().parent.glob(EXE + "*.old"):
        try:
            f.unlink()
        except OSError:
            pass


# -- installing

def shortcuts(target, make):
    script = ("$s = New-Object -ComObject WScript.Shell; foreach ($d in 'Programs','Desktop') {"
              " $p = Join-Path ([Environment]::GetFolderPath($d)) ($env:DSD_NAME + '.lnk');"
              + (" $l = $s.CreateShortcut($p); $l.TargetPath = $env:DSD_EXE; $l.WorkingDirectory = Split-Path $env:DSD_EXE; $l.Save() }"
                 if make else " if (Test-Path -LiteralPath $p) { Remove-Item -LiteralPath $p } }"))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script], check=True, timeout=60,
                   env={**os.environ, "DSD_NAME": APP, "DSD_EXE": str(target)}, creationflags=0x08000000)


def register(version):
    import winreg
    exe = home() / EXE
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL) as k:
        for n, v in (("DisplayName", APP), ("DisplayVersion", version), ("Publisher", "FellerBuncher"), ("DisplayIcon", str(exe)),
                     ("InstallLocation", str(home())), ("UninstallString", f'"{exe}" --uninstall'),
                     ("QuietUninstallString", f'"{exe}" --uninstall --quiet'), ("URLInfoAbout", f"https://github.com/{REPO}")):
            winreg.SetValueEx(k, n, 0, winreg.REG_SZ, v)
        for n in ("NoModify", "NoRepair"):
            winreg.SetValueEx(k, n, 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(k, "EstimatedSize", 0, winreg.REG_DWORD, exe.stat().st_size // 1024)


def install(version):
    target = home() / EXE
    home().mkdir(parents=True, exist_ok=True)
    new = target.with_name(f"new-{os.getpid()}.tmp")
    new.write_bytes(me().read_bytes())
    swap_in(new, target)
    register(version)
    shortcuts(target, True)
    return target


def uninstall(quiet):
    if not quiet and not ask(f"Remove {APP}?\n\nYour settings and backups stay in Saved Games\\{APP}."):
        return
    import winreg
    shortcuts(home() / EXE, False)
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL)
    except FileNotFoundError:
        pass
    # This exe cannot delete itself while it runs, so a small command does it a moment later.
    # rmdir without /s only removes the folder when it is empty.
    d = home()
    subprocess.Popen(f'cmd /d /c "for /l %i in (1,1,20) do (ping -n 2 127.0.0.1 >nul & del /q "{d}\\{EXE}*" 2>nul & rmdir "{d}" 2>nul & if not exist "{d}" exit)"',
                     creationflags=0x08000000, cwd=os.environ.get("TEMP", "C:\\"))


def first_choice(version):
    """Started from Downloads: offer to install. Returns True when this copy should stop."""
    there = (home() / EXE).is_file()
    if not ask(f"{'Update' if there else 'Install'} {APP} {version} {'on' if not there else 'that is on'} this PC?\n\n"
               "Yes: put it on this PC, with a shortcut in the Start menu and on the desktop.\n"
               "No: only run it now."):
        return False
    try:
        start(install(version))
        return True
    except (OSError, subprocess.SubprocessError) as e:
        ask(f"Installing did not work: {e}\n\nThe tool will run without it.", 0x30)
        return False


# -- updating

def number(tag):
    m = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", tag or "")
    return tuple(map(int, m.groups())) if m else None


def get(url, limit):
    req = urllib.request.Request(url, headers={"User-Agent": "DCS-Settings-for-Dummies", "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = r.read(limit + 1)
    if len(data) > limit:
        raise ValueError("the download is too big")
    return data


def find_update(version, fetch=get):
    """(new version, address, sha256), or None when up to date."""
    rel = json.loads(fetch(API, 2_000_000))
    new = number(rel.get("tag_name"))
    if not new or new <= number(version) or rel.get("draft") or rel.get("prerelease"):
        return None
    for a in rel.get("assets", []):
        if a.get("name") == EXE:
            m = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
            url = a.get("browser_download_url") or ""
            if not m or not url.startswith(FILES):
                raise ValueError("the new version could not be checked")
            return ".".join(map(str, new)), url, m.group(1)
    return None                              # the exe is still being built


class Updater:
    def __init__(self, version, target=None, fetch=get):
        self.version, self.target, self.fetch = version, target or (me() if FROZEN else None), fetch
        self.state, self.new, self.error, self.lock = "idle", "", "", threading.Lock()

    def info(self):
        return {"can": bool(self.target), "state": self.state, "new": self.new, "error": self.error}

    def run(self):
        """Look for a new version, check it and put it in place. It is used from the next start."""
        if not self.target or self.state == "ready" or not self.lock.acquire(blocking=False):
            return
        tmp = self.target.with_name(f"new-{os.getpid()}.tmp")
        try:
            self.state, self.error = "checking", ""
            found = find_update(self.version, self.fetch)
            if not found:
                self.state = "current"
                return
            self.new, url, digest = found
            self.state = "downloading"
            data = self.fetch(url, MAX)
            if hashlib.sha256(data).hexdigest() != digest or data[:2] != b"MZ":
                raise ValueError("the download was damaged")
            tmp.write_bytes(data)
            swap_in(tmp, self.target)
            self.state = "ready"
        except Exception as e:               # no internet, GitHub busy, folder read-only: carry on with this version
            self.state, self.error = "failed", str(e)
            tmp.unlink(missing_ok=True)
        finally:
            self.lock.release()
