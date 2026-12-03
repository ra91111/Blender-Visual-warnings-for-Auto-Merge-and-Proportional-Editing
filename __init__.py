# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw configurable warnings for active modeling tool settings."""

from functools import lru_cache

import blf
import bpy
import gpu
from bpy.props import BoolProperty, FloatVectorProperty
from bpy.app.handlers import persistent
from gpu_extras.batch import batch_for_shader

BORDER_WIDTH = 2
BORDER_INSET = 2
BORDER_SPACING = 4
FONT_SIZE = 11
TEXT_OFFSET = 2
TEXT_SPACING = 3
BORDER_TEXT_GAP = 4
CHECK_INTERVAL = 0.2
RED = (1.0, 0.025, 0.025)
GREEN = (0.1, 1.0, 0.1)
REGION_TYPES = ('WINDOW', 'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER',
                'ASSET_SHELF', 'ASSET_SHELF_HEADER')

_handles = []
_window_states = {}
_shader = None
_registered = False
_preferences_dirty = False


def _preferences_changed(self, context):
    # Property update callbacks may run in a threaded context. Defer redraws
    # to the application timer rather than touching UI data here.
    global _preferences_dirty
    _preferences_dirty = True


class VIEWPORTWARNING_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__

    show_text: BoolProperty(
        name="Show Warning Text", default=True,
        description="Display warning messages inside the viewport",
        update=_preferences_changed,
    )
    automerge_border_color: FloatVectorProperty(
        name="Border Color", subtype='COLOR_GAMMA', size=3,
        min=0.0, max=1.0, default=RED, update=_preferences_changed,
        description="Auto Merge border color",
    )
    automerge_text_color: FloatVectorProperty(
        name="Text Color", subtype='COLOR_GAMMA', size=3,
        min=0.0, max=1.0, default=RED, update=_preferences_changed,
        description="Auto Merge label color",
    )
    soft_selection_border_color: FloatVectorProperty(
        name="Border Color", subtype='COLOR_GAMMA', size=3,
        min=0.0, max=1.0, default=GREEN, update=_preferences_changed,
        description="Proportional Editing border color",
    )
    soft_selection_text_color: FloatVectorProperty(
        name="Text Color", subtype='COLOR_GAMMA', size=3,
        min=0.0, max=1.0, default=GREEN, update=_preferences_changed,
        description="Proportional Editing label color",
    )

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(self, 'show_text')
        for title, prefix in (('Auto Merge', 'automerge'),
                              ('Soft Selection (Proportional Editing)', 'soft_selection')):
            box = layout.box()
            box.label(text=title)
            box.prop(self, prefix + '_border_color')
            row = box.row()
            row.enabled = self.show_text
            row.prop(self, prefix + '_text_color')


def _get_preferences(context):
    addon = context.preferences.addons.get(__package__)
    return addon.preferences if addon else None


def _warning_flags(settings, mode):
    auto = mode == 'EDIT_MESH' and settings.use_mesh_automerge
    soft = (settings.use_proportional_edit_objects if mode == 'OBJECT'
            else settings.use_proportional_edit if mode.startswith('EDIT') else False)
    return bool(auto), bool(soft)


def _rgba(color):
    return (*color, 1.0)


def _get_warnings(context, prefs):
    auto, soft = _warning_flags(context.scene.tool_settings, context.mode)
    warnings = []
    if auto:
        warnings.append((_rgba(prefs.automerge_border_color if prefs else RED),
                         _rgba(prefs.automerge_text_color if prefs else RED),
                         'AUTO MERGE IS ENABLED'))
    if soft:
        warnings.append((_rgba(prefs.soft_selection_border_color if prefs else GREEN),
                         _rgba(prefs.soft_selection_text_color if prefs else GREEN),
                         'SOFT SELECTION IS ENABLED'))
    return warnings


def _get_shader():
    global _shader
    if _shader is None:
        _shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    return _shader


