"""Read-only Blender background check for the E16 asset and its three shots."""
from pathlib import Path

import bpy
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1] / "blender"
SHOTS = [
    ("E01", "L", "standalone/E01_96XL.blend"),
    ("E02A", "R", "equipment/E02A.blend"),
    ("E05", "L", "equipment/E05.blend"),
]


def open_asset(path):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / path), use_scripts=False, load_ui=False)
    data = bpy.data
    assert not (data.texts or data.movieclips or data.sounds or bpy.app.autoexec_fail)
    assert not any(obj.is_missing for obj in data.objects)
    assert not data.collections["E16_MOBILE"].library
    assert sum(o.type == "MESH" for o in data.collections["E16_MOBILE"].all_objects) == 406
    images = [im for im in data.images if im.packed_file or im.filepath]
    assert len(images) == 1
    badge = images[0]
    assert badge.name == "E16-badge.png" and badge.packed_file and badge.filepath.startswith("//")
    assert tuple(badge.size) == (1024, 576)
    return bytes(badge.packed_file.data)


def screen_distance(source, library, tip):
    graph = bpy.context.evaluated_depsgraph_get()
    for item in graph.object_instances:
        obj = item.object
        if item.is_instance and obj.name == source and obj.library == library:
            mesh = obj.data
            surface = BVHTree.FromPolygons(
                [item.matrix_world @ v.co for v in mesh.vertices],
                [tuple(face.vertices) for face in mesh.polygons],
            )
            return surface.find_nearest(tip)[-1]
    raise AssertionError(f"Missing panel mesh: {source}")


def check():
    assert bpy.app.background
    logo = open_asset("standalone/E16.blend")
    assert not bpy.data.libraries and not bpy.data.actions
    assert len(bpy.context.scene.collection.children) == 1
    print("PASS E16 standalone, editable robot and embedded badge")

    assert open_asset("E16-panels.blend") == logo
    scene = bpy.context.scene
    assert (scene.frame_start, scene.frame_end, scene.render.fps, scene.render.fps_base) == (1, 288, 24, 1)
    assert len(bpy.data.libraries) == len(SHOTS)
    objects = bpy.data.objects
    for i, (tag, side, path) in enumerate(SHOTS):
        prefix = tag + " | "
        library = objects[prefix + "Equipment · linked"].instance_collection.library
        assert library.filepath.startswith("//") and not library.is_missing
        assert Path(bpy.path.abspath(library.filepath)).resolve() == ROOT / path
        for offset in (1, 61, 96):
            scene.frame_set(96 * i + offset)
            pulse = objects[prefix + "Light · centre"]
            if offset != 61:
                assert scene.camera.name.startswith(prefix + "A") and pulse.scale.x < .001
                continue
            assert scene.camera.name.startswith(prefix + "B") and pulse.scale.x > .96
            tip = objects[f"06.{side} | INDEX TIP · target"].matrix_world.translation
            hover = objects[prefix + "HOVER · +5 mm"].matrix_world.translation
            assert (tip - hover).length < .00001, tag
            panel = objects[prefix + "SURFACE · panel aim"]["source"]
            gap = screen_distance(panel, library, tip)
            assert abs(gap - .005) < .00001, (tag, gap)
            print(f"PASS {tag} frame {scene.frame_current}, {side} index to screen {gap * 1000:.2f} mm")


if __name__ == "__main__":
    check()
