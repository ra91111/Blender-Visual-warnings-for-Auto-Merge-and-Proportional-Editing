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
