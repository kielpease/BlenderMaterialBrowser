"""Explicit ordered registration and reverse cleanup for this tool only."""

from contextlib import ExitStack
import bpy
from . import ui
from ._shared import floating, ui as window_ui
from . import actions, window_size

_resources = None


def register():
    global _resources
    if _resources is not None:
        return
    with ExitStack() as resources:
        for cls in (*window_ui.CLASSES, *ui.CLASSES):
            bpy.utils.register_class(cls)
            resources.callback(bpy.utils.unregister_class, cls)
        setattr(bpy.types.Screen, actions.LIVE_SETTINGS,
                bpy.props.PointerProperty(type=ui.BLENDERTOOLBAR_MATERIALS_PG_live_browser))
        resources.callback(delattr, bpy.types.Screen, actions.LIVE_SETTINGS)
        handle = bpy.types.SpaceTextEditor.draw_handler_add(window_ui.draw_background, (), 'WINDOW', 'POST_PIXEL')
        resources.callback(bpy.types.SpaceTextEditor.draw_handler_remove, handle, 'WINDOW')
        bpy.app.handlers.load_pre.append(floating.on_load)
        resources.callback(bpy.app.handlers.load_pre.remove, floating.on_load)
        bpy.app.handlers.load_post.append(floating.after_load)
        resources.callback(bpy.app.handlers.load_post.remove, floating.after_load)
        for handlers in (bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
            handlers.append(floating.after_history)
            resources.callback(handlers.remove, floating.after_history)
            handlers.append(actions.refresh_after_history)
            resources.callback(handlers.remove, actions.refresh_after_history)
        bpy.types.NODE_HT_header.append(ui.draw_material_header)
        resources.callback(bpy.types.NODE_HT_header.remove, ui.draw_material_header)
        bpy.app.handlers.load_pre.append(actions.cancel_framing)
        resources.callback(bpy.app.handlers.load_pre.remove, actions.cancel_framing)
        resources.callback(actions.cancel_framing)
        resources.callback(floating.close_all)
        bpy.app.handlers.load_pre.append(window_size.stop)
        resources.callback(bpy.app.handlers.load_pre.remove, window_size.stop)
        resources.callback(window_size.stop)
        floating.after_load()
        _resources = resources.pop_all()


def unregister():
    global _resources
    if _resources is not None:
        resources, _resources = _resources, None
        resources.close()
