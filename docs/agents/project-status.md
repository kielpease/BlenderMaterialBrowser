# Project status

## Material Browser conflict resolution

- Development branch: `dev/material-browser-conflict-resolution`, based on `main` at `e7aad11`.
- Scope: remove committed merge-conflict markers from `blender_material_browser/actions.py` and `blender_material_browser/window_size.py`; retain 0.1.8 window creation and initial sizing behavior.
- Validation passed on Blender 5.2.5 LTS (`5f2fd03c4701`): Python syntax compilation, `tests/blender_runtime.py`, and the targeted `tests/blender_window_size_gui.py` check for first-open dimensions, resize persistence, source-context preservation, and timer cleanup.
- The original `context.screen is None` failure was a production defect: a second `screen_full_area` call was followed by an area-only context override. The approved 0.1.8 source performs one fullscreen operation and keeps the target window in the override; the implementation now follows that sequence.
- The GUI harness now creates a fixture object when the startup scene has none, isolates its saved-size config under ignored `dist/`, and writes a JSON result and exits nonzero on failure. This prevents user preferences from invalidating its first-open sizing assertion.
- The corrected add-on package source matches the approved 0.1.8 source. Exact Blender 5.2.4 and wider platform/DPI coverage remain unverified. No version was incremented and no release package was built.
