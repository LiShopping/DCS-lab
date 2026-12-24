"""Run from Blender in background mode. Reads the public scene without saving it."""
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "blender"
VIEW = "01 · T7 试摆"
DESK = {"E09", "E10", "E11", "E12"}
STANDALONE = {
    "E01_96XL.blend": "E01_96XL_PROXY",
    "E02B_Huisheng.blend": "E02B_HUISHENG_STATION",
    "E14_G99.blend": "E14_DNBSEQ_G99",
    "E15_E25.blend": "E15_DNBSEQ_E25",
    "E16.blend": "E16_MOBILE",
}
# v1.0 inherits the v1 grid. T7 takes the original rack's pose.
# Root X, Y and heading in degrees.
# Some origins, including T20's, are offset from their geometry centres.
POSES = {
    "E13": (2.75, 4.00, 90), "E06": (6.75, 2.75, 90),
    "P": (4.75, 6.75, 90), "SIDE": (4.50, 8.00, 0),
    "E03": (1.50, 11.75, 180), "A01": (2.75, 11.75, 180),
    "E04": (3.00, 10.50, 180), "E05": (4.50, 11.00, 180),
    "BENCH": (7.25, 9.25, 90), "E09": (7.65, 7.00, 90), "E10": (7.60, 7.50, 90),
    "E11": (7.45, 9.25, 90), "E12": (7.80, 11.55, 90),
}
EPS = 0.0001


def check_links():
    data = bpy.data
    master = ROOT / "master.blend"
    assert Path(data.filepath).resolve() == master, "Open blender/master.blend"
    assert not bpy.app.autoexec_fail
    assert not data.texts and not data.movieclips and not data.sounds
    assert not any(i.packed_file or i.filepath for i in data.images)
    assert not any(obj.is_missing for obj in data.objects)
    excluded = {name.split("_")[0] for name in STANDALONE} | {"BENCH_B", "CART"}
    assert not any(obj.get("ID") in excluded for obj in data.objects)
    assert not any(name in data.collections for name in STANDALONE.values())
    files = {master}
    for lib in data.libraries:
        assert lib.filepath.startswith("//") and not lib.is_missing, lib.name
        path = Path(bpy.path.abspath(lib.filepath)).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(), lib.name
        assert path.stem not in excluded and not path.is_relative_to(ROOT / "standalone"), lib.name
        files.add(path)
    independent = {ROOT / "standalone" / name for name in STANDALONE}
    demo = ROOT / "E16-panels.blend"
    assert demo.is_file() and demo not in files, "Expected separate E16 demo"
    expected = set(ROOT.rglob("*.blend")) - independent - {demo}
    assert len(files) == 15 and files == expected, ("Check scene dependencies", files ^ expected)
    # Inspect the file catalogues only. Do not append anything to the assembly.
    for path in sorted(independent):
        assert path.is_file(), ("Missing standalone model", path.name)
        with data.libraries.load(str(path), link=False) as (source, _):
            assert STANDALONE[path.name] in source.collections, path.name
    with data.libraries.load(str(demo), link=False) as (source, _):
        assert "E16_MOBILE" in source.collections and source.scenes and source.actions
    print("PASS", len(files), "scene files,", len(independent), "standalone models, one separate demo, relative links intact")


def world_boxes():
    """Accumulate evaluated geometry by equipment root, including nested instances."""
    boxes = {}
    graph = bpy.context.evaluated_depsgraph_get()
    for item in graph.object_instances:
        obj = item.object
        if obj.type != "MESH" or obj.name == "阴影底面":
            continue
        root = item.parent if item.is_instance else obj
        while root.parent and not root.get("ID"):
            root = root.parent
        key = root.get("ID")
        if not key and root.name.startswith("建筑"):
            continue
        assert key, obj.name
        if key == "BENCH" and not obj.name.startswith("展桌"):
            key = "AUX:" + obj.name
        m = np.asarray(item.matrix_world, dtype=np.float64)
        raw = np.empty(len(obj.data.vertices) * 3, dtype=np.float32)
        obj.data.vertices.foreach_get("co", raw)
        xyz = np.einsum("ij,nj->ni", m[:3, :3], raw.reshape(-1, 3)) + m[:3, 3]
        assert np.isfinite(xyz).all(), obj.name
        lo, hi = xyz.min(0), xyz.max(0)
        if key in boxes:
            low, high = boxes[key]
            lo, hi = np.minimum(lo, low), np.maximum(hi, high)
        boxes[key] = lo, hi
    return boxes