@lru_cache(maxsize=128)
def _border_batch(aw, ah, rx, ry, rw, rh, inset):
    """Clip a single editor-wide ring to the current region."""
    left, right = inset, aw - inset
    bottom, top = inset, ah - inset
    t = BORDER_WIDTH
    if right - left <= 2 * t or top - bottom <= 2 * t:
        return None
    vertices = []

    def rectangle(x0, y0, x1, y1):
        x0, y0 = max(x0, rx), max(y0, ry)
        x1, y1 = min(x1, rx + rw), min(y1, ry + rh)
        if x1 <= x0 or y1 <= y0:
            return
        x0, x1 = x0 - rx, x1 - rx
        y0, y1 = y0 - ry, y1 - ry
        vertices.extend(((x0, y0), (x1, y0), (x1, y1),
                         (x0, y0), (x1, y1), (x0, y1)))

    rectangle(left, bottom, right, bottom + t)
    rectangle(left, top - t, right, top)
    rectangle(left, bottom + t, left + t, top - t)
    rectangle(right - t, bottom + t, right, top - t)
    if not vertices:
        return None
    return batch_for_shader(_get_shader(), 'TRIS', {'pos': vertices})


def _draw_borders(area, region, warnings):
    batches = []
    for i, (border, _text, _message) in enumerate(warnings):
        batch = _border_batch(area.width, area.height,
                              region.x - area.x, region.y - area.y,
                              region.width, region.height,
                              BORDER_INSET + i * BORDER_SPACING)
        if batch is not None:
            batches.append((batch, border))
    if not batches:
        return
    shader = _get_shader()
    blend = gpu.state.blend_get()
    depth = gpu.state.depth_test_get()
    try:
        gpu.state.blend_set('ALPHA')
        gpu.state.depth_test_set('NONE')
        shader.bind()
        for batch, color in batches:
            shader.uniform_float('color', color)
            batch.draw(shader)
    finally:
        gpu.state.depth_test_set(depth)
        gpu.state.blend_set(blend)


def _safe_top(area, region, warning_count):
    """Return the upper text boundary in region-local coordinates."""
    depth = (BORDER_INSET + max(0, warning_count - 1) * BORDER_SPACING
             + BORDER_WIDTH + BORDER_TEXT_GAP)
    safe = min(region.y + region.height, area.y + area.height - depth)
    space = area.spaces.active
    for item in area.regions:
        if item.height <= 1 or item.alignment != 'TOP':
            continue
        if item.type == 'HEADER' and space.show_region_header:
            safe = min(safe, item.y)
        elif item.type == 'TOOL_HEADER' and space.show_region_tool_header:
            safe = min(safe, item.y)
    return safe - region.y - TEXT_OFFSET


def _text_bounds(area, region, top, bottom):
    """Keep labels inside the unobstructed horizontal viewport band."""
    left, right = 5, region.width - 5
    space = area.spaces.active
    for item in area.regions:
        if item.width <= 1 or item.height <= 1:
            continue
        if item.type == 'UI' and space.show_region_ui:
            side = item.alignment
        elif item.type == 'TOOLS' and space.show_region_toolbar:
            side = item.alignment
        else:
            continue
        if item.y >= region.y + top or item.y + item.height <= region.y + bottom:
            continue
        if side == 'LEFT':
            left = max(left, item.x + item.width - region.x + 5)
        elif side == 'RIGHT':
            right = min(right, item.x - region.x - 5)
    return left, right


