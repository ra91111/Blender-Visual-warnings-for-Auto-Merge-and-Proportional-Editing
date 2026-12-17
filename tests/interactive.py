"""Run in a disposable Blender UI session with the extension installed."""
import bpy
import sys
import os
if os.environ.get("VIEWPORT_WARNING_TEST") != "1":
    raise RuntimeError("Only run in a disposable test session")

module = next(m for name, m in sys.modules.copy().items()
              if name.endswith('.viewport_editing_warning_outline'))
assert not bpy.app.background
prefs = module._get_preferences(bpy.context)
assert prefs and module._handles
assert module._saved in bpy.app.handlers.save_post
prefs.text_background = True
prefs.flash_outline = True
assert bpy.app.timers.is_registered(module._flash_tick)
bpy.ops.object.mode_set(mode='EDIT')
settings = bpy.context.scene.tool_settings
settings.use_mesh_automerge = True
settings.use_proportional_edit = True
settings.use_transform_correct_face_attributes = True
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
for kind in ('VIEW_3D', 'IMAGE_EDITOR'):
    area.type = kind
    if kind == 'IMAGE_EDITOR':
        area.ui_type = 'UV'
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        assert len(module._get_warnings(bpy.context, prefs)) == (3 if kind == 'VIEW_3D' else 1)
        module._background_batch.cache_clear()
        bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=2)
        assert module._background_batch.cache_info().currsize
module.unregister()
assert not module._handles and not bpy.app.timers.is_registered(module._flash_tick)
assert module._saved not in bpy.app.handlers.save_post
module.register()
print('PASS: interactive draw, UV, timers and handlers')
bpy.context.preferences.view.use_save_prompt = False


def finish():
    bpy.ops.wm.quit_blender()
    return None


bpy.app.timers.register(finish, first_interval=0.5)
