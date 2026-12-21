# BlenderMaterialBrowser development

This is an independent Blender add-on. Work in `blender_material_browser/`; do not add runtime
dependencies on BlenderToolbar or automatically enable other add-ons. Keep core
action policy out of UI drawing. Preserve stable operator/class identifiers.
Use explicit ordered registration and reverse cleanup. Importing modules must
not register, write files or mutate Blender state. Use supported APIs; no Blender
memory patching or evaluated imported scripts. Keep per-tool window/canvas and
handler ownership isolated, including load and Undo/Redo cleanup.

Build with `python scripts/build_addon.py`. Test relevant changes in disposable
Blender instances using tests/blender_runtime.py and tests/blender_gui.py. Window
host changes need lifecycle and source-context checks; rename/history changes
need the Undo GUI check. Report the actual Blender build used; 5.2.5 was tested,
exact 5.2.4 is unverified. Do not commit personal preferences/layouts, startup
workspaces, generated previews, caches or build ZIPs. License/public release and
new distribution decisions remain separate from normal development.

The user approved the 0.1.3 stable archive under stable/ on 2026-11-30.
Keep generated iteration ZIPs in ignored dist/; only approved stable snapshots belong in Git.

The user approved 0.1.8 stable promotion and repository publication on 2026-12-17.
