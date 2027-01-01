"""Run one exported Lumen player on its own non-interactive Windows desktop."""
import contextlib
import ctypes as c
from ctypes import wintypes as w
import os
import subprocess
import time
import uuid

from routes import KEY

HANDLE = w.HANDLE
POINTER = c.c_void_p
ENUM = getattr(c, "WINFUNCTYPE", c.CFUNCTYPE)(w.BOOL, w.HWND, w.LPARAM)


class Startup(c.Structure):
    _fields_ = [("cb", w.DWORD), ("reserved", w.LPWSTR), ("desktop", w.LPWSTR), ("title", w.LPWSTR),
                ("x", w.DWORD), ("y", w.DWORD), ("width", w.DWORD), ("height", w.DWORD),
                ("columns", w.DWORD), ("rows", w.DWORD), ("fill", w.DWORD), ("flags", w.DWORD),
                ("show", w.WORD), ("reservedCount", w.WORD), ("reservedBytes", POINTER),
                ("input", HANDLE), ("output", HANDLE), ("error", HANDLE)]


class Process(c.Structure):
    _fields_ = [("process", HANDLE), ("thread", HANDLE), ("pid", w.DWORD), ("tid", w.DWORD)]


def api(lib, name, result, *arguments):
    function = getattr(lib, name)
    function.argtypes = arguments
    function.restype = result
    return function


def require(result):
    if not result:
        raise c.WinError(c.get_last_error())
    return result


# GLFW identifies keys by hardware scan code. Do not rely on a keyboard layout
# or the state of any keys on the interactive desktop.
SPECIAL = {
    KEY["enter"]: (0x0D, 0x1C), KEY["right"]: (0x27, 0x14D), KEY["left"]: (0x25, 0x14B),
    KEY["down"]: (0x28, 0x150), KEY["up"]: (0x26, 0x148), KEY["R"]: (0x52, 0x13),
    KEY["escape"]: (0x1B, 0x01), KEY["cup"]: (0x09, 0x0F),
    KEY["insert"]: (0x2D, 0x152), KEY["home"]: (0x24, 0x147), KEY["end"]: (0x23, 0x14F),
    KEY["more"]: (0x21, 0x149), KEY["less"]: (0x22, 0x151),
    KEY["observer"]: (0x79, 0x44), KEY["spectator"]: (0x7B, 0x58),
    KEY["shift"]: (0x10, 0x2A), KEY["alt"]: (0x12, 0x38),
    "right-ctrl": (0x11, 0x11D), "showcase": (0xC0, 0x29),
    "pause-npc": (0x73, 0x3E),  # F4 as an ordinary WM_KEYDOWN, never a system key.
    "shot": (0x6B, 0x4E), "burst": (0x6D, 0x4A),
}
SCANS = dict(zip("WASDELZX", (0x11, 0x1E, 0x1F, 0x20, 0x12, 0x26, 0x2C, 0x2D)))


def key_message(key, down):
    if key in SPECIAL:
        virtual, scan = SPECIAL[key]
    else:
        virtual, scan = key, SCANS[chr(key)]
    return (0x0100 if down else 0x0101), virtual, (1 | (scan << 16) | (0 if down else 0xC0000000))


