# Initial validation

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
