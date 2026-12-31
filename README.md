# Scene Materials

Independent add-on, stable beta version **0.1.13**. The package/operator namespace
remains `blender_material_browser`; BlenderToolbar is optional.

## Build and install

Run `python scripts/build_addon.py` in the independent project, or
`python scripts/build_tools.py --tool material_browser` in the toolbar repository.
Install [blender_material_browser-0.1.13.zip](stable/blender_material_browser-0.1.13.zip) through Blender Preferences > Add-ons >
Install from Disk. Save your work and restart Blender after replacing the add-on.

## Use

Press F3 and search **Scene Materials**, or use the toolbar's Materials button.
It opens the live Shader Editor directly, with the Scene Materials list on the
right. On Windows, the first launch centers it over the Blender window; launching
it again requests focus without changing its position. Other platforms reuse it
without creating a duplicate. The active object's material is preferred, then an
available scene material.
The list includes the current scene World. Select its row to edit the World shader.
A scene without a World or material graphs opens an empty editor.

Click a list row to edit the original material graph. Object selection, active
object and active material slot are preserved. Each material is framed with nodes
about **35% smaller** than the previous fit-to-view default; manual navigation
remains available. Separate windows have independent list selections.

On Windows, the browser opens about half as tall on first use. It remembers
the window width and height after resizing and restores them on reopen.

**Refresh Scene Materials** updates the list after adding, deleting or reassigning
materials. **Include Unused Materials** also lists material datablocks not assigned
to scene object slots. The list has native search/filter and scrolling controls.
Linked data may be read-only; materials without nodes report that no graph is
available. Graph edits use native Blender Undo/Redo.

These are normal native editor windows with OS close controls. Disabling the
add-on removes its sidebar and callbacks while leaving the native graphs open.
The add-on does not change your startup file or the source workspace. The toolbar
retains its earlier compatibility popup when this independent add-on is disabled.

Tested on Windows in Blender **5.2.5 LTS**. Exact 5.2.4 and wider DPI/platform
coverage remain unverified. See VALIDATION.md in the independent project or
DEVELOPMENT_SETUP.md in the toolbar repository for checks.

## Approved stable snapshot

Download the 0.1.13 ZIP and checksum in [stable/](stable/README.md).
Runtime verification used Blender 5.2.5 LTS. Exact 5.2.4 remains unverified.

## Material assignment and preview

Expand **Preview** under the Scene Materials list to see Blender's rendered
preview of the selected material and choose a preview shape.

**Apply to Active Material Slot** replaces the active slot on each selected
object and reports mesh slots with no assigned faces. **Apply to Entire Object**
replaces the material in every slot used by a selected mesh's faces. It keeps
polygon indices, existing slots, and unused slot materials on meshes with faces.
Existing assignments use object-linked slots so unselected objects sharing the
mesh keep their materials. A slotless object needs editable, single-user data.

Both actions check named UV Map nodes, including those inside nested shader
groups, against each selected mesh. A UV compatibility dialog offers **Apply
Anyway** or **Cancel**. Applying reports the material, object and every missing
map. An unnamed UV Map node or the Texture Coordinate node's **UV** output
follows the mesh's render UV layer without a named-layer warning. The actions
leave UV layers and shader graphs intact.