class Desktop:
    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("The private desktop driver requires Windows")
        kernel = c.WinDLL("kernel32", use_last_error=True)
        user = c.WinDLL("user32", use_last_error=True)
        self.create = api(user, "CreateDesktopW", HANDLE, w.LPCWSTR, POINTER, POINTER, w.DWORD, w.DWORD, POINTER)
        self.close = api(user, "CloseDesktop", w.BOOL, HANDLE)
        self.assign = api(user, "SetThreadDesktop", w.BOOL, HANDLE)
        self.awareness = api(user, "SetThreadDpiAwarenessContext", HANDLE, HANDLE)
        self.current = api(user, "GetThreadDesktop", HANDLE, w.DWORD)
        self.thread = api(kernel, "GetCurrentThreadId", w.DWORD)
        self.launch = api(kernel, "CreateProcessW", w.BOOL, w.LPCWSTR, w.LPWSTR, POINTER, POINTER, w.BOOL,
                          w.DWORD, POINTER, w.LPCWSTR, c.POINTER(Startup), c.POINTER(Process))
        self.dispose = api(kernel, "CloseHandle", w.BOOL, HANDLE)
        self.wait = api(kernel, "WaitForSingleObject", w.DWORD, HANDLE, w.DWORD)
        self.exit_code = api(kernel, "GetExitCodeProcess", w.BOOL, HANDLE, c.POINTER(w.DWORD))
        self.end = api(kernel, "TerminateProcess", w.BOOL, HANDLE, w.UINT)
        self.windows = api(user, "EnumDesktopWindows", w.BOOL, HANDLE, ENUM, w.LPARAM)
        self.owner = api(user, "GetWindowThreadProcessId", w.DWORD, w.HWND, c.POINTER(w.DWORD))
        self.visible = api(user, "IsWindowVisible", w.BOOL, w.HWND)
        self.classname = api(user, "GetClassNameW", c.c_int, w.HWND, w.LPWSTR, c.c_int)
        self.area = api(user, "GetClientRect", w.BOOL, w.HWND, c.POINTER(w.RECT))
        self.dispatch = api(user, "PostMessageW", w.BOOL, w.HWND, w.UINT, w.WPARAM, w.LPARAM)
        self.name = "LumenIris" + uuid.uuid4().hex
        self.process = Process()
        self.window = None

    def owned(self, handle):
        pid = w.DWORD()
        thread = self.owner(handle, c.byref(pid))
        return bool(thread) and thread == self.process.tid and pid.value == self.process.pid

    def running(self):
        if self.wait(self.process.process, 0) == 0x102:  # WAIT_TIMEOUT
            return
        status = w.DWORD()
        require(self.exit_code(self.process.process, c.byref(status)))
        raise RuntimeError(f"Lumen exited before completing the case (status {status.value:#x})")

    def attach(self, timeout):
        @ENUM
        def inspect(handle, unused):
            if self.owned(handle) and self.visible(handle):
                name = c.create_unicode_buffer(64)
                self.classname(handle, name, len(name))
                if name.value == "GLFW30":
                    self.window = handle
            return True

        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            self.running()
            self.windows(self.handle, inspect, 0)
            if self.window:
                return
            time.sleep(0.03)
        raise TimeoutError("No visible GLFW window for the exported process on the private desktop")

    def post(self, message, wparam=0, lparam=0):
        self.running()
        if not self.window or not self.owned(self.window):
            raise RuntimeError("Lost the private Lumen window")
        require(self.dispatch(self.window, message, wparam, lparam))

    def key(self, code, down):
        self.post(*key_message(code, down))

    def mouse(self, dx=0, dy=0, button=None, down=None):
        # GLFW re-centers a disabled pointer after each event poll.
        bounds = w.RECT()
        require(self.area(self.window, c.byref(bounds)))
        x, y = bounds.right // 2 + dx, bounds.bottom // 2 + dy
        point = (x & 0xFFFF) | ((y & 0xFFFF) << 16)
        if button is None:
            self.post(0x0200, 0, point)
        else:
            press, mask = {0: (0x0201, 1), 1: (0x0204, 2), 2: (0x0207, 16)}[button]
            self.post(press if down else press + 1, mask if down else 0, point)

    def scroll(self, steps):
        self.post(0x020A, ((steps * 120) & 0xFFFF) << 16)

    def focus(self, focused):
        self.post(0x0007 if focused else 0x0008)

    def stop(self):
        if self.window and self.owned(self.window):
            self.dispatch(self.window, 0x0010, 0, 0)  # WM_CLOSE to this child only
        if self.wait(self.process.process, 10000) == 0x102:
            require(self.end(self.process.process, 1))
            self.wait(self.process.process, 5000)
            raise RuntimeError("The isolated Lumen process did not close within ten seconds")
        status = w.DWORD()
        require(self.exit_code(self.process.process, c.byref(status)))
        if status.value != 0:
            raise RuntimeError(f"Lumen exited with status {status.value:#x}")

    @contextlib.contextmanager
    def open(self, exe, cwd, captures, size, timeout, *, frame_cap=60):
        # DESKTOP_READOBJECTS, CREATEWINDOW, CREATEMENU, ENUMERATE, WRITEOBJECTS.
        # No permission to switch the visible desktop is requested.
        previous = require(self.current(self.thread()))
        self.handle = require(self.create(self.name, None, None, 0, 0xC7, None))
        try:
            require(self.assign(self.handle))
            previous_dpi = self.awareness(-4)  # Match GLFW per-monitor V2 client pixels.
            try:
                startup = Startup(cb=c.sizeof(Startup), desktop=self.name)
                env = {k: v for k, v in os.environ.items()
                       if not k.upper().startswith(("LUMEN_", "PIXIE_"))}
                env["LUMEN_CAPTURE_DIR"] = str(captures)
                block = c.create_unicode_buffer("".join(f"{k}={v}\0" for k, v in sorted(env.items())) + "\0")
                command = c.create_unicode_buffer(subprocess.list2cmdline([
                    str(exe), "--size", size, "--ups", "60", "--fps", str(frame_cap), "--vsync", "off",
                    "--quit-after", "300",
                ]))
                require(self.launch(str(exe), command, None, None, False, 0x08000400, block, str(cwd),
                                    c.byref(startup), c.byref(self.process)))
                self.dispose(self.process.thread)
                try:
                    self.attach(timeout)
                    yield self
                finally:
                    try:
                        self.stop()
                    finally:
                        self.dispose(self.process.process)
            finally:
                if previous_dpi:
                    self.awareness(previous_dpi)
                require(self.assign(previous))
        finally:
            require(self.close(self.handle))
