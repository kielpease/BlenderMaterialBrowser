"""Remember the normal size of owned Scene Materials windows on Windows."""

from dataclasses import dataclass
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import monotonic

import bpy
from bpy.app.handlers import persistent

from ._shared import native_windows


_FILENAME = 'blender_material_browser_window.json'
_INTERVAL = 0.15
_SETTLE_TIME = 0.4
_MIN_FIRST_HEIGHT = 220


@dataclass
class _Window:
    handle: int
    size: tuple[int, int]


_windows: dict[int, _Window] = {}
_pending: tuple[int, int] | None = None
_save_at = 0.0


def _path():
    directory = bpy.utils.user_resource('CONFIG')
    return Path(directory) / _FILENAME if directory else None


def _read_size():
    path = _path()
    if path is None:
        return None
    try:
        width, height = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError, TypeError):
        return None
    if all(type(value) is int and 0 < value <= 32768 for value in (width, height)):
        return width, height
    return None


def _save_pending():
    global _pending
    size, _pending = _pending, None
    path = _path()
    if size is None or path is None:
        return
    temporary = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode='w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temporary = Path(stream.name)
            json.dump(size, stream)
        temporary.replace(path)
    except OSError as error:
        print(f'Material Browser: could not remember window size: {error}')
        if temporary is not None:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass


def _observe(entry):
    global _pending, _save_at
    size = native_windows.client_size(entry.handle)
    if size is not None and size != entry.size:
        entry.size = size
        _pending = size
        _save_at = monotonic() + _SETTLE_TIME


def _poll():
    global _pending
    active = {window.as_pointer() for window in bpy.context.window_manager.windows}
    closed = False
    for key, entry in tuple(_windows.items()):
        if key in active:
            _observe(entry)
        else:
            _windows.pop(key)
            closed = True
            if _pending is None and _read_size() is None:
                _pending = entry.size
    if _pending is not None and (closed or monotonic() >= _save_at):
        _save_pending()
    return _INTERVAL if _windows else None


<<<<<<< HEAD
def track(window, handle, original_area_size=None):
=======
def track(window, handle, initial_size=None):
>>>>>>> a8dd0ebd57da258594fd65b86c5b5d7f8787e146
    """Apply the initial or saved size, then watch this browser for manual resizes."""
    initial = native_windows.client_size(handle)
    if initial is None:
        return
<<<<<<< HEAD
    width, height = original_area_size or initial
=======
    width, height = initial_size or initial
>>>>>>> a8dd0ebd57da258594fd65b86c5b5d7f8787e146
    size = _pending or _read_size() or (width, min(height, max(_MIN_FIRST_HEIGHT, round(height / 2))))
    native_windows.fit_client(handle, *size)
    _windows[window.as_pointer()] = _Window(handle, native_windows.client_size(handle) or size)
    if not bpy.app.timers.is_registered(_poll):
        bpy.app.timers.register(_poll, first_interval=_INTERVAL)


@persistent
def stop(*_args):
    """Save pending measurements and release window tracking before load or disable."""
    if bpy.app.timers.is_registered(_poll):
        bpy.app.timers.unregister(_poll)
    for entry in _windows.values():
        _observe(entry)
    _windows.clear()
    if _pending is not None:
        _save_pending()
