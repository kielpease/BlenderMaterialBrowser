"""Quiet background for native dialogs in their independent window canvases."""

import bpy
import gpu
from gpu_extras.batch import batch_for_shader

from .floating import is_panel
from . import floating
from ..config import NAMESPACE, PREFIX, PANEL_ID, APPLY_UNDO



class _PanelDraw:
    """Draw an operator's native RNA fields using a panel's layout."""
    def __init__(self, owner, layout):
        self.owner, self.layout = owner, layout

    def __getattr__(self, name):
        return getattr(self.owner, name)


class BLENDERTOOLBAR_OT_apply_panel(bpy.types.Operator):
    bl_idname = f'{NAMESPACE}.apply_panel'
    bl_label = 'Apply Panel'
    bl_options = {'INTERNAL'}

    def execute(self, context):
        entry = floating._windows.get(context.window.as_pointer())
        if entry is None:
            return {'CANCELLED'}
        owner = entry['owner']
        namespace, name = entry['operator'].split('.')
        kwargs = owner.as_keywords(ignore=tuple(p.identifier for p in owner.rna_type.properties
                                                if p.type == 'COLLECTION' or p.identifier == 'rna_type'))
        result = getattr(getattr(bpy.ops, namespace), name)('EXEC_DEFAULT', **kwargs)
        # Synchronous data edits nested in this launcher do not reliably create
        # an undo step. Opt in per tool, as with the toolbar's data-edit policy.
        if (APPLY_UNDO and 'FINISHED' in result and context.preferences.edit.use_global_undo
                and bpy.ops.ed.undo_push.poll()):
            bpy.ops.ed.undo_push(message=owner.bl_label)
        return result


class BLENDERTOOLBAR_PT_window(bpy.types.Panel):
    bl_label = 'Tool Window'
    bl_idname = PANEL_ID
    bl_space_type = 'TEXT_EDITOR'
    bl_region_type = 'UI'
    bl_ui_units_x = 32

    @classmethod
    def poll(cls, context):
        return is_panel(context)

    def draw(self, context):
        entry = floating._windows.get(context.window.as_pointer())
        if not entry or 'owner' not in entry:
            return
        try:
            with floating.invocation_context(context):
                pass
        except ValueError as error:
            self.layout.label(text=str(error), icon='ERROR')
            return
        owner, layout = entry['owner'], self.layout
        layout.ui_units_x = entry['width'] / 20
        layout.label(text=owner.bl_label)
        layout.separator()
        type(owner).draw(_PanelDraw(owner, layout), context)
        if entry['confirm_text']:
            layout.separator()
            layout.operator(f'{NAMESPACE}.apply_panel', text=entry['confirm_text'])


BLENDERTOOLBAR_OT_apply_panel.__name__ = f'{PREFIX}_OT_apply_panel'
BLENDERTOOLBAR_PT_window.__name__ = PANEL_ID

CLASSES = (BLENDERTOOLBAR_OT_apply_panel, BLENDERTOOLBAR_PT_window)


def draw_background():
    context = bpy.context
    if not is_panel(context):
        return
    shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    shader.bind()
    shader.uniform_float('color', (0.12, 0.12, 0.12, 1))
    batch_for_shader(shader, 'TRI_STRIP', {'pos': ((0, 0), (context.region.width, 0),
                     (0, context.region.height), (context.region.width, context.region.height))}).draw(shader)
