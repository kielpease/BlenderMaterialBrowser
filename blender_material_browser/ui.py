"""Independent scene material browser UI."""

import bpy
from ._shared import floating
from ._shared.editors import open_properties
from .actions import (apply_selected_material, prepare_material_assignment, new_material,
                      scene_materials, open_material_graph, graph_label,
                      choose_live_material, refresh_live_browser, preview_material,
                      LIVE_SETTINGS, is_graph_browser)


def draw_material_header(self, context):
    label = graph_label(context)
    if label:
        self.layout.label(text=label, icon='MATERIAL')


class BLENDERTOOLBAR_MATERIALS_PG_material_entry(bpy.types.PropertyGroup):
    material_id: bpy.props.StringProperty()
    is_world: bpy.props.BoolProperty()
    linked: bpy.props.BoolProperty()
    has_nodes: bpy.props.BoolProperty()
    object_count: bpy.props.IntProperty()


class BLENDERTOOLBAR_MATERIALS_UL_scene_materials(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.label(text=item.name, icon='MATERIAL')
        layout.label(text=f'{item.object_count} ' + ('object' if item.object_count == 1 else 'objects'))
        layout.label(text='Linked' if item.linked else 'Local')
        layout.label(text='Nodes' if item.has_nodes else 'No node graph')

    def filter_items(self, context, data, propname):
        items = getattr(data, propname)
        flags = [self.bitflag_filter_item if not self.filter_name or (
            self.filter_name.casefold() in item.name.casefold()) else 0
                 for item in items]
        return flags, []


def _live_selected(self, context):
    choose_live_material(context, self)


def _live_filter_changed(self, context):
    if not self.refreshing and is_graph_browser(context):
        refresh_live_browser(context)


class BLENDERTOOLBAR_MATERIALS_PG_live_browser(bpy.types.PropertyGroup):
    entries: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_MATERIALS_PG_material_entry)
    selected: bpy.props.IntProperty(default=-1, min=-1, update=_live_selected)
    include_unused: bpy.props.BoolProperty(name='Include Unused Materials', default=True, update=_live_filter_changed)
    scene_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    refreshing: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    message: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})


