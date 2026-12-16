import bpy, sys, importlib.util, types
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
