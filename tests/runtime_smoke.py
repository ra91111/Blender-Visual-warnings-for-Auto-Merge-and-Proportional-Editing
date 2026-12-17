import bpy, sys, importlib.util, types
if not bpy.app.background: raise RuntimeError('Run in a disposable background session')
spec=importlib.util.spec_from_file_location('viewport_editing_warning_outline',str(__import__('pathlib').Path(__file__).resolve().parents[1] / '__init__.py'),submodule_search_locations=[str(__import__('pathlib').Path(__file__).resolve().parents[1])]); m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)
for i in range(3):
 m.register(); m.register(); p=bpy.context.preferences.addons.get(spec.name)
 if p is None: p=bpy.context.preferences.addons.new(); p.module=spec.name
 p=p.preferences; assert p is not None
 assert not p.show_save_reminder
 bpy.ops.object.mode_set(mode='EDIT'); s=bpy.context.scene.tool_settings
 for a in (False,True):
  for b in (False,True):
   for c in (False,True):
    for inv in (False,True):
     s.use_mesh_automerge=a; s.use_proportional_edit=b; s.use_transform_correct_face_attributes=c; p.correct_face_invert=inv
     labels=[w[2] for w in m._get_warnings(bpy.context,p)]
     assert len(labels)==a+b+(c!=inv),labels
     if c!=inv: assert labels[-1]=='CORRECT FACE ATTRIBUTES IS '+('DISABLED' if inv else 'ENABLED')
     uv=types.SimpleNamespace(scene=bpy.context.scene,mode='EDIT_MESH',area=types.SimpleNamespace(type='IMAGE_EDITOR'))
     assert len(m._get_warnings(uv,p))==b
 bpy.ops.object.mode_set(mode='OBJECT'); p.correct_face_invert=True; assert not any('CORRECT FACE' in w[2] for w in m._get_warnings(bpy.context,p)); p.correct_face_invert=False
 m.unregister(); m.unregister(); assert not m._registered and not m._handles and m._shader is None
print('PASS: 48 edit-mode combinations, 48 UV checks, 3 lifecycle cycles, object mode exclusion')

# Exercise the actual border ordering code without a graphics context.
from unittest.mock import Mock, patch


def check_outline_priority():
    region = types.SimpleNamespace(x=0, y=0, width=800, height=600)
    prefs = types.SimpleNamespace(edge_offset=0, outline_gap=0, outline_style='FULL')
    auto = ((1, 0, 0, 1), None, 'AUTO MERGE IS ENABLED')
    green = ((0, 1, 0, 1), None, 'PROPORTIONAL EDITING IS ENABLED')
    yellow = ((1, 1, 0, 1), None, 'CORRECT FACE ATTRIBUTES IS ENABLED')
    save = ((0, 0.6, 0.7, 0.3), None, m.SAVE_MESSAGE)
    shader = Mock()
    draws = []

    def batch(*args):
        inset = args[6]
        return types.SimpleNamespace(
            draw=lambda shader: draws.append((inset, shader.uniform_float.call_args.args[1]))
        )

    def render(*warnings):
        draws.clear()
        m._draw_borders(region, region, warnings, 3, prefs)
        return draws.copy()

    with patch.object(m, 'gpu', Mock()), patch.object(m, '_border_batch', batch), \
            patch.object(m, '_get_shader', return_value=shader):
        assert render(auto, green, yellow)[-1] == (0, auto[0])
        assert render(auto, save, green, yellow) == [(0, save[0])]
        transparent = ((*save[0][:3], 0), None, m.SAVE_MESSAGE)
        assert render(transparent, auto) == []
        prefs.outline_gap = 2
        assert render(auto, green, save) == [(0, save[0]), (5, green[0]), (10, auto[0])]


check_outline_priority()
print('PASS: Auto Merge priority, save reminder fade and separated borders')

def check_maintenance():
    import tempfile
    from pathlib import Path
    import blf

    m.register()
    prefs = bpy.context.preferences.addons[spec.name].preferences
    ns = types.SimpleNamespace
    sidebar = ns(x=250, y=0, width=250, height=500, alignment='RIGHT', type='UI')
    area = ns(x=0, y=0, width=500, height=500, regions=[sidebar],
              spaces=ns(active=ns(show_region_ui=True)))
    region = ns(x=0, y=0, width=500, height=500)
    message = 'CORRECT FACE ATTRIBUTES IS DISABLED'
    with patch.object(blf, 'draw') as draw, patch.object(blf, 'position') as pos:
        for width in (500, 120):
            region.width = area.width = width
            for vertical in ('TOP', 'CENTER', 'BOTTOM'):
                for horizontal in ('LEFT', 'CENTER', 'RIGHT'):
                    prefs.text_vertical = vertical
                    prefs.text_horizontal = horizontal
                    draw.reset_mock()
                    m._draw_text(area, region, [(None, (1, 1, 1, 1), message)], prefs=prefs)
                    draw.assert_called_once()
                    label = draw.call_args.args[1]
                    x = pos.call_args.args[1]
                    assert label.endswith(('OFF', 'DISABLED'))
                    assert 0 <= x and x + blf.dimensions(0, label)[0] <= min(width, 250)

    prefs.flash_outline = True
    auto = 'AUTO MERGE IS ENABLED'
    assert m._interval(prefs, auto) == prefs.flash_interval
    prefs.automerge_follow_flash = False
    assert m._interval(prefs, auto) is None
    prefs.automerge_fade = True
    prefs.automerge_custom_interval = True
    prefs.automerge_flash_interval = 2
    assert m._interval(prefs, auto) == 2

    prefs.show_save_reminder = True
    prefs.save_fade = False
    with patch.object(m, '_save_due', return_value=True):
        assert m._flash_tick() == 1.0
        prefs.save_fade = True
        assert m._flash_tick() == 1 / 30
    with tempfile.TemporaryDirectory() as folder:
        bpy.app.handlers.save_post.append(m._saved)
        try:
            path = Path(folder)
            m._last_save = 0
            bpy.ops.wm.save_as_mainfile(filepath=str(path / 'main.blend'))
            assert m._last_save > 0
            before = m._last_save
            bpy.ops.wm.save_as_mainfile(filepath=str(path / 'copy.blend'), copy=True)
            assert m._last_save == before
        finally:
            bpy.app.handlers.save_post.remove(m._saved)
    m.unregister()


check_maintenance()
print('PASS: layout, independent fading, reminder redraws and Save As Copy')
