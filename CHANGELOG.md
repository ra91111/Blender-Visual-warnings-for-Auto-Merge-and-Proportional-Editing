# Changelog

## 1.0.17 — Visibility, reminders and performance

- Keep centered labels clear of sidebars and shorten them in narrow editors while preserving the enabled or disabled state.
- Keep the reminder clock running when saving a copy to a different path.
- Add a Follow Master Flash switch for each modeling warning. Existing master behavior remains the default.
- Suspend hidden modeling animations behind a static shared reminder. Reuse text background geometry and avoid redundant timer restarts.
- Expand regression coverage and add a packaging script that verifies both ZIPs against the repository.

## Upgrading from 1.0.1 to 1.0.16

The original red Auto Merge and green Proportional Editing warnings now work alongside a yellow Correct Face Attributes warning and an optional teal save reminder. Proportional Editing also appears in the UV Editor during mesh editing.

- **Keep the editor clear.** Use text alone, corner marks or a full outline. The default 3 px borders share the same edge. Set Outline Gap above zero to see each border separately.
- **Choose what needs attention.** Invert Correct Face Attributes to warn when it is off. Enable the save reminder to flag unsaved work after a chosen interval. It never saves files automatically.
- **Control the animation.** Leave the master flash switch off to animate only selected modeling warnings. Use the master interval or set a different interval for each warning. The save reminder has its own fade switch.

## 1.0.16 — Save reminder priority

- Give the reminder exclusive use of the shared border, including the faintest part of its fade, so other colors cannot show through.
- With separated outlines, reserve the outermost border for the reminder and draw modeling warnings farther inside.
- Place the reminder first in the text list. Other enabled labels remain visible.

## 1.0.15 — Auto Merge priority

- Draw the red Auto Merge outline above Proportional Editing and Correct Face Attributes when they share an edge. The save reminder retains higher priority.

## 1.0.14 — Individual flash intervals

- Add **Use Custom Interval** to each warning. Turn it off to follow the master interval.
- Set fade timing from 0.25 to 5 seconds. The default interval is 0.75 seconds for each half of a fade cycle.

## 1.0.13 — Immediate updates

- Listen for changes to Correct Face Attributes, Auto Merge and Proportional Editing through Blender’s message bus.
- Refresh labels and borders when settings change, so toggling Correct Face Attributes no longer requires another click in the viewport.

## 1.0.12 — Consistent opacity

- Remove automatic dimming when several modeling warnings overlap. The selected opacity and intentional fade animation still apply.

## 1.0.11 — Text centering

- Center labels relative to the full editor width so opening a sidebar no longer shifts the center toward the remaining space.

## 1.0.10 — Shared borders

- Make zero gap place outlines on the same pixels to preserve working space, particularly in the UV Editor.
- Blend overlapping modeling colors and keep separate borders available with a positive gap. Later builds refine opacity and priority.

## 1.0.9 — Compact defaults

- Set the default outline thickness to 3 px, edge offset to 0 px and gap to 0 px.

## 1.0.8 — Inverted Correct Face Attributes warning

- Add **Invert Warning (Warn When Disabled)** in Mesh Edit Mode.
- Display “CORRECT FACE ATTRIBUTES IS DISABLED” when inverted and the setting is off. The standard warning reports the enabled state.

## 1.0.7 — Redraw and performance improvements

- Cache text measurements and clear the cache when the extension is disabled.
- Limit frequent animation redraws to relevant 3D Viewports and UV Editors with active fades. Reduce timer activity when warnings are idle.
- Refresh warning colors when preferences change.

## 1.0.6 — Independent controls and layout

- Enable or hide each warning separately and choose its text, outline and fade settings.
- Add an optional dark text background with adjustable opacity and nine positions combining top, middle or bottom with left, center or right.
- Choose full borders or corner marks. Adjust outline opacity, distance from the edge and spacing between warnings.

## 1.0.5 — Text size

- Add adjustable warning text from 8 to 32 px.

## 1.0.4 — Text-only display

- Add a global outline switch. Leave text enabled for labels alone, or turn text off for outlines alone.

## 1.0.3 — Smooth fades

- Replace abrupt flashing with a gradual fade out and back in. Labels remain steady while outlines animate.

## 1.0.2 — Additional warnings and UV Editor support

- Add a yellow Correct Face Attributes warning in Mesh Edit Mode with independent text and border colors.
- Extend the green Proportional Editing warning to the UV Editor during mesh editing, with a separate visibility toggle.
- Add optional timed flashing and adjustable outline thickness.
- Add a teal reminder for unsaved changes. It is off by default, with a 15-minute threshold adjustable from 1 to 240 minutes. Saving or loading a file resets the timer.

## 1.0.1 — Baseline

- Show Auto Merge in Mesh Edit Mode and Proportional Editing in Object and Edit Modes in the 3D Viewport.
- Customize text and border colors and toggle warning text.
