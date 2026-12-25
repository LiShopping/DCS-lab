"""Sample the virtual camera against public bounds without saving Blender files."""

from pathlib import Path
import sys

import bpy
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from route import COUNT, CUT, STOPS, opened, pose  # noqa: E402

root = here.parents[2] / "scratch/v22"
assert bpy.app.background
assert STOPS == [0, 74, 168, 296, 326, 390, 480]
assert CUT == 232 and COUNT == 481


def bounds():
    boxes = {}
    for item in bpy.context.evaluated_depsgraph_get().object_instances:
        obj = item.object
        if obj.type not in {"MESH", "FONT", "CURVE"}:
            continue
        owner = item.parent if item.is_instance else obj
        while owner.parent and not owner.get("ID"):
            owner = owner.parent
        key = owner.get("ID", obj.name)
        if key.startswith(("动态标注", "标尺 ·", "标高 ·", "1 m 网格")):
            continue
        # Closed door leaves move out of the way in the entry sequence.
        if key.startswith(
            (
                "双门 · 竖边",
                "双门 · 横框",
                "双门 · 透明扇芯",
                "双门 · 把手座",
                "双门 · 黑色长拉手",
            )
        ):
            continue
        mat = np.asarray(item.matrix_world)
        xyz = np.asarray(obj.bound_box) @ mat[:3, :3].T + mat[:3, 3]
        lo, hi = boxes.get(key, (np.inf, -np.inf))
        boxes[key] = np.minimum(lo, xyz.min(0)), np.maximum(hi, xyz.max(0))
    assert "P" in boxes and "E06" in boxes
    return np.array(list(boxes.values())).transpose(1, 0, 2)


def check(file, start, end):
    bpy.ops.wm.open_mainfile(
        filepath=str(root / file), load_ui=False, use_scripts=False
    )
    assert not any(lib.is_missing for lib in bpy.data.libraries)
    lo, hi = bounds()
    t = np.arange(start * 10, end * 10 + 1) / 10
    xyz = np.array([pose(i)[:3] for i in t])
    if start == 0:
        crossing = [(i, x, z) for i, (x, y, z) in zip(t, xyz) if -0.15 < y < 1.03]
        assert crossing and all(
            opened(i) == 1 and 0.55 < x < 2.10 and z < 2.15 for i, x, z in crossing
        )
        print("PASS north entrance open at crossing")
    delta = np.maximum(0, np.maximum(lo - xyz[:, None], xyz[:, None] - hi))
    assert np.linalg.norm(delta, axis=2).min() > 0.05
    print("PASS", file, "camera centre outside static bounds,", len(t), "samples")


check("blender/master.blend", 0, CUT - 0.5)
check("docs/issue-2-v22/layout.blend", CUT - 0.5, COUNT - 1)
