# Viewport Editing Warning Outline

Version 1.0.0 · Minimum Blender version: 4.5.0

Visual reminders for modeling settings that can otherwise be easy to overlook.

## Features

- A red 2-pixel viewport outline when Auto Merge is enabled in mesh Edit Mode.
- A green 2-pixel outline when Proportional Editing (soft selection) is enabled in Object Mode or Edit Mode.
- Both outlines and both labels when both warnings are active.
- Optional 11-pixel labels below visible headers and inside the innermost border, including full-screen viewports.
- Independent border and label colors for each warning, configurable in Add-on Preferences.
- The outline follows the edges of the 3D View editor, including its supported sidebar and toolbar regions.

## Installation and use

1. Disable or uninstall any earlier legacy version of this add-on.
2. In Blender, open Edit > Preferences > Get Extensions, select Install from Disk from the menu, and choose the extension ZIP.
3. Enable the extension if necessary. Under Preferences > Add-ons, expand Viewport Editing Warning Outline to change colors or hide text.
4. Toggle Auto Merge from the mesh Edit Mode Options menu. Toggle Proportional Editing using its header control or O in Object or Edit Mode.
5. Save Preferences if automatic preference saving is disabled.

The extension only reads tool settings and draws overlays. It does not change geometry, object transforms, materials, scene settings, shortcuts, or saved project data. It requires no network connection, external packages, or special permissions. The colors and text toggle are stored by Blender's normal add-on preferences mechanism.

## Development

From the source directory, run `blender --command extension validate`, then `blender --command extension build`. Validate the resulting ZIP with `blender --command extension validate path/to/package.zip`. Install from disk and test the interface before publishing.

## License

GNU General Public License, version 3 or (at your option) any later version. See LICENSE.txt. This program is distributed without any warranty, including implied warranties of merchantability or fitness for a particular purpose.
