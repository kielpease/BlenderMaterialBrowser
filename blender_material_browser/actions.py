"""Scene material discovery and selected-graph opening without object selection changes."""

import bpy
from bpy.app.handlers import persistent
from . import window_size
from ._shared import floating, native_windows

_fit_jobs = {}
_graph_labels = {}
LIVE_SETTINGS = 'blender_material_browser'


def is_graph_browser(context):
    """Identify the owned editor even when its pinned material was removed."""
    if context.window is None or context.area is None:
        return False
    entry = _graph_labels.get(context.window.as_pointer())
    return bool(entry and entry['area'] == context.area.as_pointer()
                and context.area.type == 'NODE_EDITOR'
                and context.space_data.tree_type == 'ShaderNodeTree')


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


def preview_material(context, settings):
    """Return the selected material when its original graph is open in the browser."""
    if settings.scene_id != str(context.scene.as_pointer()):
        return None
    if not 0 <= settings.selected < len(settings.entries):
        return None
    item = settings.entries[settings.selected]
    if item.is_world:
        return None
    tree = context.space_data.node_tree
    return next((material for material in bpy.data.materials
                 if str(material.as_pointer()) == item.material_id and material.node_tree == tree), None)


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
        if (space.node_tree.as_pointer() if space.node_tree else 0) != job['tree']:
            _fit_jobs.pop(key, None)
            continue
        job['attempts'] += 1
        region = next((r for r in area.regions if r.type == 'WINDOW'), None)
        if job.get('show_browser'):
            sidebar = next((r for r in area.regions if r.type == 'UI'), None)
            if sidebar is not None and sidebar.width > 1:
                sidebar.active_panel_category = 'Scene Materials'
                job['show_browser'] = False
        if space.node_tree is None:
            if not job.get('show_browser'):
                _fit_jobs.pop(key, None)
            continue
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
    for callback in (_frame_graphs, _recover_history):
        if bpy.app.timers.is_registered(callback):
            bpy.app.timers.unregister(callback)
    _fit_jobs.clear()
    _graph_labels.clear()


@persistent
def refresh_after_history(*_args):
    """Repair session tree identities after Undo/Redo remaps Blender datablocks."""
    if _graph_labels and not bpy.app.timers.is_registered(_recover_history):
        bpy.app.timers.register(_recover_history, first_interval=0.2)


def _recover_history():
    """Wait for native editor remapping before restoring the owned browser state."""
    for window in bpy.context.window_manager.windows:
        previous = _graph_labels.get(window.as_pointer())
        if previous is None:
            continue
        area = next((a for a in window.screen.areas if a.as_pointer() == previous['area']), None)
        if area is None and len(window.screen.areas) == 1:
            area = window.screen.areas[0]
        if area is None or area.type != 'NODE_EDITOR':
            continue
        space = area.spaces.active
        if space.type != 'NODE_EDITOR' or not space.pin:
            continue
        if space.shader_type == 'WORLD':
            shader = window.scene.world
        else:
            shader = next((m for m in bpy.data.materials if m.node_tree == space.node_tree), None)
            if shader is None:
                shader = bpy.data.materials.get(previous['name'])
        if shader is not None and shader.node_tree is not None:
            space.node_tree = shader.node_tree
            previous.update(area=area.as_pointer(), tree=shader.node_tree.as_pointer(),
                            name=f'World: {shader.name}' if space.shader_type == 'WORLD' else shader.name)
        with bpy.context.temp_override(window=window, area=area):
            refresh_live_browser(bpy.context)
        area.tag_redraw()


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


