"""Build an editable layout review copy from the public v06 scene (Blender 4.5)."""
import argparse
from itertools import combinations
from math import pi
from pathlib import Path
import runpy
import shutil
import sys
import tempfile

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "blender"
CHECK = runpy.run_path(str(ROOT / "scripts/check_scene.py"))
VIEW = "01 · 排布复核（示意）"
# Illustrative grid in metres, +X west and +Y south. No surveyed coordinates.
DESK = (7.25, 9.25, 0)
V06_TABLE = (5.0, 1.4, 0.65)  # local length, width and height in metres


def assemble(table, rack_height):
    scene = bpy.context.scene
    layer = scene.view_layers["02 · 空架对照"]
    bpy.context.window.view_layer = layer
    scene.view_layers.remove(scene.view_layers["01 · 规划展示"])
    layer.name = VIEW
    layer.use = True
    layer.update()
    roots = {o["ID"]: o for o in scene.objects if o.get("ID")}
    # Keep the old planning asset recoverable, excluded from this view.
    planning = roots["E02A"].users_collection[0]
    planning.hide_viewport = planning.hide_render = True
    planning.name = "30 · v06 规划参考（不参与本次排布）"

    def place(key, xyz, yaw=90):
        obj = roots[key]
        obj.matrix_world = Matrix.Translation(xyz) @ Matrix.Rotation(yaw*pi/180, 4, 'Z')
        layer.update()
        assert (obj.matrix_world.translation - Vector(xyz)).length < 1e-5, key

    # Parents first. E06 is a single rigid assembly with an off-centre pivot.
    place("P", (4.75, 6.75, 0))
    place("E06", (6.75, 2.75, 0))
    place("E02", (2.75, 4.00, 0))
    place("E03", (1.50, 11.75, 0), 180)
    place("A01", (2.75, 11.75, 0), 180)
    place("E05", (4.50, 11.00, 0), 180)
    place("E04", (3.00, 10.50, 0), 180)

    # Scale furniture only. All desktop instruments retain the original scale.
    place("BENCH", DESK)
    desk = roots["BENCH"]
    top = table[2]
    ratio = np.divide(table, V06_TABLE)
    furniture = [o for o in desk.children if o.name.startswith("展桌")]
    assert len(furniture) == 112
    for part in furniture:
        assert part.matrix_parent_inverse.is_identity
        part.matrix_basis = Matrix.Diagonal((*ratio, 1.0)) @ part.matrix_basis
    layer.update()
    place("E09", (7.65, 7.00, top))
    place("E10", (7.60, 7.50, top))
    place("E11", (7.45, DESK[1], top))
    place("E12", (7.80, 11.55, top))
    desk["说明"] = "双桌等分仅供示意。请核实实际接缝与机脚。"

    # Keep the existing workstations and show two extra display placeholders.
    screens = [o for o in desk.children if o.name.startswith("显示屏")]
    north = [o for o in screens if o.location.x < 0]
    south = [o for o in screens if o.location.x > 0]
    assert len(north) == len(south) == 5

    def shift(parts, along, across):
        for part in parts:
            part.location += Vector((along, across, top - 0.65))

    for offset, inset in [(-0.15, 0), (-0.70, -0.30)]:
        for source in south:
            copy = source.copy()
            source.users_collection[0].objects.link(copy)
            shift([copy], offset, inset)
    shift(north, 0.05, -0.50)
    shift(south, 0.40, 0)
    shift([o for o in desk.children if o.name.startswith("键盘")], 0.30, 0)

    # A raised rail on the empty frame, distinct from the proposed equipment.
    rack = roots["E02"]
    rails = [o for o in rack.children if o.location.z > 2.38]
    upright = next(o for o in rack.children if o.name.startswith("空架 · 立柱"))
    for rail in rails:
        if rail.name.startswith(("空架 · 长梁", "空架 · 横梁")):
            part = rail.copy()
            rail.users_collection[0].objects.link(part)
            part.location.z += 0.25
    for x in (-1.475, -0.50, 0.50, 1.475):
        for y in (-0.775, 0.775):
            post = upright.copy()
            upright.users_collection[0].objects.link(post)
            post.location = (x, y, 2.625)
            post.dimensions = (0.05, 0.05, 0.25)

    # Preserve the public overall height unless a local working height was supplied.
    layer.update()
    for part in rack.children:
        part.matrix_basis = Matrix.Diagonal((1, 1, rack_height / 2.75, 1)) @ part.matrix_basis

    auxiliary = bpy.data.collections.new("41 · 柱旁小台和推车（示意）")
    scene.collection.children.link(auxiliary)
    add_table(auxiliary, "SIDE", "柱南小台", (4.50, 8.00, 0), 1.50, 0.90)
    add_table(auxiliary, "CART", "桌端推车", (7.50, 12.25, 0), 0.80, 0.50)
    scene["方位"] = "上南下北、左东右西。示意比例，排布待复核。"
    layer.update()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                region = area.spaces.active.region_3d
                region.view_perspective = 'ORTHO'
                region.view_rotation = (1, 0, 0, 0)
                region.view_location = (5, 6.5, 0)
                region.view_distance = 15.0


