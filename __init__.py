# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw configurable warnings for active modeling tool settings."""
from functools import lru_cache
from time import monotonic
import blf
import bpy
from bpy.app.handlers import persistent
import gpu
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, IntProperty
from gpu_extras.batch import batch_for_shader

BORDER_WIDTH = 2
BORDER_INSET = 2
BORDER_SPACING = 3
FONT_SIZE = 11
TEXT_OFFSET = 2
TEXT_SPACING = 3
BORDER_TEXT_GAP = 4
RED = (1.0, 0.025, 0.025)
GREEN = (0.1, 1.0, 0.1)
TEAL = (0.0, 0.75, 0.85)
SAVE_MESSAGE = 'UNSAVED CHANGES - SAVE YOUR WORK'
_last_save = monotonic()
YELLOW = (1.0, 0.85, 0.02)
REGION_TYPES = ('WINDOW', 'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER',
                'ASSET_SHELF', 'ASSET_SHELF_HEADER')
_handles = []
_shader = None
_registered = False

class VIEWPORTWARNING_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__
    show_text: BoolProperty(name='Show Warning Text', default=True,
                            description='Display warning messages inside the viewport')
    automerge_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=RED, description='Auto Merge border color')
    automerge_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=RED, description='Auto Merge label color')
    soft_selection_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=GREEN, description='Proportional Editing border color')
    soft_selection_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=GREEN, description='Proportional Editing label color')

    show_correct_face_attributes: BoolProperty(name='Enable Warning', default=True)
    show_uv_soft_selection: BoolProperty(name='Show in UV Editor', default=True)
    correct_face_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=YELLOW)
    correct_face_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=YELLOW)

    flash_outline: BoolProperty(name='Flash Warning Outline', default=False, update=lambda self, context: _sync_flash_timer())
    flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())

    outline_width: IntProperty(name='Outline Thickness', description='Warning outline thickness in pixels', default=2, min=1, max=6, update=lambda self, context: _redraw_all())

    show_save_reminder: BoolProperty(name='Enable Save Reminder', default=False, update=lambda self, context: _sync_flash_timer())
    save_reminder_minutes: IntProperty(name='Remind After (Minutes)', default=15, min=1, max=240, update=lambda self, context: _sync_flash_timer())
    save_flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())
    save_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=TEAL)
    save_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=TEAL)

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(self, 'show_text')
        layout.prop(self, 'outline_width')
        layout.prop(self, 'flash_outline')
        row = layout.row()
        row.enabled = self.flash_outline
        row.prop(self, 'flash_interval')
        for title, prefix in (('Auto Merge', 'automerge'), ('Soft Selection (Proportional Editing)', 'soft_selection'), ('Correct Face Attributes', 'correct_face'), ('Unsaved Changes Reminder', 'save')):
            box = layout.box()
            box.label(text=title)
            if prefix == 'save':
                box.prop(self, 'show_save_reminder')
                box.prop(self, 'save_reminder_minutes')
                box.prop(self, 'save_flash_interval')
            elif prefix == 'correct_face':
                box.prop(self, 'show_correct_face_attributes')
            elif prefix == 'soft_selection':
                box.prop(self, 'show_uv_soft_selection')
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
    uv = getattr(context, 'area', None) is not None and context.area.type == 'IMAGE_EDITOR'
    if uv:
        settings = context.scene.tool_settings
        auto = False
        soft = context.mode == 'EDIT_MESH' and settings.use_proportional_edit and (prefs is None or prefs.show_uv_soft_selection)
    if auto:
        warnings.append((_rgba(prefs.automerge_border_color if prefs else RED),
                         _rgba(prefs.automerge_text_color if prefs else RED),
                         'AUTO MERGE IS ENABLED'))
    if soft:
        warnings.append((_rgba(prefs.soft_selection_border_color if prefs else GREEN),
                         _rgba(prefs.soft_selection_text_color if prefs else GREEN),
                         'SOFT SELECTION IS ENABLED'))
    if not uv and context.mode == 'EDIT_MESH' and getattr(context.scene.tool_settings, 'use_transform_correct_face_attributes', False) and (prefs is None or prefs.show_correct_face_attributes):
        warnings.append((_rgba(prefs.correct_face_border_color if prefs else YELLOW),
                         _rgba(prefs.correct_face_text_color if prefs else YELLOW),
                         'CORRECT FACE ATTRIBUTES IS ENABLED'))
    if _save_due(prefs):
        warnings.append((_rgba(prefs.save_border_color), _rgba(prefs.save_text_color), SAVE_MESSAGE))
    return warnings


def _save_due(prefs):
    return bool(prefs and prefs.show_save_reminder and bpy.data.is_dirty
                and monotonic() - _last_save >= prefs.save_reminder_minutes * 60)


@persistent
def _reset_save_clock(*args):
    global _last_save
    _last_save = monotonic()
    _redraw_all()


def _get_shader():
    global _shader
    if _shader is None:
        _shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    return _shader


@lru_cache(maxsize=128)
def _border_batch(aw, ah, rx, ry, rw, rh, inset, thickness=BORDER_WIDTH):
    """Clip a single editor-wide ring to the current region."""
    left, right = inset, aw - inset
    bottom, top = inset, ah - inset
    t = thickness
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


def _draw_borders(area, region, warnings, thickness=BORDER_WIDTH):
    batches = []
    for i, (border, _text, _message) in enumerate(warnings):
        if border is None:
            continue
        batch = _border_batch(area.width, area.height,
                              region.x - area.x, region.y - area.y,
                              region.width, region.height,
                              BORDER_INSET + i * (thickness + 1), thickness)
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


