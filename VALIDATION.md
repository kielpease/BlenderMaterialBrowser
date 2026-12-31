# Initial validation

## Scene Materials 0.1.13 release verification

The owner approved the development ZIP after testing a MaxToBlender-converted
scene. On Windows with Blender 5.2.5 LTS (`5f2fd03c4701`), the rebuilt ZIP
matched the approved download byte for byte. Background registration and
material assignment passed from the extracted package. Independent GUI,
live-browser and window-size checks passed. Exact 5.2.4 and wider platform and
DPI coverage remain unverified.

SHA-256: `9106c4d7c30c8082fc46ea3f21b990f411ccadf4b69b8e57aa480615d0cac3c7`.

## Material assignment and UV compatibility development verification

On Windows with Blender 5.2.5 LTS (`5f2fd03c4701`), the independent runtime and
GUI checks, live browser GUI check, and `tests/blender_material_assignment.py`
passed. Assignment coverage includes native and named-UV shader graphs, nested
and reused groups, multiple selected objects, shared material and mesh data,
single- and multi-material meshes, unused, empty and missing slots, and meshes
with missing, matching or multiple UV layers.

A disposable GUI smoke test built both named and active-render UV materials
using the adjacent MaxToBlender bitmap builder. In the browser, Escape canceled
the UV confirmation before assignment, confirming applied the named material,
and the portable material applied without a missing-name prompt.

The normal add-on build script produced the development ZIP from a temporary
checkout copy because the existing ignored distribution path was read-only in
the session. The checked-in 0.1.9 stable archive retained its recorded SHA-256.
No release was cut.

In the 0.1.10 scene report, the first apply on a slotless plane added the
material in Properties, while the second turned the plane blue in Material
Preview. The follow-up uses object linkage immediately for newly created
slots, matching the existing-slot path. The assignment test checks the
evaluated face material on the first apply and verifies reapplying adds
neither a material user nor a slot.

## 0.1.9 release verification - 2026-12-23

Approved repeated-launch handling and initial window placement. A second
Scene Materials launch reuses its live browser and requests focus without
changing its position. On Windows, a newly created browser is centered over the
invoking Blender window, while the existing half-height and saved-size behavior
remains intact.

On Windows, Blender 5.2.5 LTS (`5f2fd03c4701`): background registration/runtime,
independent GUI lifecycle and singleton checks, window-size GUI checks for
first-open dimensions and persisted resize, and live-browser GUI checks passed.
The GUI test verifies that the new browser's native frame is centered on the
source Blender frame. Exact 5.2.4 and other platform/DPI combinations remain
unverified. The stable archive is byte-for-byte identical to the validated
development build. SHA-256: `b7ba6a78d6b217967345e787f6960e6ef2d4612f93988cfa22f5e1ea958aa706`.

## 0.1.8 conflict resolution verification — 2026-12-22

Resolved the committed `actions.py` and `window_size.py` conflict markers on
`dev/material-browser-conflict-resolution`. Compared the resulting Python files
with the approved 0.1.8 ZIP: all package source files match. In
particular, graph creation performs one fullscreen-area operation and refreshes
under the target-window context, avoiding a `context.screen is None` failure.

On Windows, Blender 5.2.5 LTS (`5f2fd03c4701`), Python syntax compilation,
`tests/blender_runtime.py`, and the targeted `tests/blender_window_size_gui.py`
passed. The GUI check covers first-open dimensions, persisted resize across
close/reopen, source-context preservation, and timer cleanup. The test now uses
an isolated ignored config and writes a JSON result with a nonzero process exit
on failure. Exact Blender 5.2.4 and wider platform/DPI coverage remain unverified.

## 0.1.8 window host continuation — 2026-12-17

