# Viewport Editing Warning Outline

Version 1.0.15 | Blender 4.5.0 and newer

Visual warnings for Auto Merge, Proportional Editing, Correct Face Attributes and unsaved changes. Supports the 3D Viewport and UV Editor where applicable.

## Installation
Download the installation ZIP and use Edit > Preferences > Get Extensions > Install from Disk. Configure the warnings in add-on preferences.

## Features
- Independent warning colors, visibility, text and outline controls.
- Adjustable text size, position, background, outline thickness, spacing and opacity.
- Optional smooth fading with master and per-warning intervals.
- Optional unsaved changes reminder, disabled by default.
- Correct Face Attributes inversion and settings-change redraw notifications.
- Auto Merge outline takes priority over green and yellow; unsaved changes retains highest priority.

## Testing
GitHub Actions runs background smoke tests for Blender 4.5.18 and 5.3.1. Runtime results for this package are not yet verified.

## License
GPL-3.0-or-later.
