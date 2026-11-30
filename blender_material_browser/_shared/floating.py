"""Own native panel windows and retain their original invocation context."""

from contextlib import contextmanager
from functools import wraps
import bpy
from bpy.app.handlers import persistent
from . import native_windows
from ..config import NAMESPACE, PANEL_ID, WINDOW_WIDTH, WINDOW_HEIGHT

_windows = {}
_closing = set()
_canvases = set()
_recover_after_load = False
CANVAS_MARKER = f'{NAMESPACE}_panel_canvas'



def _operator_id(identifier):
    if '_OT_' in identifier:
        namespace, name = identifier.split('_OT_', 1)
        return f'{namespace.lower()}.{name}'
    return identifier


def is_panel(context, operator=None):
    entry = _windows.get(context.window.as_pointer()) if context.window else None
    return bool(entry and (operator is None or entry['operator'] == _operator_id(operator)))


def source_area_id(context):
    entry = _windows.get(context.window.as_pointer()) if context.window else None
    return str(entry['origin_area']) if entry else str(context.area.as_pointer())


@contextmanager
def invocation_context(context, area_id=None):
    """Resolve a panel's source window/screen/area; never substitute its canvas."""
    entry = _windows.get(context.window.as_pointer()) if context.window else None
    if entry is None:
        yield context
        return
    window = next((w for w in context.window_manager.windows if w.as_pointer() == entry['origin_window']), None)
    if (window is None or window.screen.as_pointer() != entry['origin_screen']
            or window.scene.as_pointer() != entry['origin_scene']
            or window.view_layer.as_pointer() != entry['origin_layer']):
        raise ValueError('The source window, workspace or scene changed; reopen this panel')
    pointer = str(area_id) if area_id else str(entry['origin_area'])
    area = next((a for a in window.screen.areas if str(a.as_pointer()) == pointer), None)
    if area is None:
        raise ValueError('The source editor is no longer available; reopen this panel')
    region = next((r for r in area.regions if r.type == 'WINDOW'), None)
    if region is None:
        raise ValueError('The source editor has no window region')
    with context.temp_override(window=window, area=area, region=region):
        yield context


def begin(operator, context):
    """Open a native OS window, or allow its first inner dialog invocation."""
    if bpy.app.background:
        operator.report({'WARNING'}, 'Floating panels require an interactive Blender window')
        return {'CANCELLED'}
    identifier = _operator_id(operator.bl_idname)
    current = _windows.get(context.window.as_pointer()) if context.window else None
    if current and current['operator'] == identifier and current.pop('launching', False):
        return None
    kwargs = operator.as_keywords(ignore=tuple(prop.identifier for prop in operator.rna_type.properties
                                              if prop.type == 'COLLECTION' or prop.identifier == 'rna_type'))
    # Passing untouched defaults can trigger update callbacks before invoke
    # initializes live scene values (notably the render engine selector).
    kwargs = {key: value for key, value in kwargs.items() if operator.properties.is_property_set(key)}
    window = None
    try:
        with invocation_context(context) as source:
            origin = {'origin_window': source.window.as_pointer(), 'origin_screen': source.screen.as_pointer(),
                      'origin_area': source.area.as_pointer(), 'origin_scene': source.scene.as_pointer(),
                      'origin_layer': source.view_layer.as_pointer()}
            # Duplicate a useful-sized area, rather than the thin toolbar strip.
            area = max(source.screen.areas, key=lambda a: a.width * a.height)
            region = next(r for r in area.regions if r.type == 'WINDOW')
            before = {w.as_pointer() for w in source.window_manager.windows}
            native_before = native_windows.process_windows()
            with source.temp_override(area=area, region=region):
                result = bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
            if 'FINISHED' not in result:
                raise ValueError('Blender could not create a floating panel window')
            window = next(w for w in source.window_manager.windows if w.as_pointer() not in before)
            native_new = native_windows.process_windows() - native_before
            window.scene = source.scene
            window.view_layer = source.view_layer
        area = window.screen.areas[0]
        with context.temp_override(window=window, area=area):
            area.type = 'TEXT_EDITOR'
            canvas = bpy.data.texts.new(operator.bl_label)
            canvas.use_fake_user = False
            canvas[CANVAS_MARKER] = True
            _canvases.add(canvas.name)
            space = area.spaces.active
            space.text = canvas
            space.show_region_header = False
            space.show_region_footer = False
            space.show_region_ui = False
            space.show_line_numbers = False
            # Fullscreen this editor only, retaining the OS frame and source workspace.
            # Unlike hidden-region flags alone, this removes their reveal arrows.
            region = next(r for r in area.regions if r.type == 'WINDOW')
            with context.temp_override(region=region):
                if bpy.ops.screen.screen_full_area(use_hide_panels=True) != {'FINISHED'}:
                    raise ValueError('Blender could not hide the panel editor chrome')
            area = window.screen.areas[0]
            window.screen[CANVAS_MARKER] = True
            _windows[window.as_pointer()] = {**origin, 'operator': identifier,
                                             'area': area.as_pointer(), 'canvas': canvas.name,
                                             'native_handle': next(iter(native_new)) if len(native_new) == 1 else 0,
                                             'launching': True}
            entry = _windows[window.as_pointer()]
            entry['pending_invoke'] = kwargs
            entry['attempts'] = 0
            if entry['native_handle']:
                scale = context.preferences.system.ui_scale or 1
                origin_window = next(w for w in context.window_manager.windows if w.as_pointer() == origin['origin_window'])
                size = (max(201, min(int((WINDOW_WIDTH + 45) * scale), origin_window.width - 24)),
                        max(201, min(int(WINDOW_HEIGHT * scale), origin_window.height - 80)))
                native_windows.fit_client(entry['native_handle'], *size)
                entry['fitted_size'] = size
            if not bpy.app.timers.is_registered(_maintain):
                bpy.app.timers.register(_maintain, first_interval=0.2)
        return {'FINISHED'}
    except (RuntimeError, ValueError, StopIteration, OSError) as error:
        if window is not None and window.as_pointer() in _windows:
            _closing.add(window.as_pointer())
        operator.report({'ERROR'}, str(error))
        return {'CANCELLED'}