Verified on Windows, Blender 5.2.5 LTS (`5f2fd03c4701`). The parentless main-window
host maximizes its Shader Editor and retains the source scene/View Layer.
Background runtime and independent GUI checks passed. The new sizing regression
verifies pinned graph identity, source-area half-height first open, native resize
persistence across close/reopen, and timer cleanup. Combined toolbar testing
with RenderViewPRO passed actual Spacebar cycles before/inside focus. No stable
promotion or remote publication is included. Exact 5.2.4/DPI coverage is open.

## Earlier verification

Verified on Blender 5.2.5 LTS (5f2fd03c4701), Windows. The source package identified
in ORIGIN.json passed repeated independent registration with BlenderToolbar absent,
combined registration of all three extracted tools, and toolbar optional routing
with fallback and unchanged layouts. GUI checks covered independent windows,
materials and pinned graph selection preservation, both render engines, selected
rename, scoped disable/Escape/pending cleanup, and one-step rename Undo/Redo with
restored temporary canvas cleanup. No installed toolbar is required to use this
project. Export changes only development/build documentation, not Python payloads.

Unverified: exact Blender 5.2.4, other platforms, wider monitor/DPI combinations
and exhaustive modes/operators. Public license/distribution acceptance and stable
promotion are not implied by these development checks.

## 0.1.1 verification

On Blender 5.2.5 LTS (5f2fd03c4701), this project's GUI test verifies the native
tool title, repair after an intentional caption reset, fullscreen-area state,
collapsed header/footer/sidebar, unchanged source screen/areas and global region
visibility-toggle preference, and close-X cleanup. Combined tool and toolbar
fallback GUI checks pass. Renamer's one-step Undo/Redo check also passes.

## Scene separators and live material browser verification

Blender 5.2.5 LTS (5f2fd03c4701), Windows. Object Renamer 0.1.4 defaults to
underscore; the 20-object batch/Refresh/empty-selection/one-step Undo/Redo GUI
check passed. Four pure naming tests and the independent runtime checks passed.
Render Controls 0.1.3 passed three pure output-template tests, native frame_path
expansion with extensions and explicit padding, PNG selection, and saved/reloaded
EXR format plus separator preservation. Actual tiny EEVEE/Cycles queue renders
passed underscore custom frames, dot-separated scene-range frames and no-separator
output, while preserving camera-lock/restoration and stop/cancel-handler checks.

Material Browser 0.1.2 passed original-tree editing, switching without source
selection or active-slot changes, visible sidebar category, scene/unused lists,
Refresh, separate windows, deferred Undo/Redo identity repair and disable preserving
native editors. Visual inspection with 16 materials confirmed readable list names
beside the original live graph. The combined built-package registration/routing
and GUI suites passed; per-tool caches, timers and handlers remain isolated.
Only disposable scenes were used. Exact 5.2.4 and broader DPI/platform coverage
remain unverified. Stable and the approved portable layout snapshot are unchanged.

## Direct Scene Materials 0.1.3 / Render Settings 0.1.4 verification

Actual runtime: Blender 5.2.5 LTS (5f2fd03c4701), Windows. Direct material launch,
left UI-region alignment and measured fit-scale ratio 0.65 passed in a disposable
GUI. Live original-tree switching/edits, source selection preservation, separate
windows, Refresh and Undo/Redo recovery also passed. An explicitly empty-material
scene opened its native graph and empty left list, and native close preserved the
source workspace. No intermediate floating material-list canvas is created.

The combined built-package GUI and background registration/routing suites passed.
The Render Settings native caption/lifecycle check passed, and background tests
confirmed its RNA label, factory PNG format and preserved saved EXR format. The
Use PNG button is removed from draw; its old operator remains internal for existing
custom action compatibility. Renamer 0.1.4 is unchanged. Exact 5.2.4 and wider DPI/
platform coverage remain unverified. Stable and portable layout are unchanged.

## Stable promotion — 2026-12-17

Owner-approved 0.1.8 stable archive: `blender_material_browser-0.1.8.zip`.
SHA256: `467b8ac9eb40202c8fb20add791e79ec781f2c4f43b3942e179ea2fe158066d2`. The tested source is unchanged by promotion.
