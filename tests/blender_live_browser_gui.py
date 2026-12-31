"""Verify live original-tree switching and independent browser windows."""
from pathlib import Path
import importlib
import json
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
module = importlib.import_module('blender_material_browser')
module.register()
actions = importlib.import_module('blender_material_browser.actions')
source = bpy.context.window
area = next(a for a in source.screen.areas if a.type == 'VIEW_3D')
obj = source.view_layer.objects.active
bpy.context.preferences.view.show_splash = False
materials = [bpy.data.materials.new(f'Live material {i}') for i in range(3)]
for mat in materials:
    mat.use_nodes = True
    obj.data.materials.append(mat)
unused = bpy.data.materials.new('Unused live material')
unused.use_nodes = True
selection = [(o.as_pointer(), o.select_get()) for o in source.view_layer.objects]
active = source.view_layer.objects.active
slot = obj.active_material_index
phase = 0
first = second = None


def graph_context(window):
    area = window.screen.areas[0]
    return bpy.context.temp_override(window=window, area=area,
                                    region=next(r for r in area.regions if r.type == 'WINDOW'))


def tick():
    global phase, first, second
    try:
        with bpy.context.temp_override(window=source, area=area):
            if phase == 0:
                bpy.ops.ed.undo_push(message='Before live material edits')
                assert bpy.ops.blender_material_browser.open('INVOKE_DEFAULT') == {'FINISHED'}
                first = next(w for w in bpy.context.window_manager.windows if w != source)
            elif phase == 1:
                with graph_context(first):
                    settings = first.screen.blender_material_browser
                    assert {m.name for m in materials} <= {i.name for i in settings.entries}
                    assert unused.name in {i.name for i in settings.entries}
                    settings.include_unused = False
                    assert unused.name not in {i.name for i in settings.entries}
                    sidebar = next(r for r in first.screen.areas[0].regions if r.type == 'UI')
                    assert sidebar.width > 1 and sidebar.active_panel_category == 'Scene Materials' and sidebar.alignment == 'RIGHT'
                    region = bpy.context.region
                    def span():
                        return region.view2d.region_to_view(100, 0)[0] - region.view2d.region_to_view(0, 0)[0]
                    zoomed_span = span()
                    prior_smooth = bpy.context.preferences.view.smooth_view
                    bpy.context.preferences.view.smooth_view = 0
                    bpy.ops.node.view_all('EXEC_DEFAULT')
                    fitted_span = span()
                    bpy.context.preferences.view.smooth_view = prior_smooth
                    ratio = fitted_span / zoomed_span
                    assert 0.95 < ratio < 1.05, ratio
                    settings.selected = next(i for i, item in enumerate(settings.entries) if item.name == materials[1].name)
                    assert bpy.context.space_data.node_tree == materials[1].node_tree
                    assert actions.preview_material(bpy.context, settings) == materials[1]
                    assert bpy.context.space_data.pin
                    node = next(n for n in bpy.context.space_data.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
                    node.inputs['Roughness'].default_value = 0.173
                    assert abs(materials[1].node_tree.nodes[node.name].inputs['Roughness'].default_value - 0.173) < 1e-5
                    bpy.ops.ed.undo_push(message='Edited original material graph')
                assert actions.open_material_graph(bpy.context, str(materials[2].as_pointer()), str(area.as_pointer())) is None
                second = next(w for w in bpy.context.window_manager.windows if w not in (source, first))
            elif phase == 2:
                with graph_context(first):
                    settings = first.screen.blender_material_browser
                    settings.include_unused = True
                    assert unused.name in {i.name for i in settings.entries}
                    settings.selected = next(i for i, item in enumerate(settings.entries) if item.name == unused.name)
                    assert bpy.context.space_data.node_tree == unused.node_tree
                    assert second.screen.areas[0].spaces.active.node_tree == materials[2].node_tree
                    assert settings.as_pointer() != second.screen.blender_material_browser.as_pointer()
                    new_material = bpy.data.materials.new('Added after opening')
                    obj.data.materials.append(new_material)
                    assert bpy.ops.blender_material_browser.refresh_live() == {'FINISHED'}
                    assert new_material.name in {i.name for i in settings.entries}
                assert selection == [(o.as_pointer(), o.select_get()) for o in source.view_layer.objects]
                assert source.view_layer.objects.active == active and obj.active_material_index == slot
                phase = 3
                return 2
            elif phase == 3:
                assert not actions._fit_jobs
                with graph_context(first):
                    assert bpy.ops.ed.undo() == {'FINISHED'}
                phase = 4
                return 2
            elif phase == 4:
                with graph_context(first):
                    assert actions.graph_label(bpy.context)
                    assert first.screen.blender_material_browser.entries
                    assert bpy.ops.ed.redo() == {'FINISHED'}
                phase = 5
                return 2
            elif phase == 5:
                with graph_context(first):
                    assert actions.graph_label(bpy.context)
                    settings = first.screen.blender_material_browser
                    settings.selected = next(i for i, item in enumerate(settings.entries) if item.name == 'Live material 0')
                    assert bpy.context.space_data.node_tree == bpy.data.materials['Live material 0'].node_tree
                    assert abs(bpy.data.materials['Live material 1'].node_tree.nodes.get('Principled BSDF').inputs['Roughness'].default_value - 0.173) < 1e-5
                module.unregister()
                assert not hasattr(bpy.types.Screen, actions.LIVE_SETTINGS)
                assert first.screen.areas[0].spaces.active.node_tree == bpy.data.materials['Live material 0'].node_tree
                report = {'passed': True, 'blender': bpy.app.version_string,
                    'checks': ['direct launch without intermediate popup', 'right scene list', 'native graph framing', 'live original tree edits', 'switch without selection changes',
                               'unused toggle', 'refresh', 'independent windows', 'Undo/Redo browser recovery', 'disable preserves native graph']}
                (ROOT/'dist/live-browser-report.json').write_text(json.dumps(report, indent=2))
                print('LIVE_BROWSER_GUI_PASSED', report, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2
    except Exception:
        traceback.print_exc()
        bpy.ops.wm.quit_blender()
        return None


(ROOT/'dist').mkdir(exist_ok=True)
bpy.app.timers.register(tick, first_interval=3)
