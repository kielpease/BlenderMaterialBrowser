"""Independent scene material browser UI."""

import bpy
from ._shared import floating
from ._shared.editors import open_properties
from .actions import scene_materials, open_material_graph, graph_label


def draw_material_header(self, context):
    label = graph_label(context)
    if label:
        self.layout.label(text=label, icon='MATERIAL')


class BLENDERTOOLBAR_MATERIALS_PG_material_entry(bpy.types.PropertyGroup):
    material_id: bpy.props.StringProperty()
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
    bl_label = 'Material Browser'
    entries: bpy.props.CollectionProperty(type=BLENDERTOOLBAR_MATERIALS_PG_material_entry)
    selected: bpy.props.IntProperty(default=0)
    include_unused: bpy.props.BoolProperty(name='Include Materials Unused in This Scene', update=_refresh_materials)
    viewport_id: bpy.props.StringProperty(options={'HIDDEN'})

    cancel = floating.cancel_window
    modal = floating.modal

    def invoke(self, context, event):
        opening = floating.begin(self, context)
        if opening is not None:
            return opening
        self.viewport_id = floating.source_area_id(context)
        _refresh_materials(self, context)
        return floating.show(self, context, width=640, confirm_text='Close')

    def draw(self, context):
        layout = self.layout
        layout.prop(self.properties, 'include_unused')
        layout.template_list('BLENDERTOOLBAR_MATERIALS_UL_scene_materials', '', self.properties, 'entries', self.properties, 'selected', rows=8)
        if not self.entries:
            layout.label(text='No materials are assigned to objects in this scene.')
        if 0 <= self.selected < len(self.entries):
            material = self.entries[self.selected]
            if material is not None:
                row = layout.row()
                row.enabled = material.has_nodes
                command = row.operator('blender_material_browser.open_material_nodes', text='Open Selected Material Node Graph', icon='NODE_MATERIAL')
                command.material_id, command.viewport_id = material.material_id, self.viewport_id
                if material.linked:
                    layout.label(text='Linked material: inspect the graph; editing may be restricted.')
                if not material.has_nodes:
                    layout.label(text='This material has no node graph. Enable nodes in Material Properties.')
        row = layout.row()
        row.enabled = context.active_object is not None
        command = row.operator('blender_material_browser.full_properties', text='Active Object Material Properties')


    @floating.close_on_finish
    def execute(self, context):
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
           BLENDERTOOLBAR_MATERIALS_OT_open_material_nodes, BLENDERTOOLBAR_MATERIALS_OT_scene_materials, BLENDERTOOLBAR_MATERIALS_OT_full_properties)
