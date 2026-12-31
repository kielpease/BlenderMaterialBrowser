# Scene Materials 0.1.13

Install [blender_material_browser-0.1.13.zip](blender_material_browser-0.1.13.zip) through Blender Preferences > Add-ons > Install from Disk.
Enable the add-on and restart Blender.

On Windows, each new browser window is centered over the main Blender window and
opens at about half its previous height. Launching Scene Materials again focuses
the existing browser without moving it. The browser remembers its width and
height after resizing and restores them on reopen, including after a Blender
restart. Verified in Blender 5.2.5 LTS.

Version 0.1.13 adds active-slot and entire-object assignment, compatibility
warnings for missing named UV maps, and a native material Preview panel.
Newly created slots use object linkage on the first apply. The owner confirmed
the build in a MaxToBlender-converted scene. Validation used Blender 5.2.5 LTS
(`5f2fd03c4701`) on Windows. Exact 5.2.4 and wider platform/DPI coverage remain
unverified.

[Usage](../README.md) | [SHA256 checksums](SHA256SUMS)

Previous stable downloads: [0.1.9](blender_material_browser-0.1.9.zip) and
[0.1.8](blender_material_browser-0.1.8.zip).
