"""Native Windows preflight, serialization and write-through renames."""
import contextlib
import ctypes as ct
from ctypes import wintypes as w
import os
from pathlib import Path
import winreg

kernel = ct.WinDLL("kernel32", use_last_error=True)


def api(name, result, *args):
    fn = getattr(kernel, name)
    fn.restype, fn.argtypes = result, args
    return fn


close = api("CloseHandle", w.BOOL, w.HANDLE)
mutex = api("CreateMutexW", w.HANDLE, w.LPVOID, w.BOOL, w.LPCWSTR)
move = api("MoveFileExW", w.BOOL, w.LPCWSTR, w.LPCWSTR, w.DWORD)
system = api("GetWindowsDirectoryW", w.UINT, w.LPWSTR, w.UINT)


def powershell():
    buf = ct.create_unicode_buffer(32768)
    if not 0 < system(buf, len(buf)) < len(buf):
        raise ct.WinError(ct.get_last_error())
    return Path(buf.value) / "SysWOW64/WindowsPowerShell/v1.0/powershell.exe"


@contextlib.contextmanager
def exclusive(game):
    st = game.stat()
    name = f"Global\\RDR1Reticle-{st.st_dev:x}-{st.st_ino:x}"
    ct.set_last_error(0)
    handle = mutex(None, False, name)
    error = ct.get_last_error()
    if not handle:
        raise ct.WinError(error)
    try:
        if error == 183:
            raise RuntimeError("Another installation check or transaction is in progress.")
        yield
    finally:
        close(handle)


def commit(src, dst, replace=True):
    # MOVEFILE_WRITE_THROUGH. No cross-volume copy fallback.
    if not move(str(src), str(dst), 8 | int(replace)):
        raise ct.WinError(ct.get_last_error())


class Process(ct.Structure):
    _fields_ = [
        ("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD),
        ("heap", ct.c_size_t), ("module", w.DWORD), ("threads", w.DWORD),
        ("parent", w.DWORD), ("priority", w.LONG), ("flags", w.DWORD),
        ("name", w.WCHAR * 260),
    ]


def idle():
    snapshot = api("CreateToolhelp32Snapshot", w.HANDLE, w.DWORD, w.DWORD)
    first = api("Process32FirstW", w.BOOL, w.HANDLE, ct.POINTER(Process))
    following = api("Process32NextW", w.BOOL, w.HANDLE, ct.POINTER(Process))
    handle = snapshot(2, 0)
    if handle == w.HANDLE(-1).value:
        raise ct.WinError(ct.get_last_error())
    try:
        entry = Process()
        entry.size = ct.sizeof(entry)
        if not first(handle, ct.byref(entry)):
            raise ct.WinError(ct.get_last_error())
        while True:
            if entry.name.casefold() in {
                "rdr.exe", "playrdr.exe", "rdrmessage.exe", "launcher.exe",
                "rockstarservice.exe", "launcherpatcher.exe", "rockstarsteamhelper.exe",
            }:
                raise ValueError("Close Red Dead Redemption and its launcher first.")
            if not following(handle, ct.byref(entry)):
                if ct.get_last_error() != 18:
                    raise ct.WinError(ct.get_last_error())
                break
    finally:
        close(handle)
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam\Apps\2668510") as key:
        if winreg.QueryValueEx(key, "Running")[0] != 0:
            raise ValueError("Wait for Steam to show Play before installing or removing.")


def library():
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
        return Path(winreg.QueryValueEx(key, "SteamPath")[0]) / "steamapps"
