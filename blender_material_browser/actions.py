"""Scene material discovery and selected-graph opening without object selection changes."""

import bpy
from bpy.app.handlers import persistent
from ._shared import floating

_fit_jobs = {}
_graph_labels = {}


def graph_label(context):
    """Identify only windows opened by this browser; do not scan materials in draw."""
    if context.window is None or context.area is None:
        return None
    entry = _graph_labels.get(context.window.as_pointer())
    space = context.space_data
    if (entry and context.area.as_pointer() == entry['area'] and space.type == 'NODE_EDITOR'
            and space.pin and space.node_tree and space.node_tree.as_pointer() == entry['tree']):
        return entry['name']
    return None


def _frame_graphs():
    """Wait for native node dimensions to exist before fitting the graph."""
    for key, job in list(_fit_jobs.items()):
        window = next((w for w in bpy.context.window_manager.windows if w.as_pointer() == key), None)
        area = next((a for a in window.screen.areas if a.as_pointer() == job['area']), None) if window else None
        if area is None or area.type != 'NODE_EDITOR':
            _fit_jobs.pop(key, None)
            _graph_labels.pop(key, None)
            continue
        space = area.spaces.active
        if space.node_tree is None or space.node_tree.as_pointer() != job['tree']:
            _fit_jobs.pop(key, None)
            continue
        job['attempts'] += 1
        region = next((r for r in area.regions if r.type == 'WINDOW'), None)
        ready = any(node.dimensions.x > 0 for node in space.node_tree.nodes) or not space.node_tree.nodes
        if region is not None and ready:
            try:
                with bpy.context.temp_override(window=window, area=area, region=region):
                    if bpy.ops.node.view_all.poll():
                        bpy.ops.node.view_all('EXEC_DEFAULT')
                        _fit_jobs.pop(key, None)
                        continue
            except (RuntimeError, ReferenceError) as error:
                print(f'Material Browser: graph framing unavailable: {error}; press Home to retry')
                _fit_jobs.pop(key, None)
                continue
        if job['attempts'] >= 8:
            print('Material Browser: graph opened; press Home in the Shader Editor to frame it')
            _fit_jobs.pop(key, None)
    return 0.2 if _fit_jobs else None


@persistent
def cancel_framing(*_args):
    """Remove bounded graph-framing callbacks on load and unregister."""
    if bpy.app.timers.is_registered(_frame_graphs):
        bpy.app.timers.unregister(_frame_graphs)
    _fit_jobs.clear()
    _graph_labels.clear()


def scene_materials(scene, include_unused=False):
    """Return unique material IDs with the number of scene objects using each."""
    uses = {}
    for obj in scene.objects:
        for material in {slot.material for slot in obj.material_slots if slot.material is not None}:
            uses[material] = uses.get(material, 0) + 1
    if include_unused:
        for material in bpy.data.materials:
            uses.setdefault(material, 0)
    return sorted(uses.items(), key=lambda pair: (pair[0].name.casefold(), pair[0].as_pointer()))


def open_material_graph(context, material_id, viewport_id):
    """Open the exact material tree pinned in a new Shader Editor window."""
    try:
        with floating.invocation_context(context, viewport_id) as source:
            return _open_material_graph(source, material_id, viewport_id)
    except ValueError as error:
        return str(error)


def _open_material_graph(context, material_id, viewport_id):
    material = next((mat for mat in bpy.data.materials if str(mat.as_pointer()) == material_id), None)
    if material is None or material.node_tree is None:
        return 'The material is unavailable or does not have a node graph'
    viewport = next((a for a in context.screen.areas
                     if str(a.as_pointer()) == viewport_id), None)
    if viewport is None or bpy.app.background:
        return 'The original viewport is unavailable; open this browser again from a viewport'
    region = next(r for r in viewport.regions if r.type == 'WINDOW')
    previous = {w.as_pointer() for w in context.window_manager.windows}
    for key in set(_graph_labels) - previous:
        _graph_labels.pop(key, None)
    with context.temp_override(area=viewport, region=region):
        result = bpy.ops.screen.area_dupli('INVOKE_DEFAULT')
    if 'FINISHED' not in result:
        return 'Blender could not open a Shader Editor window'
    window = next((w for w in context.window_manager.windows if w.as_pointer() not in previous), None)
    if window is None:
        return 'Blender did not expose the new Shader Editor window'
    area = window.screen.areas[0]
    with context.temp_override(window=window, area=area):
        area.ui_type = 'ShaderNodeTree'
        space = area.spaces.active
        space.tree_type = 'ShaderNodeTree'
        space.shader_type = 'OBJECT'
        space.pin = True
        space.node_tree = material.node_tree
        space.show_region_ui = False
        space.show_region_toolbar = False
    _fit_jobs[window.as_pointer()] = {'area': area.as_pointer(), 'tree': material.node_tree.as_pointer(), 'attempts': 0}
    _graph_labels[window.as_pointer()] = {'area': area.as_pointer(), 'tree': material.node_tree.as_pointer(),
                                         'name': material.name}
    if not bpy.app.timers.is_registered(_frame_graphs):
        bpy.app.timers.register(_frame_graphs, first_interval=0.25)
    area.tag_redraw()
    return None
