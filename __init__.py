# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw configurable warnings for active modeling tool settings."""
from functools import lru_cache
from time import monotonic
from math import cos, pi
import blf
import bpy
from bpy.app.handlers import persistent
import gpu
from bpy.props import BoolProperty, FloatProperty, FloatVectorProperty, IntProperty, EnumProperty
from gpu_extras.batch import batch_for_shader

BORDER_WIDTH = 3
BORDER_INSET = 0
FONT_SIZE = 11
TEXT_OFFSET = 2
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
_msgbus_owner = object()

class VIEWPORTWARNING_Preferences(bpy.types.AddonPreferences):
    bl_idname = __package__
    show_outline: BoolProperty(name="Show Warning Outline", default=True, update=lambda self, context: _sync_flash_timer())
    show_text: BoolProperty(name='Show Warning Text', default=True,
                            description='Display warning messages inside the viewport', update=lambda self, context: _sync_flash_timer())
    automerge_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=RED, description='Auto Merge border color', update=lambda self, context: _sync_flash_timer())
    automerge_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=RED, description='Auto Merge label color', update=lambda self, context: _sync_flash_timer())
    soft_selection_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=GREEN, description='Proportional Editing border color', update=lambda self, context: _sync_flash_timer())
    soft_selection_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=GREEN, description='Proportional Editing label color', update=lambda self, context: _sync_flash_timer())

    show_correct_face_attributes: BoolProperty(name='Enable Warning', default=True, update=lambda self, context: _sync_flash_timer())
    show_uv_soft_selection: BoolProperty(name='Show in UV Editor', default=True, update=lambda self, context: _sync_flash_timer())
    correct_face_invert: BoolProperty(name='Invert Warning (Warn When Disabled)', default=False, update=lambda self, context: _sync_flash_timer())
    correct_face_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=YELLOW, update=lambda self, context: _sync_flash_timer())
    correct_face_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=YELLOW, update=lambda self, context: _sync_flash_timer())

    flash_outline: BoolProperty(name='Flash Warning Outline', default=False, update=lambda self, context: _sync_flash_timer())
    flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())

    text_size: IntProperty(name="Warning Text Size", description="Warning font size in pixels", default=FONT_SIZE, min=8, max=32, update=lambda self, context: _redraw_all())

    outline_width: IntProperty(name='Outline Thickness', description='Warning outline thickness in pixels', default=BORDER_WIDTH, min=1, max=6, update=lambda self, context: _redraw_all())

    show_save_reminder: BoolProperty(name='Enable Save Reminder', default=False, update=lambda self, context: _sync_flash_timer())
    save_reminder_minutes: IntProperty(name='Remind After (Minutes)', default=15, min=1, max=240, update=lambda self, context: _sync_flash_timer())
    save_flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())
    save_border_color: FloatVectorProperty(name='Border Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=TEAL, update=lambda self, context: _sync_flash_timer())
    save_text_color: FloatVectorProperty(name='Text Color', subtype='COLOR_GAMMA', size=3, min=0.0, max=1.0, default=TEAL, update=lambda self, context: _sync_flash_timer())

    text_background: BoolProperty(name='Text Background', default=False, update=lambda self, context: _sync_flash_timer())
    automerge_enabled: BoolProperty(name='Enable Warning', default=True, update=lambda self, context: _sync_flash_timer())
    soft_selection_enabled: BoolProperty(name='Enable Warning', default=True, update=lambda self, context: _sync_flash_timer())
    automerge_text: BoolProperty(name='Show Text', default=True, update=lambda self, context: _sync_flash_timer())
    automerge_outline: BoolProperty(name='Show Outline', default=True, update=lambda self, context: _sync_flash_timer())
    automerge_fade: BoolProperty(name='Fade Outline', default=False, update=lambda self, context: _sync_flash_timer())
    soft_selection_text: BoolProperty(name='Show Text', default=True, update=lambda self, context: _sync_flash_timer())
    soft_selection_outline: BoolProperty(name='Show Outline', default=True, update=lambda self, context: _sync_flash_timer())
    soft_selection_fade: BoolProperty(name='Fade Outline', default=False, update=lambda self, context: _sync_flash_timer())
    correct_face_text: BoolProperty(name='Show Text', default=True, update=lambda self, context: _sync_flash_timer())
    correct_face_outline: BoolProperty(name='Show Outline', default=True, update=lambda self, context: _sync_flash_timer())
    correct_face_fade: BoolProperty(name='Fade Outline', default=False, update=lambda self, context: _sync_flash_timer())
    save_text: BoolProperty(name='Show Text', default=True, update=lambda self, context: _sync_flash_timer())
    save_outline: BoolProperty(name='Show Outline', default=True, update=lambda self, context: _sync_flash_timer())
    save_fade: BoolProperty(name='Fade Outline', default=True, update=lambda self, context: _sync_flash_timer())
    background_opacity: FloatProperty(name='Background Opacity', default=0.65, min=0, max=1, subtype="FACTOR", update=lambda self, context: _sync_flash_timer())
    outline_opacity: FloatProperty(name='Outline Opacity', default=1.0, min=0, max=1, subtype="FACTOR", update=lambda self, context: _sync_flash_timer())
    edge_offset: IntProperty(name='Edge Offset', description='Distance from editor edge in pixels', default=BORDER_INSET, min=0, max=20, update=lambda self, context: _sync_flash_timer())
    outline_gap: IntProperty(name='Outline Gap', description='Zero overlaps outlines; positive values separate them by this many pixels', default=0, min=0, max=20, update=lambda self, context: _sync_flash_timer())
    text_vertical: EnumProperty(name='Vertical Position', items=[('TOP', 'Top', ''), ('CENTER', 'Center', ''), ('BOTTOM', 'Bottom', '')], default='TOP', update=lambda self, context: _sync_flash_timer())
    text_horizontal: EnumProperty(name='Horizontal Position', items=[('LEFT', 'Left', ''), ('CENTER', 'Center', ''), ('RIGHT', 'Right', '')], default='CENTER', update=lambda self, context: _sync_flash_timer())
    outline_style: EnumProperty(name='Outline Style', items=[('FULL', 'Full', ''), ('CORNERS', 'Corners', '')], default='FULL', update=lambda self, context: _sync_flash_timer())

    automerge_custom_interval: BoolProperty(name='Use Custom Interval', default=False, update=lambda self, context: _sync_flash_timer())
    automerge_flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())
    soft_selection_custom_interval: BoolProperty(name='Use Custom Interval', default=False, update=lambda self, context: _sync_flash_timer())
    soft_selection_flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())
    correct_face_custom_interval: BoolProperty(name='Use Custom Interval', default=False, update=lambda self, context: _sync_flash_timer())
    correct_face_flash_interval: FloatProperty(name='Flash Interval (Seconds)', default=0.75, min=0.25, max=5.0, update=lambda self, context: _sync_flash_timer())
    save_custom_interval: BoolProperty(name='Use Custom Interval', default=True, update=lambda self, context: _sync_flash_timer())

    automerge_follow_flash: BoolProperty(name='Follow Master Flash', default=True, update=lambda self, context: _sync_flash_timer())
    soft_selection_follow_flash: BoolProperty(name='Follow Master Flash', default=True, update=lambda self, context: _sync_flash_timer())
    correct_face_follow_flash: BoolProperty(name='Follow Master Flash', default=True, update=lambda self, context: _sync_flash_timer())

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(self, 'show_text')
        text_row = layout.row()
        text_row.enabled = self.show_text
        text_row.prop(self, 'text_size')
        for key in ('text_background', 'background_opacity', 'text_vertical', 'text_horizontal'):
            text_row = layout.row()
            text_row.enabled = self.show_text
            text_row.prop(self, key)
        layout.prop(self, 'show_outline')
        outline = layout.column()
        outline.enabled = self.show_outline
        for key in ('outline_width', 'outline_style', 'outline_opacity', 'edge_offset', 'outline_gap'):
            outline.prop(self, key)
        outline.prop(self, 'flash_outline')
        row = outline.row()
        row.prop(self, 'flash_interval', text='Master Flash Interval (Seconds)')
        for title, prefix in (('Auto Merge', 'automerge'), ('Soft Selection (Proportional Editing)', 'soft_selection'), ('Correct Face Attributes', 'correct_face'), ('Unsaved Changes Reminder', 'save')):
            box = layout.box()
            box.label(text=title)
            if prefix == 'save':
                box.prop(self, 'show_save_reminder')
                box.prop(self, 'save_reminder_minutes')
            elif prefix == 'correct_face':
                box.prop(self, 'show_correct_face_attributes')
                box.prop(self, 'correct_face_invert')
            elif prefix == 'soft_selection':
                box.prop(self, 'show_uv_soft_selection')
            if prefix in ('automerge', 'soft_selection'):
                box.prop(self, prefix + '_enabled')
            for key in ('text', 'outline'):
                box.prop(self, prefix + '_' + key)
            if prefix != 'save':
                box.prop(self, prefix + '_follow_flash')
            row = box.row()
            row.enabled = not _master_applies(self, prefix)
            row.prop(self, prefix + '_fade')
            box.prop(self, prefix + '_custom_interval')
            row = box.row()
            row.enabled = getattr(self, prefix + '_custom_interval')
            row.prop(self, prefix + '_flash_interval')
            row = box.row()
            row.enabled = self.show_outline
            row.prop(self, prefix + '_border_color')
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
    if auto and (prefs is None or prefs.automerge_enabled):
        warnings.append((_rgba(prefs.automerge_border_color if prefs else RED),
                         _rgba(prefs.automerge_text_color if prefs else RED),
                         'AUTO MERGE IS ENABLED'))
    if soft and (prefs is None or prefs.soft_selection_enabled):
        warnings.append((_rgba(prefs.soft_selection_border_color if prefs else GREEN),
                         _rgba(prefs.soft_selection_text_color if prefs else GREEN),
                         'SOFT SELECTION IS ENABLED'))
    correct_face_inverted = bool(prefs and prefs.correct_face_invert)
    correct_face_enabled = bool(getattr(context.scene.tool_settings, 'use_transform_correct_face_attributes', False))
    if not uv and context.mode == 'EDIT_MESH' and correct_face_enabled != correct_face_inverted and (prefs is None or prefs.show_correct_face_attributes):
        warnings.append((_rgba(prefs.correct_face_border_color if prefs else YELLOW),
                         _rgba(prefs.correct_face_text_color if prefs else YELLOW),
                         'CORRECT FACE ATTRIBUTES IS DISABLED' if correct_face_inverted else 'CORRECT FACE ATTRIBUTES IS ENABLED'))
    if _save_due(prefs):
        warnings.append((_rgba(prefs.save_border_color), _rgba(prefs.save_text_color), SAVE_MESSAGE))
    return warnings


