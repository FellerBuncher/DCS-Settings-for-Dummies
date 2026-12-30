"""Read joysticks through DirectInput, the same Windows interface DCS uses.

That matters: the file name of a layout holds the device's DirectInput id, and
JOY_X, JOY_RZ and JOY_SLIDER1 are DirectInput axis names.
"""
import ctypes
import re
import sys
import threading
import time
import uuid
from ctypes import POINTER, Structure, byref, c_long, c_ubyte, c_uint16, c_uint32, c_void_p, c_wchar, sizeof

AXES = ["JOY_X", "JOY_Y", "JOY_Z", "JOY_RX", "JOY_RY", "JOY_RZ", "JOY_SLIDER1", "JOY_SLIDER2"]
POV = {0: "U", 4500: "UR", 9000: "R", 13500: "DR", 18000: "D", 22500: "DL", 27000: "L", 31500: "UL"}


class GUID(Structure):
    _fields_ = [("a", c_uint32), ("b", c_uint16), ("c", c_uint16), ("d", c_ubyte * 8)]


def guid(s):
    return GUID.from_buffer_copy(uuid.UUID(s).bytes_le)


def dcs_guid(g):
    """DCS prints the third group in small letters. File names must match."""
    d = bytes(g.d)
    return "{%08X-%04X-%04x-%s-%s}" % (g.a, g.b, g.c, d[:2].hex().upper(), d[2:].hex().upper())


class Instance(Structure):
    _fields_ = [("size", c_uint32), ("instance", GUID), ("product", GUID), ("type", c_uint32),
                ("iname", c_wchar * 260), ("pname", c_wchar * 260), ("ff", GUID), ("page", c_uint16), ("usage", c_uint16)]


class ObjFormat(Structure):
    _fields_ = [("guid", POINTER(GUID)), ("ofs", c_uint32), ("type", c_uint32), ("flags", c_uint32)]


class DataFormat(Structure):
    _fields_ = [("size", c_uint32), ("objsize", c_uint32), ("flags", c_uint32), ("datasize", c_uint32),
                ("num", c_uint32), ("objs", POINTER(ObjFormat))]


class State(Structure):
    _fields_ = [("axes", c_long * 8), ("pov", c_uint32 * 4), ("btn", c_ubyte * 128)]


class PropHeader(Structure):
    _fields_ = [("size", c_uint32), ("hsize", c_uint32), ("obj", c_uint32), ("how", c_uint32)]


class PropRange(Structure):
    _fields_ = [("h", PropHeader), ("lo", c_long), ("hi", c_long)]


def method(obj, index, *types):
    vt = ctypes.cast(obj, POINTER(POINTER(c_void_p))).contents
    return ctypes.WINFUNCTYPE(c_long, c_void_p, *types)(vt[index])


def _format():
    ids = ["A36D02E0-C9F3-11CF-BFC7-444553540000", "A36D02E1-C9F3-11CF-BFC7-444553540000", "A36D02E2-C9F3-11CF-BFC7-444553540000",
           "A36D02F4-C9F3-11CF-BFC7-444553540000", "A36D02F5-C9F3-11CF-BFC7-444553540000", "A36D02E3-C9F3-11CF-BFC7-444553540000",
           "A36D02E4-C9F3-11CF-BFC7-444553540000", "A36D02E4-C9F3-11CF-BFC7-444553540000"]
    g = [guid(i) for i in ids]
    pov = guid("A36D02F2-C9F3-11CF-BFC7-444553540000")
    opt, any_ = 0x80000000, 0x00FFFF00
    objs = [ObjFormat(ctypes.pointer(x), i * 4, opt | 3 | any_, 0) for i, x in enumerate(g)]
    objs += [ObjFormat(ctypes.pointer(pov), 32 + i * 4, opt | 0x10 | any_, 0) for i in range(4)]
    objs += [ObjFormat(None, 48 + i, opt | 0xC | any_, 0) for i in range(128)]
    arr = (ObjFormat * len(objs))(*objs)
    f = DataFormat(sizeof(DataFormat), sizeof(ObjFormat), 1, sizeof(State), len(objs), arr)
    f._keep = (g, pov, objs, arr)
    return f