class BLENDERTOOLBAR_MATERIALS_UL_live_materials(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        row = layout.split(factor=0.88)
        row.label(text=item.name, icon='WORLD' if item.is_world else 'MATERIAL')
        if not item.is_world:
            row.label(text=str(item.object_count))

    filter_items = BLENDERTOOLBAR_MATERIALS_UL_scene_materials.filter_items


class BLENDERTOOLBAR_MATERIALS_OT_refresh_live(bpy.types.Operator):
    bl_idname = 'blender_material_browser.refresh_live'
    bl_label = 'Refresh Scene Materials'

    @classmethod
    def poll(cls, context):
        return is_graph_browser(context)

    def execute(self, context):
        refresh_live_browser(context)
        return {'FINISHED'}


class BLENDERTOOLBAR_MATERIALS_PT_live_browser(bpy.types.Panel):
    bl_label = 'Scene Materials'
    bl_space_type = 'NODE_EDITOR'
    bl_region_type = 'UI'
    bl_category = 'Scene Materials'

    @classmethod
    def poll(cls, context):
        return is_graph_browser(context)

    def draw(self, context):
        layout = self.layout
        settings = getattr(context.screen, LIVE_SETTINGS)
        layout.label(text='Choose World or a material to edit its nodes.')
        layout.prop(settings, 'include_unused')
        layout.operator('blender_material_browser.refresh_live', icon='FILE_REFRESH')
        layout.operator('blender_material_browser.new_material', icon='ADD')
        assignment = layout.column(align=True)
        assignment.operator_context = 'INVOKE_DEFAULT'
        assignment.enabled = (0 <= settings.selected < len(settings.entries)
                              and not settings.entries[settings.selected].is_world)
        assignment.operator('blender_material_browser.apply_selected', icon='CHECKMARK')
        assignment.operator('blender_material_browser.apply_entire_object', icon='MESH_DATA')
        column = layout.column()
        column.enabled = settings.scene_id == str(context.scene.as_pointer())
        column.template_list('BLENDERTOOLBAR_MATERIALS_UL_live_materials', '', settings,
                             'entries', settings, 'selected', rows=12)
        material = preview_material(context, settings)
        if material is not None:
            header, body = layout.panel('material_preview', default_closed=True)
            header.label(text='Preview')
            if body is not None:
                body.template_preview(material, show_buttons=True)
        layout.label(text=f'Editing: {graph_label(context) or "Choose a material"}')
        if not column.enabled:
            layout.label(text='Scene changed; refresh the list.', icon='ERROR')
        if settings.message:
            layout.label(text=settings.message, icon='INFO')


class BLENDERTOOLBAR_MATERIALS_OT_new_material(bpy.types.Operator):
    bl_idname = 'blender_material_browser.new_material'
    bl_label = 'New Material'
    bl_options = {'UNDO'}
    name: bpy.props.StringProperty(name='Name', default='Material')

    @classmethod
    def poll(cls, context):
        return is_graph_browser(context)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        new_material(context, self.name)
        return {'FINISHED'}


class _ApplyMaterial:
    bl_options = {'UNDO'}
    entire_object = False

    @classmethod
    def poll(cls, context):
        return is_graph_browser(context)

    def invoke(self, context, event):
        try:
            _, _, warnings, _ = prepare_material_assignment(context, entire_object=self.entire_object)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        if warnings:
            message = warnings[0]
            if len(warnings) > 1:
                message += f' {len(warnings) - 1} more UV compatibility warning(s).'
            return context.window_manager.invoke_confirm(
                self, event, title='Missing UV Maps', message=message,
                confirm_text='Apply Anyway', icon='WARNING', translate=False)
        return self.execute(context)

    def execute(self, context):
        warnings = []
        try:
            count = apply_selected_material(
                context, entire_object=self.entire_object, warn=warnings.append)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        for warning in warnings:
            self.report({'WARNING'}, warning)
        if not warnings:
            self.report({'INFO'}, f'Applied material to {count} object(s)')
        return {'FINISHED'}


class BLENDERTOOLBAR_MATERIALS_OT_apply_selected(_ApplyMaterial, bpy.types.Operator):
    bl_idname = 'blender_material_browser.apply_selected'
    bl_label = 'Apply to Active Material Slot'
    bl_description = 'Replace the active material slot on each selected object'


class BLENDERTOOLBAR_MATERIALS_OT_apply_entire_object(_ApplyMaterial, bpy.types.Operator):
    bl_idname = 'blender_material_browser.apply_entire_object'
    bl_label = 'Apply to Entire Object'
    bl_description = 'Apply the material to every face on selected meshes, keeping their material slots'
    entire_object = True


def _refresh_materials(self, context):
    self.entries.clear()
    for material, count in scene_materials(context.scene, self.include_unused):
        item = self.entries.add()
        item.name, item.material_id, item.object_count = material.name, str(material.as_pointer()), count
        item.linked, item.has_nodes = material.library is not None, material.node_tree is not None
    self.selected = min(self.selected, max(0, len(self.entries) - 1))


class BLENDERTOOLBAR_MATERIALS_OT_open_material_nodes(bpy.types.Operator):
    bl_idname = 'blender_material_browser.open_material_nodes'
    bl_label = 'Open Material Nodes'
    material_id: bpy.props.StringProperty()
    viewport_id: bpy.props.StringProperty()

    def execute(self, context):
        try:
            error = open_material_graph(context, self.material_id, self.viewport_id)
        except (RuntimeError, TypeError, ValueError) as failure:
            error = str(failure)
        if error:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_MATERIALS_OT_scene_materials(bpy.types.Operator):
    bl_idname = 'blender_material_browser.open'
    bl_label = 'Scene Materials'
    bl_description = 'Open the live Shader Editor with the Scene Materials sidebar'

    def invoke(self, context, event):
        return self.execute(context)

    def execute(self, context):
        from .actions import open_scene_materials
        error = open_scene_materials(context)
        if error:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


class BLENDERTOOLBAR_MATERIALS_OT_full_properties(bpy.types.Operator):
    bl_idname = 'blender_material_browser.full_properties'
    bl_label = 'Open Full Material Properties'

    def execute(self, context):
        error = open_properties(context, 'MATERIAL')
        if error:
            self.report({'WARNING'}, error)
            return {'CANCELLED'}
        return {'FINISHED'}


CLASSES = (BLENDERTOOLBAR_MATERIALS_PG_material_entry, BLENDERTOOLBAR_MATERIALS_UL_scene_materials,
           BLENDERTOOLBAR_MATERIALS_PG_live_browser, BLENDERTOOLBAR_MATERIALS_UL_live_materials,
           BLENDERTOOLBAR_MATERIALS_OT_refresh_live, BLENDERTOOLBAR_MATERIALS_OT_new_material,
           BLENDERTOOLBAR_MATERIALS_OT_apply_selected, BLENDERTOOLBAR_MATERIALS_OT_apply_entire_object,
           BLENDERTOOLBAR_MATERIALS_PT_live_browser,
           BLENDERTOOLBAR_MATERIALS_OT_open_material_nodes, BLENDERTOOLBAR_MATERIALS_OT_scene_materials, BLENDERTOOLBAR_MATERIALS_OT_full_properties)