def _save_due(prefs):
    return bool(prefs and prefs.show_save_reminder and bpy.data.is_dirty
                and monotonic() - _last_save >= prefs.save_reminder_minutes * 60)


@persistent
def _saved(filepath, *_):
    # Save As Copy supplies the copy path while the active file stays unchanged.
    if filepath == bpy.data.filepath:
        _reset_save_clock()


@persistent
def _reset_save_clock(*args):
    global _last_save
    _last_save = monotonic()
    _subscribe_settings()
    _redraw_all()


def _get_shader():
    global _shader
    if _shader is None:
        _shader = gpu.shader.from_builtin('UNIFORM_COLOR')
    return _shader


@lru_cache(maxsize=128)
def _border_batch(aw, ah, rx, ry, rw, rh, inset, thickness=BORDER_WIDTH, corners=False):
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
    if corners:
        length = min(40, (right-left)/2, (top-bottom)/2)
        for x, dx in ((left, 1), (right, -1)):
            for y, dy in ((bottom, 1), (top, -1)):
                rectangle(min(x,x+dx*length), min(y,y+dy*t), max(x,x+dx*length), max(y,y+dy*t))
                rectangle(min(x,x+dx*t), min(y+dy*t,y+dy*length), max(x,x+dx*t), max(y+dy*t,y+dy*length))
    else:
        rectangle(left, bottom, right, bottom + t)
        rectangle(left, top - t, right, top)
        rectangle(left, bottom + t, left + t, top - t)
        rectangle(right - t, bottom + t, right, top - t)
    if not vertices:
        return None
    return batch_for_shader(_get_shader(), 'TRIS', {'pos': vertices})