def show(operator, context, width=600, confirm_text=''):
    """Keep native controls open without the dialog API's automatic Cancel footer."""
    entry = _windows[context.window.as_pointer()]
    entry.update(owner=operator, title=operator.bl_label, width=width,
                 confirm_text='' if confirm_text == 'Close' else confirm_text)
    bpy.ops.wm.call_panel(name=PANEL_ID, keep_open=True)
    context.window_manager.modal_handler_add(operator)
    return {'RUNNING_MODAL'}


def modal(self, context, event):
    key = context.window.as_pointer()
    if key not in _windows or key in _closing:
        return {'CANCELLED'}
    if event.type == 'ESC' and event.value == 'PRESS':
        cancel_window(self, context)
        return {'CANCELLED'}
    return {'PASS_THROUGH'}


def cancel_window(self, context):
    """Close only the native window owned by this dialog operator."""
    if is_panel(context, self.bl_idname):
        _closing.add(context.window.as_pointer())


def close_on_finish(function):
    """Defer window closure until Blender has completed the dialog callback."""
    @wraps(function)
    def wrapped(self, context):
        result = function(self, context)
        if result.intersection({'FINISHED', 'CANCELLED'}):
            cancel_window(self, context)
        return result
    return wrapped


def _discard_canvas():
    active = {entry['canvas'] for entry in _windows.values()}
    for name in list(_canvases):
        text = bpy.data.texts.get(name)
        if text is None:
            _canvases.discard(name)
        elif name not in active and text.get(CANVAS_MARKER):
            # Closed temporary screens can retain a text reference outside
            # bpy.data.screens. Public datablock removal unlinks those too.
            bpy.data.texts.remove(text, do_unlink=True)
            _canvases.discard(name)


def _detach_canvas(name):
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if (space.type == 'TEXT_EDITOR' and space.text is not None
                        and space.text.name == name and space.text.get(CANVAS_MARKER)):
                    space.text = None


