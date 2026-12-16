# Viewport Editing Warning Outline

Version 1.0.1 | Blender 4.5.0 and newer

Displays red Auto Merge and green Proportional Editing outlines, with optional warning labels and independent customizable colors. Uses native viewport drawing and reads current tool settings on redraw. Preferences are stored by Blender. No network access or external dependencies.

## Installation
Install the ZIP from Edit > Preferences > Get Extensions > Install from Disk. Configure colors and labels in Add-ons preferences.

## Version 1.0.1
- Removed background settings polling and file-load callback.
- Removed the Modeling classification tag.
- Retained viewport drawing and preference properties.
- Warning updates follow native viewport redraws.


## Prepared update: 1.0.11

The 1.0.11 installation package includes the following changes. Source synchronization and release publication are pending.

- Correct Face Attributes warning with optional inversion and disabled-state label.
- UV Editor proportional editing warnings.
- Independent warning visibility, text, outline, fade and colors.
- Adjustable text size, background opacity and nine positions.
- Full and corner-only borders, adjustable opacity and spacing.
- Default 3 px outline, zero edge offset and zero gap; overlapping warnings blend colors.
- Unsaved changes reminder (off by default), with outline rendering priority.
- Centered labels relative to the full editor width.
- Reduced forced redraws and cached text measurements and border geometry.

Runtime validation of 1.0.11 is pending.

## License
GPL-3.0-or-later. See LICENSE.txt.