def _draw_borders(area, region, warnings, thickness=BORDER_WIDTH, prefs=None):
    batches = []
    spacing = prefs.outline_gap if prefs else 0
    warnings = sorted(warnings, key=lambda item: 2 if item[2] == SAVE_MESSAGE else 1 if item[2] == "AUTO MERGE IS ENABLED" else 0)
    # The save reminder owns the outer ring, even during its fade.
    save = [item for item in warnings if item[2] == SAVE_MESSAGE and item[0] is not None]
    if save:
        others = [item for item in warnings if item[2] != SAVE_MESSAGE]
        warnings = save + others if spacing else save
    elif spacing == 0:
        modeling = [item for item in warnings if item[2] not in (SAVE_MESSAGE, "AUTO MERGE IS ENABLED") and item[0] is not None and item[0][3] > 0.001]
        auto = [item for item in warnings if item[2] == "AUTO MERGE IS ENABLED"]
        save = [item for item in warnings if item[2] == SAVE_MESSAGE]
        if len(modeling) > 1:
            weight = sum(item[0][3] for item in modeling)
            rgb = tuple(sum(item[0][c] * item[0][3] for item in modeling) / weight for c in range(3))
            alpha = max(item[0][3] for item in modeling)
            modeling = [((*rgb, alpha), modeling[0][1], modeling[0][2])]
        warnings = modeling + auto + save
    for i, (border, _text, _message) in enumerate(warnings):
        if border is None or border[3] <= 0.001:
            continue
        batch = _border_batch(area.width, area.height,
                              region.x - area.x, region.y - area.y,
                              region.width, region.height,
                              (prefs.edge_offset if prefs else BORDER_INSET) + (i * (thickness + spacing) if spacing else 0), thickness, bool(prefs and prefs.outline_style == "CORNERS"))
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
    depth = (BORDER_INSET + max(0, warning_count - 1) * thickness
             + thickness + BORDER_TEXT_GAP)
    if thickness == 0:
        depth = BORDER_TEXT_GAP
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