def refresh_live_browser(context):
    """Snapshot scene materials for this graph screen, without changing selection."""
    settings = getattr(context.screen, LIVE_SETTINGS)
    tree = context.space_data.node_tree
    settings.refreshing = True
    try:
        settings.entries.clear()
        selected = -1
        world = context.scene.world
        if world is not None:
            item = settings.entries.add()
            item.name, item.material_id = f'World: {world.name}', str(world.as_pointer())
            item.is_world, item.has_nodes = True, world.node_tree is not None
            item.linked = world.library is not None
            if tree is not None and world.node_tree == tree:
                selected = 0
        for material, count in scene_materials(context.scene, settings.include_unused):
            item = settings.entries.add()
            item.name, item.material_id = material.name, str(material.as_pointer())
            item.object_count, item.has_nodes = count, material.node_tree is not None
            item.linked = material.library is not None
            if tree is not None and material.node_tree == tree:
                selected = len(settings.entries) - 1
                entry = _graph_labels.get(context.window.as_pointer())
                if entry and entry['area'] == context.area.as_pointer():
                    entry['name'] = material.name
        settings.selected = selected
        settings.scene_id = str(context.scene.as_pointer())
        settings.message = ''
    finally:
        settings.refreshing = False


def choose_live_material(context, settings):
    """Pin the chosen original tree in the current owned graph editor."""
    if settings.refreshing:
        return
    if (context.area is None or context.area.type != 'NODE_EDITOR'
            or not is_graph_browser(context)):
        return
    if settings.scene_id != str(context.scene.as_pointer()):
        settings.message = 'Scene changed; refresh the material list'
        return
    if not 0 <= settings.selected < len(settings.entries):
        return
    item = settings.entries[settings.selected]
    if item.is_world:
        shader = context.scene.world
        if shader is not None and str(shader.as_pointer()) != item.material_id:
            shader = None
    else:
        shader = next((m for m in bpy.data.materials if str(m.as_pointer()) == item.material_id), None)
    if shader is None:
        settings.message = 'Shader changed or was removed; refresh the list'
        return
    if shader.node_tree is None:
        settings.message = 'No node graph; previous graph remains visible'
        return
    space = context.space_data
    space.shader_type = 'WORLD' if item.is_world else 'OBJECT'
    space.pin = True
    space.node_tree = shader.node_tree
    settings.message = 'Linked shader: editing may be restricted' if shader.library else ''
    _track_graph(context.window, context.area, shader)
    context.area.tag_redraw()


def _track_graph(window, area, material):
    """Label and schedule framing of a graph after creation or material switching."""
    tree = material.node_tree if material else None
    _fit_jobs[window.as_pointer()] = {'area': area.as_pointer(), 'tree': tree.as_pointer() if tree else 0, 'attempts': 0}
    _graph_labels.setdefault(window.as_pointer(), {}).update(
        area=area.as_pointer(), tree=tree.as_pointer() if tree else 0,
        name=(f'World: {material.name}' if isinstance(material, bpy.types.World)
              else material.name if material else 'Scene Materials'))
    if not bpy.app.timers.is_registered(_frame_graphs):
        bpy.app.timers.register(_frame_graphs, first_interval=0.25)


def new_material(context, name):
    """Create a persistent unassigned material and open it for editing."""
    material = bpy.data.materials.new(name.strip() or 'Material')
    material.use_fake_user = True
    material.use_nodes = True
    settings = getattr(context.screen, LIVE_SETTINGS)
    settings.refreshing = True
    try:
        settings.include_unused = True
    finally:
        settings.refreshing = False
    context.space_data.shader_type = 'OBJECT'
    context.space_data.pin = True
    context.space_data.node_tree = material.node_tree
    _track_graph(context.window, context.area, material)
    refresh_live_browser(context)


def required_uv_maps(tree):
    """Collect explicit UV Map node names, visiting each shared group once."""
    required = set()
    visited = set()
    pending = [tree] if tree is not None else []
    while pending:
        tree = pending.pop()
        if tree.as_pointer() in visited:
            continue
        visited.add(tree.as_pointer())
        for node in tree.nodes:
            if node.bl_idname == 'ShaderNodeUVMap' and node.uv_map:
                required.add(node.uv_map)
            elif node.type == 'GROUP' and node.node_tree is not None:
                pending.append(node.node_tree)
    return required


