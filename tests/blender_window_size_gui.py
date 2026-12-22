"""Check independent graph hosting, half-height sizing, and remembered dimensions."""

import json
import os
from pathlib import Path
import sys
from time import monotonic
import traceback

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import blender_material_browser as package
package.register()
from blender_material_browser import actions, window_size
from blender_material_browser._shared import native_windows

bpy.context.preferences.use_preferences_save = False
test_config = ROOT / 'dist/window-size-test-config.json'
test_config.parent.mkdir(exist_ok=True)
test_config.unlink(missing_ok=True)
window_size._path = lambda: test_config
source = bpy.context.window
source.view_layer = source.scene.view_layers.new('Browser Source Layer')
area = max(source.screen.areas, key=lambda a: a.width * a.height)
source_state = (source.screen.as_pointer(), tuple((a.as_pointer(), a.type) for a in source.screen.areas))
material = bpy.data.materials.new('Browser sizing fixture')
material.use_nodes = True
source.view_layer.objects.active = source.scene.objects.get('Cube')
obj = source.view_layer.objects.active
if obj is None:
    mesh = bpy.data.meshes.new('Browser sizing fixture mesh')
    obj = bpy.data.objects.new('Browser sizing fixture object', mesh)
    source.scene.collection.objects.link(obj)
    source.view_layer.objects.active = obj
obj.data.materials.clear()
obj.data.materials.append(material)
report = {'passed': False, 'blender': bpy.app.version_string, 'checks': []}


def wait(predicate):
    deadline = monotonic() + 10
    while not predicate():
        assert monotonic() < deadline, report
        yield


def open_browser():
    with bpy.context.temp_override(window=source, area=area,
            region=next(r for r in area.regions if r.type == 'WINDOW')):
        assert actions.open_scene_materials(bpy.context) is None


def scenario():
    initial = (area.width, max(220, round(area.height / 2)))
    open_browser()
    yield from wait(lambda: bool(window_size._windows))
    for _ in range(5):
        yield
    panel = next(w for w in bpy.context.window_manager.windows if w != source)
    entry = window_size._windows[panel.as_pointer()]
    assert panel.parent is None and len(panel.screen.areas) == 1
    assert panel.scene == source.scene and panel.view_layer == source.view_layer
    space = panel.screen.areas[0].spaces.active
    assert space.type == 'NODE_EDITOR' and space.pin and space.node_tree == material.node_tree
    actual = native_windows.client_size(entry.handle)
    assert all(abs(a - b) <= 5 for a, b in zip(initial, actual)), (initial, actual)
    report['checks'].append('Parentless single pinned graph; first-open dimensions use source-area width and half-height')
    desired = (800, 500)
    native_windows.fit_client(entry.handle, *desired)
    yield from wait(lambda: window_size._read_size() == desired)
    with bpy.context.temp_override(window=panel, area=panel.screen.areas[0]):
        bpy.ops.wm.window_close()
    yield from wait(lambda: not window_size._windows)
    open_browser()
    yield from wait(lambda: bool(window_size._windows))
    for _ in range(5):
        yield
    panel = next(w for w in bpy.context.window_manager.windows if w != source)
    entry = window_size._windows[panel.as_pointer()]
    assert native_windows.client_size(entry.handle) == desired, (desired,
        native_windows.client_size(entry.handle), window_size._read_size(), entry.size)
    assert (source.screen.as_pointer(), tuple((a.as_pointer(), a.type) for a in source.screen.areas)) == source_state
    with bpy.context.temp_override(window=panel, area=panel.screen.areas[0]):
        bpy.ops.wm.window_close()
    yield from wait(lambda: not window_size._windows)
    package.unregister()
    assert not actions._fit_jobs and not bpy.app.timers.is_registered(window_size._poll)
    test_config.unlink(missing_ok=True)
    report['checks'].append('Resize persisted across close/reopen; source editor untouched; timers released')
    report['passed'] = True


steps = scenario()


def tick():
    try:
        next(steps)
        return .2
    except StopIteration:
        pass
    except Exception:
        report['error'] = traceback.format_exc()
        print(report['error'], flush=True)
    (ROOT / 'dist').mkdir(exist_ok=True)
    (ROOT / 'dist/window-size-verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('WINDOW_SIZE_RESULT', json.dumps(report), flush=True)
    if not report['passed']:
        os._exit(1)
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(tick, first_interval=2)
