"""Run with blender -b --factory-startup --python-exit-code 1 --python tests/runtime_smoke.py."""
import importlib.util
import pathlib
import sys
import bpy

root = pathlib.Path(__file__).resolve().parents[1]
name = "viewport_editing_warning_outline"
spec = importlib.util.spec_from_file_location(name, root / "__init__.py",
    submodule_search_locations=[str(root)])
addon = importlib.util.module_from_spec(spec)
sys.modules[name] = addon
spec.loader.exec_module(addon)

for cycle in range(3):
    addon.register()
    try:
        assert addon._registered
        addon.register()
        settings = bpy.context.scene.tool_settings
        for mode in ("OBJECT", "EDIT_MESH"):
            bpy.ops.object.mode_set(mode="EDIT" if mode == "EDIT_MESH" else "OBJECT")
            assert bpy.context.mode == mode
            for auto in (False, True):
                for soft in (False, True):
                    settings.use_mesh_automerge = auto
                    settings.use_proportional_edit = soft
                    settings.use_proportional_edit_objects = soft
                    expected = (auto and mode == "EDIT_MESH", soft)
                    assert addon._warning_flags(settings, mode) == expected
                    warnings = addon._get_warnings(bpy.context, None)
                    assert len(warnings) == sum(expected)
                    assert [w[2] for w in warnings] == [
                        label for enabled, label in zip(expected,
                        ("AUTO MERGE IS ENABLED", "SOFT SELECTION IS ENABLED")) if enabled]
        bpy.ops.object.mode_set(mode="OBJECT")
        assert addon._warning_flags(settings, "SCULPT") == (False, False)
    finally:
        addon.unregister()
    assert not addon._registered
    assert not addon._handles
    assert addon._shader is None
    assert addon._border_batch.cache_info().currsize == 0
    addon.unregister()
print("PASS: Blender", bpy.app.version_string, "runtime smoke tests")
