"""Run with Blender --background --factory-startup --python-exit-code 1."""
from pathlib import Path
import importlib
import sys
import bpy

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'blender_material_browser'
sys.path.insert(0, str(ROOT))
module = importlib.import_module(PACKAGE)
assert Path(module.__file__).resolve().parent == ROOT / PACKAGE
for _ in range(3):
    module.register()
    assert getattr(getattr(bpy.ops, PACKAGE), 'open').get_rna_type()
    module.unregister()
    host = importlib.import_module(PACKAGE + '._shared.floating')
    assert not host._windows and not host._canvases
    assert not bpy.app.timers.is_registered(host._maintain)
    assert host.on_load not in bpy.app.handlers.load_pre
    assert host.after_history not in bpy.app.handlers.undo_post
assert 'blender_toolbar' not in sys.modules
module.register()
actions = importlib.import_module(PACKAGE + '.actions')
material = bpy.data.materials.new('Independent unused')
assert material in dict(actions.scene_materials(bpy.context.scene, True))
module.unregister()
print('INDEPENDENT_RUNTIME_PASSED', PACKAGE, bpy.app.version_string)