def _maintain():
    global _recover_after_load
    live = {w.as_pointer(): w for w in bpy.context.window_manager.windows}
    if _recover_after_load:
        _recover_after_load = False
        for key, window in live.items():
            if len(window.screen.areas) != 1:
                continue
            area = window.screen.areas[0]
            if area.type != 'TEXT_EDITOR':
                continue
            text = area.spaces.active.text
            if window.screen.get(CANVAS_MARKER) or (text is not None and text.get(CANVAS_MARKER)):
                entry = _windows.setdefault(key, {'operator': ''})
                entry.update(area=area.as_pointer(), canvas=text.name if text else '', close_after_load=True)
                if text is not None:
                    _canvases.add(text.name)
                _closing.add(key)
    for key in list(_windows):
        if key not in live or key in _closing:
            entry = _windows.pop(key)
            _closing.discard(key)
            window = live.get(key)
            area = next((a for a in window.screen.areas if a.as_pointer() == entry['area']), None) if window else None
            owned = (area is not None and area.type == 'TEXT_EDITOR' and area.spaces.active.text is not None
                     and area.spaces.active.text.name == entry['canvas']
                     and area.spaces.active.text.get(CANVAS_MARKER))
            if window is not None and entry.get('close_after_load'):
                # File reading can restore this same owned native frame with an
                # entirely new editor/area, so its old canvas identity cannot match.
                area = window.screen.areas[0]
                owned = True
            _detach_canvas(entry['canvas'])
            if window is not None and CANVAS_MARKER in window.screen:
                del window.screen[CANVAS_MARKER]
            if owned:
                with bpy.context.temp_override(window=window, area=area,
                        region=next(r for r in area.regions if r.type == 'WINDOW')):
                    if len(bpy.context.window_manager.windows) > 1:
                        bpy.ops.wm.window_close()
                    else:
                        # Cleanup must never quit the last application window.
                        if window.screen.show_fullscreen:
                            bpy.ops.screen.screen_full_area(use_hide_panels=True)
                        window.screen.areas[0].spaces.active.show_region_header = True
            for other in bpy.context.window_manager.windows:
                for area in other.screen.areas:
                    area.tag_redraw()
    _discard_canvas()
    for key, entry in _windows.items():
        if entry.get('title') and entry.get('native_handle'):
            window = live.get(key)
            area = next((a for a in window.screen.areas if a.as_pointer() == entry['area']), None) if window else None
            if area is not None and area.type == 'TEXT_EDITOR' and area.spaces.active.text is not None and area.spaces.active.text.get(CANVAS_MARKER):
                try:
                    native_windows.set_title(entry['native_handle'], entry['title'])
                except (OSError, ValueError) as error:
                    print(f'Panel title update failed: {error}')
                    entry['native_handle'] = 0
        if 'pending_invoke' in entry:
            window = live.get(key)
            if window is None:
                continue
            size = entry.get('fitted_size')
            entry['attempts'] += 1
            if size and (abs(window.width - size[0]) > 5 or abs(window.height - size[1]) > 5):
                if entry['attempts'] >= 15:
                    print(f'{NAMESPACE}: native panel resize did not complete')
                    _closing.add(key)
                continue
            try:
                area = next(a for a in window.screen.areas if a.as_pointer() == entry['area'])
                namespace, name = entry['operator'].split('.')
                kwargs = entry.pop('pending_invoke')
                with bpy.context.temp_override(window=window, area=area,
                        region=next(r for r in area.regions if r.type == 'WINDOW')):
                    result = getattr(getattr(bpy.ops, namespace), name)('INVOKE_DEFAULT', **kwargs)
                if 'RUNNING_MODAL' not in result:
                    raise ValueError('Blender could not display the floating panel')
            except (RuntimeError, TypeError, ValueError, StopIteration) as error:
                print(f'{NAMESPACE}: unable to open panel: {error}')
                _closing.add(key)
    return 0.2 if _windows else None


@persistent
def on_load(*_args):
    """Queue owned panel closure before file loading invalidates source identities."""
    for entry in _windows.values():
        entry['close_after_load'] = True
    _closing.update(_windows)


@persistent
def after_load(*_args):
    global _recover_after_load
    # Native windows are matched after load_post. Inspect them on the next
    # event-loop turn, before old canvas references are detached.
    _recover_after_load = True
    if not bpy.app.timers.is_registered(_maintain):
        bpy.app.timers.register(_maintain, first_interval=0.1)


@persistent
def after_history(*_args):
    """Queue cleanup of temporary canvases restored by global Undo/Redo."""
    _canvases.update(text.name for text in bpy.data.texts if text.get(CANVAS_MARKER))
    if _canvases and not bpy.app.timers.is_registered(_maintain):
        bpy.app.timers.register(_maintain, first_interval=0.1)


def close_all():
    """Close owned windows before unregistering their operator/property classes."""
    if bpy.app.timers.is_registered(_maintain):
        bpy.app.timers.unregister(_maintain)
    _canvases.update(text.name for text in bpy.data.texts if text.get(CANVAS_MARKER))
    _closing.update(_windows)
    _maintain()
    _windows.clear()
    _closing.clear()
    _discard_canvas()
    _canvases.clear()
