# BlenderMaterialBrowser

Independent Blender add-on, development version 0.1.0. No BlenderToolbar or
separate library installation is required. Shared window support is vendored
inside `blender_material_browser/_shared/` and can be maintained within this project.

## Build and install

```powershell
python scripts/build_addon.py
```

Install `dist/blender_material_browser-0.1.0.zip` through Blender Preferences > Add-ons >
Install from Disk, then enable the add-on. Press F3 and search for **Material Browser**.
Save your work and restart Blender after replacing an installed version.

## Use and development


F3 command: **Material Browser**. Operator: `blender_material_browser.open`.

The browser lists distinct materials used by scene objects, including hidden
objects. Include Materials Unused in This Scene expands the list to file materials.
Choose a material and open its full pinned Shader Editor graph. Browsing preserves
object selection and assignments; the graph stays open as a normal editor when
this add-on is disabled. Materials with no node graph show a status. Linked
materials may be read-only. Active Object Material Properties remains available.

Develop browsing/graph policy in `actions.py`, UI fields and commands in `ui.py`,
and resource lifecycle in `registration.py`.

`config.py` owns stable identifiers and initial window size. `_shared/` owns native
window lifecycle, source context checks, and compact Windows frame sizing. Keep
the operator namespace stable so toolbar launchers and other integrations work.
Window positions are session-only. Native titles remain Text Editor. X or Escape
closes the panel; live scene settings are not reverted. Other platforms keep the
source editor's initial frame size, and manual resizing does not reflow the UI.

## Verification

```powershell
blender --background --factory-startup --python-exit-code 1 --python tests/blender_runtime.py
blender --factory-startup --python-exit-code 1 --python tests/blender_gui.py
```

Initial extraction passed integration and GUI checks on Blender 5.2.5 LTS
(5f2fd03c4701). Target Blender 5.2.4 LTS remains unverified. See VALIDATION.md.
These are development packages; public licensing/distribution and stable release
acceptance remain separate decisions. No license grant is invented by this export.