@lru_cache(maxsize=256)
def _measure_text(size, message):
    blf.size(0,size)
    return blf.dimensions(0,message)


@lru_cache(maxsize=128)
def _background_batch(left, bottom, right, top):
    points = [(left, bottom), (right, bottom), (right, top), (left, top)]
    return batch_for_shader(_get_shader(), 'TRI_FAN', {'pos': points})


_SHORT = {
    'AUTO MERGE IS ENABLED': ('AUTO MERGE ON', 'MERGE ON'),
    'SOFT SELECTION IS ENABLED': ('SOFT SELECT ON', 'PROP ON'),
    'CORRECT FACE ATTRIBUTES IS ENABLED': ('FACE ATTR ON', 'CFA ON'),
    'CORRECT FACE ATTRIBUTES IS DISABLED': ('FACE ATTR OFF', 'CFA OFF'),
    SAVE_MESSAGE: ('UNSAVED CHANGES', 'SAVE'),
}


def _fit_label(message, size, available):
    for label in (message, *_SHORT.get(message, ())):
        for pixels in range(size, 7, -1):
            width, height = _measure_text(pixels, label)
            if width + 8 <= available:
                return label, pixels, width, height
    return None


def _draw_text(area, region, warnings, thickness=BORDER_WIDTH, font_size=FONT_SIZE, prefs=None, border_count=0):
    depth = ((prefs.edge_offset + (border_count*thickness + max(0,border_count-1)*prefs.outline_gap if prefs.outline_gap else thickness)) if prefs and border_count else 0)
    top = min(_safe_top(area, region, 0, 0), area.y+area.height-region.y-depth-5)
    bottom = max(5, area.y-region.y+depth+5)
    for item in area.regions:
        if item.alignment == 'BOTTOM' and item.height > 1 and item.type in {'HEADER','TOOL_HEADER'}:
            bottom = max(bottom, item.y+item.height-region.y+5)
    font = 0
    gap = max(3, round(font_size*.25))
    step = font_size+gap
    total = len(warnings)*step
    vertical = prefs.text_vertical if prefs else 'TOP'
    y = top if vertical == 'TOP' else min(top,bottom+total) if vertical == 'BOTTOM' else min(top,(top+bottom+total)/2)
    blf.enable(font, blf.SHADOW)
    try:
        blf.shadow(font, 3, 0, 0, 0, 1)
        blf.shadow_offset(font, 1, -1)
        for _, color, message in warnings:
            horizontal = prefs.text_horizontal if prefs else 'CENTER'
            left, right = _text_bounds(area, region, y, y - step)
            left = max(left, area.x - region.x + depth + 5)
            right = min(right, area.x + area.width - region.x - depth - 5)
            fitted = _fit_label(message, font_size, right - left)
            if fitted:
                message, size, width, height = fitted
                baseline = y - height - 3
                if baseline < bottom:
                    break
                x = left + 4
                if horizontal == 'RIGHT':
                    x = right - width - 4
                elif horizontal == 'CENTER':
                    ideal = area.x - region.x + (area.width - width) / 2
                    x = max(left + 4, min(ideal, right - width - 4))
                if prefs and prefs.text_background and prefs.background_opacity>0:
                    shader=_get_shader(); blend=gpu.state.blend_get(); depth_test=gpu.state.depth_test_get()
                    try:
                        gpu.state.blend_set('ALPHA'); gpu.state.depth_test_set('NONE')
                        shader.bind(); shader.uniform_float('color',(0,0,0,prefs.background_opacity))
                        _background_batch(x - 4, baseline - 3, x + width + 4, y).draw(shader)
                    finally:
                        gpu.state.depth_test_set(depth_test); gpu.state.blend_set(blend)
                blf.size(font,size)
                blf.position(font,round(x),round(baseline),0); blf.color(font,*color); blf.draw(font,message)
            y-=step
    finally:
        blf.disable(font,blf.SHADOW)