def _safe_top(area, region, warning_count, thickness=BORDER_WIDTH):
    depth = (BORDER_INSET + max(0, warning_count - 1) * (thickness + 1)
             + thickness + BORDER_TEXT_GAP)
    safe = min(region.y + region.height, area.y + area.height - depth)
    space = area.spaces.active
    for item in area.regions:
        if item.height <= 1 or item.alignment != 'TOP':
            continue
        if item.type == 'HEADER' and getattr(space, 'show_region_header', True):
            safe = min(safe, item.y)
        elif item.type == 'TOOL_HEADER' and getattr(space, 'show_region_tool_header', True):
            safe = min(safe, item.y)
    return safe - region.y - TEXT_OFFSET


def _text_bounds(area, region, top, bottom):
    left, right = 5, region.width - 5
    space = area.spaces.active
    for item in area.regions:
        if item.width <= 1 or item.height <= 1:
            continue
        if item.type == 'UI' and getattr(space, 'show_region_ui', True):
            side = item.alignment
        elif item.type == 'TOOLS' and getattr(space, 'show_region_toolbar', True):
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


def _draw_text(area, region, warnings, thickness=BORDER_WIDTH):
    y = _safe_top(area, region, len(warnings), thickness)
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
    if (area is None or area.type not in {'VIEW_3D', 'IMAGE_EDITOR'} or region is None
            or context.scene is None or region.width <= 1 or region.height <= 1):
        return
    if area.type == 'IMAGE_EDITOR' and area.ui_type != 'UV':
        return
    prefs = _get_preferences(context)
    warnings = _get_warnings(context, prefs)
    if not warnings:
        return
    thickness = prefs.outline_width if prefs else BORDER_WIDTH
    now = monotonic()
    borders = []
    for border, color, message in warnings:
        interval = (prefs.save_flash_interval if prefs and message == SAVE_MESSAGE
                    else prefs.flash_interval if prefs and prefs.flash_outline else None)
        borders.append((border if interval is None or int(now / interval) % 2 == 0 else None, color, message))
    _draw_borders(area, region, borders, thickness)
    if region.type == 'WINDOW' and (prefs is None or prefs.show_text):
        _draw_text(area, region, warnings, thickness)


def _redraw_all():
    wm = bpy.context.window_manager
    if wm:
        for window in wm.windows:
            if window.screen:
                for area in window.screen.areas:
                    if area.type in {'VIEW_3D', 'IMAGE_EDITOR'}:
                        area.tag_redraw()


def _flash_tick():
    prefs = _get_preferences(bpy.context)
    if not _registered or prefs is None or not (prefs.flash_outline or prefs.show_save_reminder):
        return None
    _redraw_all()
    now = monotonic()
    intervals = []
    if prefs.flash_outline:
        intervals.append(prefs.flash_interval)
    if _save_due(prefs):
        intervals.append(prefs.save_flash_interval)
    return min([1.0] + [max(0.01, i - now % i) for i in intervals])


def _sync_flash_timer():
    if bpy.app.background:
        return
    prefs = _get_preferences(bpy.context)
    if bpy.app.timers.is_registered(_flash_tick):
        bpy.app.timers.unregister(_flash_tick)
    if _registered and prefs is not None and (prefs.flash_outline or prefs.show_save_reminder):
        bpy.app.timers.register(_flash_tick, first_interval=0.01, persistent=True)
    _redraw_all()


def _clear_resources():
    global _shader
    _border_batch.cache_clear()
    _shader = None


def register():
    global _registered
    if _registered:
        return
    bpy.utils.register_class(VIEWPORTWARNING_Preferences)
    _registered = True
    if bpy.app.background:
        return
    try:
        _reset_save_clock()
        for handlers in (bpy.app.handlers.save_post, bpy.app.handlers.load_post):
            if _reset_save_clock not in handlers:
                handlers.append(_reset_save_clock)
        for kind in REGION_TYPES:
            try:
                handle = bpy.types.SpaceView3D.draw_handler_add(_draw_warning, (), kind, 'POST_PIXEL')
            except (TypeError, ValueError, RuntimeError) as error:
                if kind in ('WINDOW', 'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER'):
                    raise
                print(f'[Viewport Editing Warning Outline] {kind}: {error}')
                continue
            _handles.append((bpy.types.SpaceView3D, handle, kind))
        for kind in ('WINDOW', 'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER'):
            try:
                handle = bpy.types.SpaceImageEditor.draw_handler_add(_draw_warning, (), kind, 'POST_PIXEL')
            except (TypeError, ValueError, RuntimeError):
                if kind == 'WINDOW':
                    raise
                continue
            _handles.append((bpy.types.SpaceImageEditor, handle, kind))
        _sync_flash_timer()
    except Exception:
        unregister()
        raise


def unregister():
    global _registered
    for handlers in (bpy.app.handlers.save_post, bpy.app.handlers.load_post):
        if _reset_save_clock in handlers:
            handlers.remove(_reset_save_clock)
    if bpy.app.timers.is_registered(_flash_tick):
        bpy.app.timers.unregister(_flash_tick)
    for space_type, handle, kind in reversed(_handles):
        try:
            space_type.draw_handler_remove(handle, kind)
        except (ValueError, RuntimeError, ReferenceError) as error:
            print(f'[Viewport Editing Warning Outline] Cleanup {kind}: {error}')
    _handles.clear()
    _clear_resources()
    if _registered:
        bpy.utils.unregister_class(VIEWPORTWARNING_Preferences)
        _registered = False
    if not bpy.app.background:
        _redraw_all()
