"""Open and close this independent tool in a disposable factory GUI."""
from pathlib import Path
import importlib
import sys
import traceback
import bpy

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = 'blender_material_browser'
sys.path.insert(0, str(ROOT))
bpy.context.preferences.use_preferences_save = False
module = importlib.import_module(PACKAGE)
module.register()
host = importlib.import_module(PACKAGE + '._shared.floating')
source = bpy.context.window
area = next(a for a in source.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
phase = 0


def tick():
    global phase
    try:
        with bpy.context.temp_override(window=source, area=area, region=region):
            if phase == 0:
                assert getattr(getattr(bpy.ops, PACKAGE), 'open')('INVOKE_DEFAULT') == {'FINISHED'}
            elif phase == 1:
                assert len(host._windows) == 1
                entry = next(iter(host._windows.values()))
                assert 'owner' in entry
                panel = next(w for w in bpy.context.window_manager.windows if w.as_pointer() in host._windows)
                with bpy.context.temp_override(window=panel, area=panel.screen.areas[0]):
                    bpy.ops.wm.window_close()
            elif phase == 2:
                assert not host._windows and not host._canvases
                assert len(bpy.context.window_manager.windows) == 1
                module.unregister()
                assert 'blender_toolbar' not in sys.modules
                print('INDEPENDENT_GUI_PASSED', PACKAGE, bpy.app.version_string, flush=True)
                bpy.ops.wm.quit_blender()
                return None
        phase += 1
        return 2
    except Exception:
        traceback.print_exc()
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=3)