_PREFIXES = {'AUTO MERGE IS ENABLED':'automerge','SOFT SELECTION IS ENABLED':'soft_selection','CORRECT FACE ATTRIBUTES IS ENABLED':'correct_face','CORRECT FACE ATTRIBUTES IS DISABLED':'correct_face',SAVE_MESSAGE:'save'}

def _prefix(message):
    return _PREFIXES[message]


def _master_applies(prefs, prefix):
    return prefix != 'save' and prefs.flash_outline and getattr(prefs, prefix + '_follow_flash')


def _interval(prefs, message):
    if not prefs: return None
    prefix=_prefix(message)
    enabled = _master_applies(prefs, prefix) or getattr(prefs, prefix + '_fade')
    if not enabled: return None
    return getattr(prefs, prefix + '_flash_interval') if getattr(prefs, prefix + '_custom_interval') else prefs.flash_interval


def _fade_alpha(now, interval):
    return 0.5 + 0.5 * cos(pi * (now % (2 * interval)) / interval)


def _draw_warning():
    context = bpy.context
    area, region = context.area, context.region
    if (area is None or area.type not in {'VIEW_3D', 'IMAGE_EDITOR'} or region is None
            or context.scene is None or region.width <= 1 or region.height <= 1):
        return
    if area.type == 'IMAGE_EDITOR' and area.ui_type != 'UV':
        return
    prefs = _get_preferences(context)
    if prefs and not (prefs.show_text or prefs.show_outline): return
    warnings = _get_warnings(context, prefs)
    thickness = prefs.outline_width if prefs else BORDER_WIDTH
    borders=[]; labels=[]; now=monotonic()
    for border,color,message in warnings:
        prefix=_prefix(message)
        if not prefs or (prefs.show_outline and getattr(prefs,prefix+'_outline')):
            interval=_interval(prefs,message)
            alpha=(prefs.outline_opacity if prefs else 1)*(1 if interval is None else _fade_alpha(now,interval))
            borders.append(((*border[:3],alpha),color,message))
        if not prefs or (prefs.show_text and getattr(prefs,prefix+'_text')):
            labels.append((border,color,message))
    if borders: _draw_borders(area,region,borders,thickness,prefs)
    labels.sort(key=lambda item: item[2] != SAVE_MESSAGE)
    border_count = 1 if any(item[2] == SAVE_MESSAGE for item in borders) and not (prefs and prefs.outline_gap) else len(borders)
    if labels and region.type=='WINDOW': _draw_text(area,region,labels,thickness,prefs.text_size if prefs else FONT_SIZE,prefs,border_count)


