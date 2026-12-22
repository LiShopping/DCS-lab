"""Run from Blender in background mode. Reads the public scene without saving it."""
from itertools import combinations
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[1] / "blender"
LAYERS = {"01 · 规划展示": "E02A", "02 · 空架对照": "E02"}
DESK = {"E09", "E10", "E11", "E12"}
SHARED = {"E03", "A01", "E04", "E05", "BENCH", "P", "E06"} | DESK
EPS = 0.0001


def check_links():
    data = bpy.data
    master = ROOT / "master.blend"
    assert Path(data.filepath).resolve() == master, "Open blender/master.blend"
    assert not bpy.app.autoexec_fail
    assert not data.texts and not data.movieclips and not data.sounds
    assert not any(i.packed_file or i.filepath for i in data.images)
    assert not any(obj.is_missing for obj in data.objects)
    assert not any(obj.get("ID") in {"E01", "E02B", "BENCH_B"} for obj in data.objects)
    files = {master}
    for lib in data.libraries:
        assert lib.filepath.startswith("//") and not lib.is_missing, lib.name
        path = Path(bpy.path.abspath(lib.filepath)).resolve()
        assert path.is_relative_to(ROOT) and path.is_file(), lib.name
        assert path.stem not in {"E01", "E02B"}, lib.name
        files.add(path)
    expected = set(ROOT.rglob("*.blend"))
    assert files == expected, ("Check scene dependencies", files ^ expected)
    print("PASS", len(files), "Blender files, relative paths, no missing objects")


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


def check_layout(layer):
    bpy.context.window.view_layer = layer
    layer.update()
    boxes = world_boxes()
    placed = {key for key in boxes if not key.startswith("AUX:")}
    assert placed == SHARED | {LAYERS[layer.name]}, (layer.name, placed)
    objs = bpy.data.objects
    floor = np.asarray(objs["地坪 · 室内边界"].dimensions[:2])
    p, q = boxes["P"]
    assert (q - p)[1] > (q - p)[0]
    assert abs((q[1] + p[1]) / 2 - objs["通道 · 盖板"].location.y) < EPS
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
    print("PASS", layer.name, "visible groups, alignment, supports, bounds")


if __name__ == "__main__":
    scene = bpy.context.scene
    assert bpy.app.background and set(scene.view_layers.keys()) == set(LAYERS)
    check_links()
    for view_layer in scene.view_layers:
        check_layout(view_layer)
