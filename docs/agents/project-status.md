# Project status

## Development branch: Material Browser conflict resolution

- Branch: `dev/material-browser-conflict-resolution`, based on `main` at `e7aad11`.
- Scope: remove committed merge-conflict markers from `blender_material_browser/actions.py` and `blender_material_browser/window_size.py`; retain 0.1.8 window creation and initial sizing behavior.
- Validation passed: Python syntax compilation and `tests/blender_runtime.py` on Blender 5.2.5 LTS (`5f2fd03c4701`).
- Validation remaining: `tests/blender_window_size_gui.py` failed on Blender 5.2.5 LTS. With factory startup, window creation reached `refresh_live_browser`, where `context.screen` was `None`. Without factory startup, the test stopped earlier because no active object was available. Resolve the test/runtime context failure and rerun the targeted GUI check before stable promotion.
- No release package was built. This development work is not stable.