def prepare_material_assignment(context, *, entire_object=False):
    """Resolve the source selection, slot changes and warnings before editing."""
    settings = getattr(context.screen, LIVE_SETTINGS)
    if settings.scene_id != str(context.scene.as_pointer()) or not 0 <= settings.selected < len(settings.entries):
        raise ValueError('Choose a material in the browser first')
    item = settings.entries[settings.selected]
    if item.is_world:
        raise ValueError('Choose an object material to apply; the World shader belongs to the scene')
    identifier = item.material_id
    material = next((m for m in bpy.data.materials if str(m.as_pointer()) == identifier), None)
    if material is None:
        raise ValueError('Material removed; refresh the list')
    source_id = _graph_labels[context.window.as_pointer()].get('source_window')
    source = next((w for w in context.window_manager.windows if w.as_pointer() == source_id), None)
    if source is None or source.scene != context.scene:
        raise ValueError('The source window or scene changed; reopen Scene Materials')
    with context.temp_override(window=source):
        if context.mode != 'OBJECT':
            raise ValueError('Switch the source viewport to Object Mode first')
        objects = [obj for obj in source.view_layer.objects
                   if obj.is_editable and obj.select_get(view_layer=source.view_layer)
                   and hasattr(obj.data, 'materials')
                   and (not entire_object or obj.type == 'MESH')]
        if not objects:
            if entire_object:
                raise ValueError('Select an editable mesh in the source viewport')
            raise ValueError('Select an editable object that supports materials in the source viewport')
        if any(not obj.material_slots and (not obj.data.is_editable or obj.data.users > 1)
               for obj in objects):
            raise ValueError('A selected object needs a material slot on editable, single-user data first')
    required = required_uv_maps(material.node_tree)
    compatibility_warnings = []
    slot_warnings = []
    targets = []
    for obj in objects:
        slot_count = len(obj.material_slots)
        active = obj.active_material_index
        indices = (active,) if slot_count else ()
        if obj.type == 'MESH':
            available = set(obj.data.uv_layers.keys())
            uv_list = ', '.join(repr(name) for name in sorted(available))
            uv_details = f'only contains {uv_list}' if available else 'has no UV maps'
            for name in sorted(required - available):
                compatibility_warnings.append(
                    f"Material {material.name!r} requires UV map {name!r}, but object "
                    f"{obj.name!r} {uv_details}. The material may render incorrectly.")

            used = {face.material_index for face in obj.data.polygons}
            if slot_count and entire_object and used:
                # Replace the slots referenced by faces. Preserve polygon indices and
                # unused slots, including on meshes shared with unselected objects.
                indices = sorted(used) if max(used) < slot_count else range(slot_count)
            elif not entire_object and (active if slot_count else 0) not in used:
                slot_warnings.append(
                    f"Material slot {active + 1 if slot_count else 1} on {obj.name!r} "
                    "has no mesh faces assigned to it.")
        targets.append((obj, indices))
    return material, targets, compatibility_warnings, slot_warnings


def apply_selected_material(context, *, entire_object=False, warn=None):
    """Assign the original datablock without changing polygon indices."""
    material, targets, compatibility_warnings, slot_warnings = prepare_material_assignment(
        context, entire_object=entire_object)
    if warn is not None:
        for warning in compatibility_warnings + slot_warnings:
            warn(warning)
    for obj, indices in targets:
        if not obj.material_slots:
            obj.data.materials.append(None)
            indices = (0,)
        for index in indices:
            slot = obj.material_slots[index]
            slot.link = 'OBJECT'
            slot.material = material
    refresh_live_browser(context)
    return len(targets)


def open_material_graph(context, material_id, viewport_id):
    """Open the exact material tree pinned in a new Shader Editor window."""
    try:
        with floating.invocation_context(context, viewport_id) as source:
            return _open_material_graph(source, material_id, viewport_id)
    except ValueError as error:
        return str(error)