class Devices:
    """All DirectInput work happens on one thread; others read a snapshot."""

    def __init__(self, names=None):
        self.names = names or (lambda: {})
        self.snap, self.error = {}, ""
        self.wanted = 0.0
        self.ready = threading.Event()
        self.rescan = threading.Event()
        if sys.platform == "win32":
            threading.Thread(target=self._loop, daemon=True).start()
        else:
            self.ready.set()

    def _loop(self):
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0)
            k = ctypes.windll.kernel32
            k.GetModuleHandleW.restype = c_void_p
            k.GetModuleHandleW.argtypes = [ctypes.c_wchar_p]
            u = ctypes.windll.user32
            u.CreateWindowExW.restype = c_void_p
            u.CreateWindowExW.argtypes = [c_uint32, ctypes.c_wchar_p, ctypes.c_wchar_p, c_uint32] + [ctypes.c_int] * 4 + [c_void_p] * 4
            hwnd = u.CreateWindowExW(0, "STATIC", "dummies-input", 0, 0, 0, 0, 0, None, None, None, None)
            create = ctypes.windll.dinput8.DirectInput8Create
            create.argtypes = [c_void_p, c_uint32, POINTER(GUID), POINTER(c_void_p), c_void_p]
            di = c_void_p()
            iid = guid("BF798031-483A-4DA2-AA99-5D64ED369700")
            if create(k.GetModuleHandleW(None), 0x0800, byref(iid), byref(di), None) < 0:
                raise OSError("DirectInput did not start")
            fmt = _format()
        except (OSError, AttributeError) as e:
            self.error = str(e)
            self.ready.set()
            return
        open_, last = {}, 0
        while True:
            now = time.time()
            if now - last > 4 or self.rescan.is_set():
                self.rescan.clear()
                last = now
                try:
                    self._scan(di, hwnd, fmt, open_)
                except OSError as e:
                    self.error = str(e)
            snap = {}
            for key, (dev, name, axes) in list(open_.items()):
                st = State()
                method(dev, 25)(dev)                                         # Poll
                if method(dev, 9, c_uint32, c_void_p)(dev, sizeof(st), byref(st)) < 0:
                    method(dev, 7)(dev)                                      # Acquire
                    if method(dev, 9, c_uint32, c_void_p)(dev, sizeof(st), byref(st)) < 0:
                        continue
                btn = [f"JOY_BTN{i + 1}" for i in range(128) if st.btn[i] & 0x80]
                btn += [f"JOY_BTN_POV{i + 1}_{POV[p]}" for i, p in enumerate(st.pov) if p in POV]
                snap[name] = {"axes": {a: round(st.axes[AXES.index(a)] / 65535, 4) for a in axes}, "buttons": btn}
            self.snap = snap
            self.ready.set()
            time.sleep(0.02 if now - self.wanted < 3 else 0.25)

    def _scan(self, di, hwnd, fmt, open_):
        found = []
        CB = ctypes.WINFUNCTYPE(ctypes.c_int, POINTER(Instance), c_void_p)

        def cb(p, _):
            i = p.contents
            found.append((GUID.from_buffer_copy(bytes(i.instance)), i.iname, i.pname))
            return 1
        fn = CB(cb)
        method(di, 4, c_uint32, CB, c_void_p, c_uint32)(di, 4, fn, None, 1)   # game controllers, attached
        known = self.names()
        seen = set()
        for g, iname, pname in found:
            key = dcs_guid(g)
            seen.add(key)
            if key in open_:
                continue
            dev = c_void_p()
            if method(di, 3, POINTER(GUID), POINTER(c_void_p), c_void_p)(di, byref(g), byref(dev), None) < 0:
                continue
            method(dev, 11, POINTER(DataFormat))(dev, byref(fmt))
            method(dev, 13, c_void_p, c_uint32)(dev, hwnd, 0x8 | 0x2)         # background, shared
            axes = []
            for i, a in enumerate(AXES):
                r = PropRange(PropHeader(sizeof(PropRange), sizeof(PropHeader), i * 4, 1), 0, 65535)
                if method(dev, 6, c_void_p, c_void_p)(dev, c_void_p(4), byref(r)) >= 0:
                    axes.append(a)
            method(dev, 7)(dev)
            # DCS's own spelling wins if we have seen this device in its files
            open_[key] = (dev, known.get(key.upper()) or f"{iname or pname} {key}", axes)
        for key in set(open_) - seen:
            method(open_[key][0], 8)(open_[key][0])
            method(open_.pop(key)[0], 2)

    def read(self):
        self.wanted = time.time()
        self.ready.wait(3)
        return self.snap


class FakeDevices:
    """Pretend joysticks for the demo and the tests."""
    error = ""

    def __init__(self):
        g = "-0000-11ef-8001-444553540000}"
        self.snap = {
            "Demo Stick {11111111" + g: {"axes": {"JOY_X": .5, "JOY_Y": .5, "JOY_RZ": .5, "JOY_SLIDER1": .1}, "buttons": []},
            "Demo Throttle {22222222" + g: {"axes": {"JOY_X": .5, "JOY_Z": .9, "JOY_RZ": .9}, "buttons": []},
            "Demo Collective {33333333" + g: {"axes": {"JOY_X": .2, "JOY_Z": .5}, "buttons": []},
            "Demo Pedals {44444444" + g: {"axes": {"JOY_X": 0, "JOY_Y": 0, "JOY_RZ": .5}, "buttons": []}}

    def read(self):
        return self.snap


def names_from_dcs(saved):
    """{GUID: exact device name} from layout files and the DCS log."""
    out = {}
    if not saved:
        return out
    rx = re.compile(r"(\{[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}\})")
    for f in (saved / "Config/Input").glob("*/joystick/*.diff.lua"):
        m = rx.search(f.name)
        if m:
            out[m.group(1).upper()] = f.name[:m.end()]
    return out
