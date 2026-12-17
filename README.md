# Viewport Editing Warning Outline

Version 1.0.17 | Blender 4.5.0 and newer

Visual warnings for Auto Merge, Proportional Editing, Correct Face Attributes and unsaved changes. Supports the 3D Viewport and UV Editor where applicable.

## Installation
1. Download [viewport_editing_warning_outline-1.0.17.zip](https://github.com/ra91111/Blender-Visual-warnings-for-Auto-Merge-and-Proportional-Editing/raw/main/viewport_editing_warning_outline-1.0.17.zip) and leave it zipped.
2. In Blender, open **Edit → Preferences → Get Extensions**, open the menu at the top right and choose **Install from Disk**.
3. Select the ZIP, then configure the warnings under **Preferences → Add-ons → Viewport Editing Warning Outline**.

## Outline priority in 1.0.17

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
[GitHub Actions](https://github.com/ra91111/Blender-Visual-warnings-for-Auto-Merge-and-Proportional-Editing/actions) runs Blender 4.5.18 and 5.3.1 in background mode. The tests exercise registration, mesh editing settings, simulated UV contexts and outline order. The draw order checks use a simulated GPU. A separate Xvfb test installs the ZIP and exercises both editors with software OpenGL, including live callbacks, timers and cleanup. It does not compare screenshots.

## License
GPL-3.0-or-later.

## Tips for 1.0.17

Disable **Follow Master Flash** on a modeling warning to control it independently with **Fade Outline**. Leave both off for a steady border. **Use Custom Interval** controls timing separately.

Centered labels shift only when space is constrained. Narrow editors use shorter messages such as **CFA OFF** for Correct Face Attributes and **PROP ON** for Proportional Editing.

Saving a copy to a different file leaves the reminder clock running. Saving the working file or loading another file resets it.
