"""Run with Blender --background --factory-startup --python-exit-code 1."""
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import blender_material_browser as addon
from blender_material_browser import actions


def mesh_object(name, slots, indices, uv_names=()):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [],
                     [(0, 1, 2), (0, 2, 3)][:len(indices)])
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for material in slots:
        mesh.materials.append(material)
    for face, index in zip(mesh.polygons, indices):
        face.material_index = index
    for name in uv_names:
        mesh.uv_layers.new(name=name)
    return obj


def select(*objects):
    for obj in bpy.context.view_layer.objects:
        obj.select_set(obj in objects)
    bpy.context.view_layer.objects.active = objects[0]


def choose(material):
    actions.refresh_live_browser(bpy.context)
    settings = bpy.context.screen.blender_material_browser
    settings.selected = next(i for i, row in enumerate(settings.entries) if row.name == material.name)
    assert bpy.context.space_data.node_tree == material.node_tree


def materials(obj):
    return [slot.material for slot in obj.material_slots]


bpy.ops.wm.read_factory_settings(use_empty=True)
addon.register()
old = bpy.data.materials.new('Original')
unused = bpy.data.materials.new('Unused')
native = bpy.data.materials.new('Native Blender')
converted = bpy.data.materials.new('Converted FloorPlan')
for material in (native, converted):
    material.use_nodes = True
image = bpy.data.images.new('Floor bitmap fixture', 8, 8)
for material in (native, converted):
    tree = material.node_tree
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.image = image
    tree.links.new(texture.outputs['Color'], tree.nodes.get('Principled BSDF').inputs['Base Color'])
    if material == native:
        tree.links.new(tree.nodes.new('ShaderNodeTexCoord').outputs['UV'], texture.inputs['Vector'])
    else:
        uv = tree.nodes.new('ShaderNodeUVMap')
        uv.uv_map = 'Max UV 1'
        tree.links.new(uv.outputs['UV'], texture.inputs['Vector'])
native.node_tree.nodes.new('ShaderNodeUVMap')
inner = bpy.data.node_groups.new('Detail group', 'ShaderNodeTree')
inner.nodes.new('ShaderNodeUVMap').uv_map = 'Detail UV'
outer = bpy.data.node_groups.new('Outer group', 'ShaderNodeTree')
for _ in range(2):
    outer.nodes.new('ShaderNodeGroup').node_tree = inner
converted.node_tree.nodes.new('ShaderNodeGroup').node_tree = outer
assert actions.required_uv_maps(converted.node_tree) == {'Max UV 1', 'Detail UV'}
assert not actions.required_uv_maps(native.node_tree)

multi = mesh_object('Multi', [old, old, unused], [0, 1], ['UVMap'])
multi.active_material_index = 2
peer = multi.copy()
peer.name = 'Unselected shared mesh'
bpy.context.collection.objects.link(peer)
single = mesh_object('Single', [old], [0], ['Max UV 1', 'Detail UV'])
no_uv = mesh_object('No UV', [old], [0])
slotless = mesh_object('Slotless', [], [0], ['UVMap'])
empty_slot = mesh_object('Empty slot', [None], [0])
empty_mesh = mesh_object('Empty mesh', [old], [])
window = bpy.context.window
area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
area.type = 'NODE_EDITOR'
area.ui_type = 'ShaderNodeTree'
actions._graph_labels[window.as_pointer()] = {
    'area': area.as_pointer(), 'source_window': window.as_pointer(),
}

with bpy.context.temp_override(window=window, area=area):
    select(multi, single, no_uv)
    choose(converted)
    _, _, uv_warnings, slot_warnings = actions.prepare_material_assignment(bpy.context)
    assert len(uv_warnings) == 4, uv_warnings
    assert all('Converted FloorPlan' in warning for warning in uv_warnings)
    assert any("'Multi' only contains 'UVMap'" in warning for warning in uv_warnings)
    assert any("'No UV' has no UV maps" in warning for warning in uv_warnings)
    assert not any('Single' in warning for warning in uv_warnings)
    assert len(slot_warnings) == 1 and 'slot 3' in slot_warnings[0]
    assert materials(multi) == [old, old, unused]
    assert bpy.ops.blender_material_browser.apply_selected() == {'FINISHED'}
    assert materials(multi) == [old, old, converted]
    assert materials(single) == materials(no_uv) == [converted]
    assert materials(peer) == [old, old, unused]

    select(multi, empty_slot, slotless, empty_mesh)
    choose(native)
    assert not actions.prepare_material_assignment(bpy.context, entire_object=True)[2]
    assert bpy.ops.blender_material_browser.apply_entire_object() == {'FINISHED'}
    assert materials(multi) == [native, native, converted]
    assert materials(peer) == [old, old, unused]
    assert materials(empty_slot) == materials(slotless) == materials(empty_mesh) == [native]
    assert slotless.material_slots[0].link == 'OBJECT'
    assert slotless.data.materials[0] is None
    evaluated = slotless.evaluated_get(bpy.context.evaluated_depsgraph_get())
    assert evaluated.material_slots[evaluated.data.polygons[0].material_index].material.original == native
    native_users = native.users
    assert bpy.ops.blender_material_browser.apply_entire_object() == {'FINISHED'}
    assert native.users == native_users and len(slotless.material_slots) == 1
    assert [face.material_index for face in multi.data.polygons] == [0, 1]
    assert multi.active_material_index == 2
    assert tuple(multi.data.uv_layers.keys()) == ('UVMap',)
    assert native.node_tree.nodes.get('Image Texture').image == image
    assert converted.node_tree.nodes.get('Image Texture').image == image
    assert converted.node_tree.nodes.get('UV Map').uv_map == 'Max UV 1'

addon.unregister()
print('MATERIAL_ASSIGNMENT_PASSED', bpy.app.version_string)