def _draw_text(area, region, warnings):
    y = _safe_top(area, region, len(warnings))
    center = area.x + area.width / 2 - region.x
    font = 0
    blf.size(font, FONT_SIZE)
    blf.enable(font, blf.SHADOW)
    try:
        blf.shadow(font, 3, 0.0, 0.0, 0.0, 1.0)
        blf.shadow_offset(font, 1, -1)
        for _border, color, message in warnings:
            width, height = blf.dimensions(font, message)
            baseline = y - height
            if baseline < 5:
                break
            left, right = _text_bounds(area, region, y, baseline - 2)
            if width <= right - left:
                x = max(left, min(center - width / 2, right - width))
                blf.position(font, round(x), round(baseline), 0)
                blf.color(font, *color)
                blf.draw(font, message)
            y -= max(FONT_SIZE, height) + TEXT_SPACING
    finally:
        blf.disable(font, blf.SHADOW)


def _draw_warning():
    context = bpy.context
    area, region = context.area, context.region
    if (area is None or area.type != 'VIEW_3D' or region is None
            or context.scene is None or region.width <= 1 or region.height <= 1):
        return
    prefs = _get_preferences(context)
    warnings = _get_warnings(context, prefs)
    if not warnings:
        return
    _draw_borders(area, region, warnings)
    if region.type == 'WINDOW' and (prefs is None or prefs.show_text):
        _draw_text(area, region, warnings)


def _redraw_window(window):
    if window.screen:
        for area in window.screen.areas:
            if area.type == 'VIEW_3D':
                area.tag_redraw()


def _redraw_all():
    wm = bpy.context.window_manager
    if wm:
        for window in wm.windows:
            _redraw_window(window)


def _monitor_settings():
    global _preferences_dirty
    wm = bpy.context.window_manager
    if wm is None:
        return CHECK_INTERVAL
    dirty = _preferences_dirty
    _preferences_dirty = False
    states = {}
    for window in wm.windows:
        scene, screen, layer = window.scene, window.screen, window.view_layer
        if scene is None or screen is None or layer is None:
            continue
        obj = layer.objects.active
        ts = scene.tool_settings
        key = window.as_pointer()
        state = (screen.as_pointer(), scene.as_pointer(), layer.as_pointer(),
                 ts.use_mesh_automerge, ts.use_proportional_edit,
                 ts.use_proportional_edit_objects,
                 obj.mode if obj else 'OBJECT', obj.type if obj else None)
        states[key] = state
        if dirty or _window_states.get(key) != state:
            _redraw_window(window)
    _window_states.clear()
    _window_states.update(states)
    return CHECK_INTERVAL


def _clear_resources():
    global _shader
    _border_batch.cache_clear()
    _shader = None
    _window_states.clear()


@persistent
def _on_load(_dummy):
    _clear_resources()


def register():
    global _registered
    if _registered:
        return
    bpy.utils.register_class(VIEWPORTWARNING_Preferences)
    _registered = True
    if bpy.app.background:
        return
    try:
        for kind in REGION_TYPES:
            try:
                handle = bpy.types.SpaceView3D.draw_handler_add(
                    _draw_warning, (), kind, 'POST_PIXEL')
            except (TypeError, ValueError, RuntimeError) as error:
                if kind in ('WINDOW', 'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER'):
                    raise
                print(f'[Viewport Editing Warning Outline] {kind}: {error}')
                continue
            _handles.append((handle, kind))
        bpy.app.handlers.load_post.append(_on_load)
        bpy.app.timers.register(_monitor_settings, first_interval=0.1, persistent=True)
        _redraw_all()
    except Exception:
        unregister()
        raise


def unregister():
    global _registered, _preferences_dirty
    if bpy.app.timers.is_registered(_monitor_settings):
        bpy.app.timers.unregister(_monitor_settings)
    if _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    for handle, kind in reversed(_handles):
        try:
            bpy.types.SpaceView3D.draw_handler_remove(handle, kind)
        except (ValueError, RuntimeError, ReferenceError) as error:
            print(f'[Viewport Editing Warning Outline] Cleanup {kind}: {error}')
    _handles.clear()
    _clear_resources()
    _preferences_dirty = False
    if _registered:
        bpy.utils.unregister_class(VIEWPORTWARNING_Preferences)
        _registered = False
    if not bpy.app.background:
        _redraw_all()