def add_table(collection, key, label, origin, width, depth):
    parent = bpy.data.objects.new(label, None)
    collection.objects.link(parent)
    parent.location = origin
    parent["ID"] = key
    parent.empty_display_size = 0.1

    def box(name, center, dims):
        bpy.ops.mesh.primitive_cube_add(size=1)
        obj = bpy.context.object
        for existing in list(obj.users_collection):
            existing.objects.unlink(obj)
        collection.objects.link(obj)
        obj.parent = parent
        obj.name = label + " · " + name
        obj.location = center
        obj.dimensions = dims
        bevel = obj.modifiers.new("圆角", 'BEVEL')
        bevel.width = 0.02
        bevel.segments = 2

    for z in (0.16, 0.78):
        box("台板", (0, 0, z), (width, depth, 0.04))
    for i in (-1, 1):
        for j in (-1, 1):
            box("立腿", (i*(width/2-0.04), j*(depth/2-0.04), 0.38), (0.04, 0.04, 0.76))
    bpy.ops.object.select_all(action='DESELECT')

def verify(folder, reference, table, rack_height):
    """Reopen the generated file and check evaluated meshes, not just origins."""
    bpy.ops.wm.open_mainfile(filepath=str(folder / "master.blend"), load_ui=False,
                             use_scripts=False)
    assert list(bpy.context.scene.view_layers.keys()) == [VIEW]
    bpy.context.view_layer.update()
    libraries = set()
    for lib in bpy.data.libraries:
        assert lib.filepath.startswith("//") and not lib.is_missing
        path = Path(bpy.path.abspath(lib.filepath)).resolve()
        assert path.is_relative_to(folder) and path.is_file()
        libraries.add(path)
    assert len(libraries) == 13 and not any(o.is_missing for o in bpy.data.objects)
    boxes = CHECK["world_boxes"]()
    groups = {key for key in boxes if not key.startswith("AUX:")}
    assert groups == CHECK["SHARED"] | {"E02", "CART", "SIDE"}
    a, b = boxes["BENCH"]
    assert np.allclose(b - a, (table[1], table[0], table[2]), atol=0.0001)
    assert abs(boxes["E02"][1][2] - rack_height) < 0.0001
    for key, (lo, hi) in boxes.items():
        assert np.all(lo >= -0.0001) and np.all(hi <= (10.001, 13.001, 3.001)), key
        if key in CHECK["DESK"] or key.startswith("AUX:"):
            a, b = boxes["BENCH"]
            assert np.all(lo[:2] >= a[:2]) and np.all(hi[:2] <= b[:2]), key
            assert lo[2] >= b[2] - 0.0001, key
            if key in CHECK["DESK"]:
                assert abs(lo[2] - b[2]) < 0.0001
        else:
            assert abs(lo[2]) < 0.0001
        if key in CHECK["SHARED"] - {"BENCH"}:
            old_lo, old_hi = reference[key]
            assert np.allclose(sorted(hi-lo), sorted(old_hi-old_lo), atol=0.0001), key
    for i, j in combinations(boxes, 2):
        if i.startswith("AUX:") and j.startswith("AUX:"):
            continue
        a, b = boxes[i]
        c, d = boxes[j]
        assert not np.all(np.minimum(b, d) - np.maximum(a, c) > 0.0001), (i, j)
    print("PASS reopened review copy, links, dimensions, supports and bounds")
    for key in sorted(groups):
        lo, hi = boxes[key]
        print(key, "model XYZ extent (mm)", *np.rint((hi-lo)*1000).astype(int))


def main():
    assert bpy.app.background and Path(bpy.data.filepath).resolve() == SOURCE / "master.blend"
    runpy.run_path(str(ROOT / "scripts/check_scene.py"), run_name="__main__")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--table-mm", nargs=3, type=float, metavar=("L", "W", "H"))
    parser.add_argument("--rack-mm", type=float, default=2500)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    table = np.divide(args.table_mm, 1000.0) if args.table_mm else V06_TABLE
    rack_height = args.rack_mm / 1000.0
    if not all(np.isfinite(v) and v > 0 for v in (*table, rack_height)):
        parser.error("Dimensions must be positive finite values")
    reference = CHECK["world_boxes"]()
    scratch = ROOT / "scratch"
    scratch.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix="layout-", dir=scratch)).resolve()
    for src in SOURCE.rglob("*.blend"):
        dest = folder / src.relative_to(SOURCE)
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(src, dest)
    target = folder / "master.blend"
    bpy.ops.wm.open_mainfile(filepath=str(target), load_ui=False, use_scripts=False)
    assemble(table, rack_height)
    bpy.context.preferences.filepaths.save_version = 0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True)
    verify(folder, reference, table, rack_height)
    print("READY", target)


if __name__ == "__main__":
    main()