def check_current_scene():
    scene = bpy.context.scene
    assert scene.get("版本") == "v1.0" and list(scene.view_layers.keys()) == [VIEW], "Expected v1.0"
    layer = bpy.context.view_layer
    assert layer.name == VIEW and layer.use
    layer.update()
    roots = {o["ID"]: o for o in scene.objects if o.get("ID")}
    for key in ("E02", "E02A"):
        hidden = roots[key]
        assert hidden.name not in layer.objects, key
        assert all(c.hide_render and c.hide_viewport for c in hidden.users_collection), key
    t7 = roots["E13"]
    assert t7.instance_type == "COLLECTION" and t7.instance_collection.name == "E13_DNBSEQ_T7"
    assert Path(bpy.path.abspath(t7.instance_collection.library.filepath)).resolve() == ROOT / "equipment" / "E13.blend"
    assert np.allclose(t7.matrix_world.to_scale(), (1, 1, 1), atol=EPS, rtol=0)
    assert not t7.hide_get() and all(not c.hide_render for c in t7.users_collection)
    for key, (x, y, yaw) in POSES.items():
        obj = roots[key]
        assert obj.name in layer.objects and not obj.hide_render, key
        matrix = obj.matrix_world
        assert np.allclose(matrix.translation[:2], (x, y), atol=EPS, rtol=0), key
        angle = np.degrees(matrix.to_euler().z)
        assert abs((angle - yaw + 180) % 360 - 180) < .01, key
    assert all(roots[k].parent == roots["BENCH"] for k in DESK)
    assert roots["A01"].parent == roots["E03"] and roots["E04"].parent == roots["E05"]
    print("PASS", VIEW, "v1.0 poses and parents, T7 visible, side table retained, cart absent, rack and E02A hidden")


def check_layout():
    boxes = world_boxes()
    placed = {key for key in boxes if not key.startswith("AUX:")}
    assert placed == set(POSES), ("Unexpected or missing groups", placed ^ set(POSES))
    assert sum(k.startswith("AUX:显示屏 · 深色面板") for k in boxes) == 4
    # World extents after the quarter-turn. Check the evaluated instance, including feet.
    low, high = boxes["E13"]
    assert np.allclose(high - low, (.903, 1.656, 1.815), atol=EPS, rtol=0), "T7 extents"
    assert np.allclose((low + high)[:2] / 2, POSES["E13"][:2], atol=EPS, rtol=0), "T7 center"
    objs = bpy.data.objects
    floor = np.asarray(objs["地坪 · 室内边界"].dimensions[:2])
    p, q = boxes["P"]
    assert (q - p)[1] > (q - p)[0]
    assert np.allclose((p + q)[:2] / 2, POSES["P"][:2], atol=EPS, rtol=0)
    mat, door = objs["蓝色地垫"], objs["双门 · 门槛"]
    assert abs(mat.location.x - door.location.x - door.dimensions.x / 4) < EPS
    assert mat.dimensions.x <= door.dimensions.x / 2 + EPS
    desk_low, desk_high = boxes["BENCH"]
    for key, (lo, hi) in boxes.items():
        assert (lo[:2] > 0).all() and (hi[:2] < floor).all(), key
        if key in DESK or key.startswith("AUX:"):
            assert (lo[:2] >= desk_low[:2] - EPS).all(), key
            assert (hi[:2] <= desk_high[:2] + EPS).all(), key
            assert lo[2] >= desk_high[2] - EPS, key
            if key in DESK:
                assert abs(lo[2] - desk_high[2]) < EPS, key
        else:
            assert abs(lo[2]) < EPS, key
    for i, j in combinations(boxes, 2):
        if i.startswith("AUX:") and j.startswith("AUX:"):
            continue
        a, b = boxes[i]
        c, d = boxes[j]
        overlap = np.minimum(b, d) - np.maximum(a, c)
        assert not (overlap > EPS).all(), ("Overlapping bounds", i, j, overlap)
    print("PASS", "visible groups, four displays, right entrance mat, supports and bounds")


if __name__ == "__main__":
    assert bpy.app.background
    check_links()
    check_current_scene()
    check_layout()