def _redraw_all():
    wm = bpy.context.window_manager
    if wm:
        for window in wm.windows:
            if window.screen:
                for area in window.screen.areas:
                    if area.type in {'VIEW_3D', 'IMAGE_EDITOR'}:
                        area.tag_redraw()


def _subscribe_settings():
    bpy.msgbus.clear_by_owner(_msgbus_owner)
    for prop in ("use_transform_correct_face_attributes", "use_mesh_automerge",
                 "use_proportional_edit", "use_proportional_edit_objects"):
        bpy.msgbus.subscribe_rna(key=(bpy.types.ToolSettings, prop),
                                 owner=_msgbus_owner, args=(), notify=_redraw_all,
                                 options={"PERSISTENT"})


def _enabled(prefs, prefix):
    return getattr(prefs, {'automerge':'automerge_enabled', 'soft_selection':'soft_selection_enabled', 'correct_face':'show_correct_face_attributes', 'save':'show_save_reminder'}[prefix])


def _animation_enabled(prefs):
    return prefs.show_outline and prefs.outline_opacity > 0 and any(
        _enabled(prefs,p) and getattr(prefs,p+'_outline') and
        (_master_applies(prefs, p) or getattr(prefs, p + '_fade'))
        for p in ('automerge','soft_selection','correct_face'))


def _save_visible(prefs):
    return prefs.show_save_reminder and ((prefs.show_text and prefs.save_text) or
        (prefs.show_outline and prefs.save_outline and prefs.outline_opacity > 0))


_previous_due = False


def _flash_tick():
    global _previous_due
    prefs = _get_preferences(bpy.context)
    if not _registered or prefs is None:
        return None
    animate = _animation_enabled(prefs)
    save = _save_visible(prefs)
    if not (animate or save):
        return None
    due = save and _save_due(prefs)
    changed = due != _previous_due
    _previous_due = due
    fast = False
    wm = bpy.context.window_manager
    # A shared reminder border obscures all modeling fades.
    if due and prefs.save_outline and prefs.outline_gap == 0:
        animate = False
    if wm and (animate or changed or (due and prefs.save_fade and prefs.save_outline and prefs.show_outline)):
        for window in wm.windows:
            if not window.screen:
                continue
            for area in window.screen.areas:
                if area.type != 'VIEW_3D' and not (area.type == 'IMAGE_EDITOR' and area.ui_type == 'UV'):
                    continue
                active = False
                if animate:
                    with bpy.context.temp_override(window=window, area=area):
                        active = any(_prefix(msg) != 'save' and getattr(prefs,_prefix(msg)+'_outline') and _interval(prefs,msg) is not None for _,_,msg in _get_warnings(bpy.context,prefs))
                active = active or (due and prefs.show_outline and prefs.save_outline and prefs.save_fade and prefs.outline_opacity > 0)
                if active or changed:
                    area.tag_redraw()
                fast = fast or active
    return 1.0 / 30.0 if fast else 0.25 if animate else 1.0


def _sync_flash_timer():
    if bpy.app.background:
        return
    prefs = _get_preferences(bpy.context)
    running = bpy.app.timers.is_registered(_flash_tick)
    needed = _registered and (prefs is None or _animation_enabled(prefs) or _save_visible(prefs))
    if needed and not running:
        bpy.app.timers.register(_flash_tick, first_interval=0.1, persistent=True)
    elif running and not needed:
        bpy.app.timers.unregister(_flash_tick)
    _redraw_all()


def _clear_resources():
    global _shader
    _border_batch.cache_clear()
    _measure_text.cache_clear()
    _background_batch.cache_clear()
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
        for handlers, callback in ((bpy.app.handlers.save_post, _saved), (bpy.app.handlers.load_post, _reset_save_clock)):
            if callback not in handlers:
                handlers.append(callback)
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
    bpy.msgbus.clear_by_owner(_msgbus_owner)
    for handlers, callback in ((bpy.app.handlers.save_post, _saved), (bpy.app.handlers.load_post, _reset_save_clock)):
        if callback in handlers:
            handlers.remove(callback)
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
