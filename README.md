# Viewport Editing Warning Outline

Version 1.0.16 | Blender 4.5.0 and newer

Visual warnings for Auto Merge, Proportional Editing, Correct Face Attributes and unsaved changes. Supports the 3D Viewport and UV Editor where applicable.

## Installation
1. Download [viewport_editing_warning_outline-1.0.16.zip](https://github.com/ra91111/Blender-Visual-warnings-for-Auto-Merge-and-Proportional-Editing/raw/main/viewport_editing_warning_outline-1.0.16.zip) and leave it zipped.
2. In Blender, open **Edit → Preferences → Get Extensions**, open the menu at the top right and choose **Install from Disk**.
3. Select the ZIP, then configure the warnings under **Preferences → Add-ons → Viewport Editing Warning Outline**.

## Outline priority in 1.0.16

The default 3 px outlines share the same edge with zero offset. Auto Merge draws over Proportional Editing and Correct Face Attributes. When the teal unsaved changes reminder is active, it has the edge to itself throughout its fade. The reminder is off by default and does not save the file.

Set **Outline Gap** above zero to see separate borders. The reminder stays on the outside. For text alone, leave text enabled and turn off the outline.

## Features
- Independent warning colors, visibility, text and outline controls.
- Adjustable text size, position, background, outline thickness, spacing and opacity.
- Optional smooth fading with master and per-warning intervals.
- Optional unsaved changes reminder, disabled by default.
- Correct Face Attributes inversion and settings-change redraw notifications.
- Auto Merge outline takes priority over green and yellow; unsaved changes retains highest priority.

## Testing
[GitHub Actions](https://github.com/ra91111/Blender-Visual-warnings-for-Auto-Merge-and-Proportional-Editing/actions) runs Blender 4.5.18 and 5.3.1 in background mode. The tests exercise registration, mesh editing settings, simulated UV contexts and outline order. The draw order checks use a simulated GPU and do not verify rendered pixels.

## License
GPL-3.0-or-later.