def open_scene_materials(context):
    """Open the live scene editor directly, including scenes without materials."""
    try:
        live = {window.as_pointer(): window for window in context.window_manager.windows}
        for key, entry in tuple(_graph_labels.items()):
            if not entry.get('scene_browser') or key not in live:
                continue
            handle = entry.get('native_handle', 0)
            if handle:
                try:
                    native_windows.focus(handle)
                except (OSError, ValueError) as error:
                    print(f'Material Browser: existing window could not be focused: {error}')
            return None
        with floating.invocation_context(context) as source:
            if bpy.app.background or source.window is None:
                return 'Scene Materials requires an interactive Blender window'
            available = [m for m, _count in scene_materials(source.scene) if m.node_tree]
            active = source.active_object.active_material if source.active_object else None
            material = active if active in available else next(iter(available), None)
            area = max(source.screen.areas, key=lambda item: item.width * item.height)
            return _open_material_graph(source, str(material.as_pointer()) if material else '',
                                        str(area.as_pointer()), scene_browser=True)
    except (ValueError, RuntimeError) as error:
        return str(error)


def _open_material_graph(context, material_id, viewport_id, scene_browser=False):
    source_window = context.window.as_pointer() if context.window else None
    source_native_handle = native_windows.foreground_window()
    material = next((mat for mat in bpy.data.materials if str(mat.as_pointer()) == material_id), None)
    if material_id and (material is None or material.node_tree is None):
        return 'The material is unavailable or does not have a node graph'
    viewport = next((a for a in context.screen.areas
                     if str(a.as_pointer()) == viewport_id), None)
    if viewport is None or bpy.app.background:
        return 'The original viewport is unavailable; open this browser again from a viewport'
    region = next(r for r in viewport.regions if r.type == 'WINDOW')
    previous = {w.as_pointer() for w in context.window_manager.windows}
    for key in set(_graph_labels) - previous:
        _graph_labels.pop(key, None)
    try:
        native_before = native_windows.process_windows()
    except OSError:
        native_before = set()
    source_scene, source_layer = context.scene, context.view_layer
    initial_size = (viewport.width, viewport.height)
    with context.temp_override(area=viewport, region=region):
        result = bpy.ops.wm.window_new_main('EXEC_DEFAULT')
    if 'FINISHED' not in result:
        return 'Blender could not open a Shader Editor window'
    window = next((w for w in context.window_manager.windows if w.as_pointer() not in previous), None)
    if window is None:
        return 'Blender did not expose the new Shader Editor window'
    if window.parent is not None:
        return 'Blender did not open an independent Shader Editor window'
    window.scene, window.view_layer = source_scene, source_layer
    native_handle = 0
    if native_before:
        try:
            handles = native_windows.process_windows() - native_before
            if len(handles) == 1:
                native_handle = handles.pop()
                window_size.track(window, native_handle, initial_size=initial_size,
                                  center_on=source_native_handle)
        except (OSError, ValueError) as error:
            print(f'Material Browser: could not size the window: {error}')
    area = max(window.screen.areas, key=lambda item: item.width * item.height)
    with context.temp_override(window=window, area=area):
        area.ui_type = 'ShaderNodeTree'
        with context.temp_override(region=next(r for r in area.regions if r.type == 'WINDOW')):
            if bpy.ops.screen.screen_full_area() != {'FINISHED'}:
                return 'Blender could not maximize the Shader Editor'
        area = window.screen.areas[0]
    with context.temp_override(window=window, area=area):
        space = area.spaces.active
        space.tree_type = 'ShaderNodeTree'
        space.shader_type = 'OBJECT'
        space.pin = True
        space.node_tree = material.node_tree if material else None
        space.show_region_ui = True
        space.show_region_toolbar = False
        _track_graph(window, area, material)
        _graph_labels[window.as_pointer()]['source_window'] = source_window
        _graph_labels[window.as_pointer()]['native_handle'] = native_handle
        _graph_labels[window.as_pointer()]['scene_browser'] = scene_browser
        _fit_jobs[window.as_pointer()]['show_browser'] = True
        refresh_live_browser(context)
    area.tag_redraw()
    return None
