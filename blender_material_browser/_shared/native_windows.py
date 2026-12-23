"""Fit owned Windows frames with public Win32 APIs; no Blender memory access."""

import ctypes
from ctypes import wintypes
import os
import sys


def _api():
    if sys.platform != 'win32':
        return None
    api = ctypes.WinDLL('user32', use_last_error=True)
    api.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    api.GetWindowThreadProcessId.restype = wintypes.DWORD
    api.GetClientRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    api.GetWindowRect.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.RECT))
    api.SetWindowPos.argtypes = (wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int,
                                 ctypes.c_int, ctypes.c_int, wintypes.UINT)
    api.IsWindow.argtypes = (wintypes.HWND,)
    api.IsIconic.argtypes = (wintypes.HWND,)
    api.IsZoomed.argtypes = (wintypes.HWND,)
    api.ShowWindow.argtypes = (wintypes.HWND, ctypes.c_int)
    api.ShowWindow.restype = wintypes.BOOL
    api.BringWindowToTop.argtypes = (wintypes.HWND,)
    api.BringWindowToTop.restype = wintypes.BOOL
    api.SetForegroundWindow.argtypes = (wintypes.HWND,)
    api.SetForegroundWindow.restype = wintypes.BOOL
    api.GetForegroundWindow.restype = wintypes.HWND
    api.GetWindowTextLengthW.argtypes = (wintypes.HWND,)
    api.GetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPWSTR, ctypes.c_int)
    api.SetWindowTextW.argtypes = (wintypes.HWND, wintypes.LPCWSTR)
    return api


def process_windows() -> set[int]:
    """Snapshot native window handles belonging exclusively to this Blender process."""
    api = _api()
    if api is None:
        return set()
    found = set()
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    @callback_type
    def visit(handle, _parameter):
        pid = wintypes.DWORD()
        api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
        if pid.value == os.getpid():
            found.add(int(handle))
        return True

    api.EnumWindows.argtypes = (callback_type, wintypes.LPARAM)
    if not api.EnumWindows(visit, 0):
        raise ctypes.WinError(ctypes.get_last_error())
    return found


def client_size(handle: int) -> tuple[int, int] | None:
    """Return the normal client size of a live process-owned frame."""
    api = _api()
    if api is None or not handle or not api.IsWindow(handle):
        return None
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value != os.getpid() or api.IsIconic(handle) or api.IsZoomed(handle):
        return None
    client = wintypes.RECT()
    if not api.GetClientRect(handle, ctypes.byref(client)):
        return None
    width, height = client.right - client.left, client.bottom - client.top
    return (width, height) if width > 0 and height > 0 else None


def fit_client(handle: int, width: int, height: int) -> None:
    """Resize one newly captured process-owned frame, preserving position/focus."""
    api = _api()
    if api is None or not handle or not api.IsWindow(handle):
        return
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value != os.getpid():
        raise ValueError('The panel window no longer belongs to this Blender process')
    client, outer = wintypes.RECT(), wintypes.RECT()
    if not api.GetClientRect(handle, ctypes.byref(client)) or not api.GetWindowRect(handle, ctypes.byref(outer)):
        raise ctypes.WinError(ctypes.get_last_error())
    frame_x = outer.right - outer.left - client.right
    frame_y = outer.bottom - outer.top - client.bottom
    if not api.SetWindowPos(handle, None, 0, 0, width + frame_x, height + frame_y,
                            0x0002 | 0x0004 | 0x0010):  # NOMOVE | NOZORDER | NOACTIVATE
        raise ctypes.WinError(ctypes.get_last_error())


def foreground_window() -> int:
    """Return the foreground frame only when it belongs to this Blender process."""
    api = _api()
    if api is None:
        return 0
    handle = int(api.GetForegroundWindow() or 0)
    if not handle or not api.IsWindow(handle):
        return 0
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    return handle if pid.value == os.getpid() else 0


def window_rect(handle: int) -> tuple[int, int, int, int] | None:
    """Return screen coordinates for a live window owned by this process."""
    api = _api()
    if api is None or not handle or not api.IsWindow(handle):
        return None
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value != os.getpid():
        return None
    rect = wintypes.RECT()
    if not api.GetWindowRect(handle, ctypes.byref(rect)):
        raise ctypes.WinError(ctypes.get_last_error())
    return rect.left, rect.top, rect.right, rect.bottom


def center_client(handle: int, relative_to: int, width: int, height: int) -> tuple[int, int] | None:
    """Size and center a new owned frame over the invoking Blender frame."""
    api = _api()
    if api is None or not handle or not relative_to or not api.IsWindow(handle) or not api.IsWindow(relative_to):
        return None
    pid, source_pid = wintypes.DWORD(), wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    api.GetWindowThreadProcessId(relative_to, ctypes.byref(source_pid))
    if pid.value != os.getpid() or source_pid.value != os.getpid():
        raise ValueError('Both panel windows must belong to this Blender process')
    client, outer, source = wintypes.RECT(), wintypes.RECT(), wintypes.RECT()
    if (not api.GetClientRect(handle, ctypes.byref(client))
            or not api.GetWindowRect(handle, ctypes.byref(outer))
            or not api.GetWindowRect(relative_to, ctypes.byref(source))):
        raise ctypes.WinError(ctypes.get_last_error())
    frame_x = outer.right - outer.left - client.right
    frame_y = outer.bottom - outer.top - client.bottom
    outer_width, outer_height = width + frame_x, height + frame_y
    x = (source.left + source.right - outer_width) // 2
    y = (source.top + source.bottom - outer_height) // 2
    if not api.SetWindowPos(handle, None, x, y, outer_width, outer_height, 0x0004 | 0x0010):
        raise ctypes.WinError(ctypes.get_last_error())
    return width, height


def focus(handle: int) -> bool:
    """Restore and foreground one live window owned by this Blender process."""
    api = _api()
    if api is None or not handle or not api.IsWindow(handle):
        return False
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value != os.getpid():
        raise ValueError('The panel window no longer belongs to this Blender process')
    api.ShowWindow(handle, 9 if api.IsIconic(handle) else 5)  # SW_RESTORE / SW_SHOW
    api.BringWindowToTop(handle)
    api.SetForegroundWindow(handle)
    return int(api.GetForegroundWindow() or 0) == handle


def window_title(handle: int) -> str | None:
    """Read a process-owned frame title using the public Unicode Windows API."""
    api = _api()
    if api is None or not handle or not api.IsWindow(handle):
        return None
    pid = wintypes.DWORD()
    api.GetWindowThreadProcessId(handle, ctypes.byref(pid))
    if pid.value != os.getpid():
        raise ValueError('The panel window no longer belongs to this Blender process')
    buffer = ctypes.create_unicode_buffer(api.GetWindowTextLengthW(handle) + 1)
    api.GetWindowTextW(handle, buffer, len(buffer))
    return buffer.value


def set_title(handle: int, title: str) -> None:
    """Name only an owned native panel frame; do not alter Blender internals."""
    current = window_title(handle)
    if current is None or current == title:
        return
    api = _api()
    if not api.SetWindowTextW(handle, title):
        raise ctypes.WinError(ctypes.get_last_error())
