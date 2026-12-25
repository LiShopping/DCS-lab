"""Render the entry and planning sequence from the pinned public scenes in README.md."""

from pathlib import Path
from math import radians, sin, cos, tan
import json
import sys
import bpy as b
from mathutils import Matrix, Vector

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
from route import pose, smooth, COUNT, CUT, opened, edge as boundary  # noqa: E402
from led import substrate  # noqa: E402

if not b.app.background:
    raise RuntimeError("Run in Blender background mode")
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
if not args or args[0] not in ("approach", "upgrade"):
    raise ValueError("Expected -- approach or -- upgrade")
mode = args[0]
root = here.parents[2]
base = root / "scratch/v22"
files = [base / "blender/master.blend", base / "docs/issue-2-v22/layout.blend"]
for file in files:
    if not file.is_file():
        raise FileNotFoundError("Prepare scratch/v22 as described in README.md")
out = root / "renders/renewal-v02"
dst = out / "frames"
dst.mkdir(parents=True, exist_ok=True)
times = range(CUT) if mode == "approach" else range(CUT, COUNT)
meta_file = out / (mode + ".json")
if meta_file.exists() or any((dst / f"f{i:03}.jpg").exists() for i in times):
    raise FileExistsError(f"Existing {mode} output. Use a clean checkout.")


def entrance():
    # All edits are transient. Work on local copies of both door leaves.
    arch = b.data.objects["建筑 · GlassRoom"]
    group = b.data.collections.new("North entrance")
    hinges = []
    for o in list(arch.instance_collection.all_objects):
        if any(col.hide_render for col in o.users_collection):
            continue
        if o.name.startswith(
            (
                "双门 · 竖边",
                "双门 · 横框",
                "双门 · 透明扇芯",
                "双门 · 把手座",
                "双门 · 黑色长拉手",
            )
        ):
            copy = o.copy()
            copy.animation_data_clear()
            group.objects.link(copy)
            mat = o.matrix_world.copy()
            cx = sum((mat @ Vector(v)).x for v in o.bound_box) / 8
            pivot, sign = (0.356, 1) if cx < 1.3 else (2.244, -1)
            hinges.append((copy, mat, pivot, sign))
        else:
            group.objects.link(o)
    assert len(hinges) == 22, len(hinges)
    arch.instance_collection = group

    def swing(t):
        for ob, mat, x, sign in hinges:
            ob.matrix_world = (
                Matrix.Translation((x, 0, 0))
                @ Matrix.Rotation(radians(89 * sign * t), 4, "Z")
                @ Matrix.Translation((-x, 0, 0))
                @ mat
            )

    return swing


ceiling = []


def stage(s):
    # Camera and glossy-ray scenic light panels. Leave existing world lighting intact.
    for obj in b.data.objects:
        if obj.name.startswith(("动态标注", "标尺 ·", "标高 ·", "1 m 网格")):
            obj.hide_render = True
    for name, clr, planes in [
        ("Softbox", (0.48, 0.55, 0.63), [(0, 10, 0, 13, 3.06)]),
        (
            "Track",
            (0.23, 0.30, 0.36),
            [(x - 0.066, x + 0.066, 0.13, 12.87, 3.048) for x in (1.6, 3.6, 5.9, 8.4)],
        ),
        (
            "Strip",
            (3.9, 4.4, 5.1),
            [
                (x - 0.052, x + 0.052, y + 0.16, y + 3.08, 3.042)
                for x in (1.6, 3.6, 5.9, 8.4)
                for y in (0, 3.25, 6.5, 9.75)
            ],
        ),
    ]:
        mat = b.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        li = nt.nodes.new("ShaderNodeEmission")
        li.inputs[0].default_value = (*clr, 1)
        blend = nt.nodes.new("ShaderNodeMixShader")
        trans = nt.nodes.new("ShaderNodeBsdfTransparent")
        nt.links.new(trans.outputs[0], blend.inputs[1])
        nt.links.new(li.outputs[0], blend.inputs[2])
        nt.links.new(blend.outputs[0], nt.nodes.get("Material Output").inputs[0])
        mat.cycles.emission_sampling = "NONE"
        verts = []
        faces = []
        for u, v, t, w, h in planes:
            faces.append(tuple(range(len(verts), len(verts) + 4)))
            verts.extend([(u, t, h), (u, w, h), (v, w, h), (v, t, h)])
        mesh = b.data.meshes.new(name)
        mesh.from_pydata(verts, [], faces)
        mesh.materials.append(mat)
        ob = b.data.objects.new(name, mesh)
        s.collection.objects.link(ob)
        ceiling.append((ob, blend.inputs[0]))
        ob.visible_shadow = ob.visible_diffuse = ob.visible_volume_scatter = False


def dissolve(new):
    targets = set()
    for it in b.context.evaluated_depsgraph_get().object_instances:
        ob = it.object
        if ob.type not in ("MESH", "CURVE", "FONT"):
            continue
        o = it.parent if it.is_instance else ob
        while o.parent and not o.get("ID"):
            o = o.parent
        key = o.get("ID", "").split("_")[0]
        if key in (
            [
                "YR",
                "YR16",
                "E15",
                "LOW",
                "E12",
                "G100",
                "PAD0",
                "PAD1",
                "PAD2",
                "ROW1",
                "ROW2",
                "E02A",
            ]
            if new
            else ["BENCH", "E09", "E10", "E11", "E12"]
        ):
            targets.update(m.original for m in ob.data.materials if m and m.use_nodes)
    gr = b.data.node_groups.new("Reveal", "ShaderNodeTree")
    for direction in ["INPUT", "OUTPUT"]:
        gr.interface.new_socket(
            name="Surface", in_out=direction, socket_type="NodeSocketShader"
        )

    def node(kind):
        return gr.nodes.new("ShaderNode" + kind)

    def connect(a, z):
        if isinstance(a, (int, float)):
            z.default_value = a
        else:
            gr.links.new(a, z)

    def calc(op, a, z):
        n = node("Math")
        n.operation = op
        connect(a, n.inputs[0])
        connect(z, n.inputs[1])
        return n.outputs[0]

    def blend(w, a, z):
        n = node("MixShader")
        connect(w, n.inputs[0])
        connect(a, n.inputs[1])
        connect(z, n.inputs[2])
        return n.outputs[0]

    pos = node("NewGeometry").outputs[0]
    xyz = node("SeparateXYZ")
    connect(pos, xyz.inputs[0])
    noise = node("TexNoise")
    noise.inputs["Scale"].default_value = 27
    connect(pos, noise.inputs[0])
    rise = calc(
        "MULTIPLY",
        calc("SUBTRACT", xyz.outputs[1], 5.0 if new else 6.7),
        0.16 if new else 0.135,
    )
    h = calc(
        "ADD",
        calc("ADD", xyz.outputs[2], rise),
        calc("MULTIPLY", noise.outputs[0], 0.235),
    )
    threshold = node("Value").outputs[0]
    delta = calc("SUBTRACT", h, threshold)
    emit = node("Emission")
    emit.inputs[0].default_value = (0.11, 0.29, 1.0, 1.0)
    emit.inputs[1].default_value = 4
    surf = gr.nodes.new("NodeGroupInput").outputs[0]
    lit = blend(calc("GREATER_THAN", delta, -0.043), surf, emit.outputs[0])
    masked = blend(
        calc("GREATER_THAN", delta, 0), lit, node("BsdfTransparent").outputs[0]
    )
    area = calc(
        "MULTIPLY",
        calc("GREATER_THAN", xyz.outputs[0], 5.91),
        calc("GREATER_THAN", xyz.outputs[1], 4.89 if new else 6.68),
    )
    result = blend(area, surf, masked)
    connect(result, gr.nodes.new("NodeGroupOutput").inputs[0])
    for m in targets:
        nt = m.node_tree
        out = next(
            (n for n in nt.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output),
            None,
        )
        if out and out.inputs[0].links:
            gn = nt.nodes.new("ShaderNodeGroup")
            gn.node_tree = gr
            nt.links.new(out.inputs[0].links[0].from_socket, gn.inputs[0])
            nt.links.new(gn.outputs[0], out.inputs[0])
    return threshold


metadata = {}
for new, file in enumerate(files):
    group = [i for i in times if (i >= CUT) == new]
    if not group:
        continue
    b.ops.wm.open_mainfile(filepath=str(file), load_ui=False, use_scripts=False)
    s = b.context.scene
    assert all(
        not x.is_missing
        and Path(b.path.abspath(x.filepath)).resolve().is_relative_to(base.resolve())
        for x in b.data.libraries
    )
    assert not any(o.is_missing for o in b.data.objects)
    assert all(i.packed_file or not i.filepath for i in b.data.images)
    cam = b.data.objects.new("室内自由飞行", b.data.cameras.new("室内自由飞行"))
    s.collection.objects.link(cam)
    s.camera = cam
    cam.data.sensor_width = 36
    cam.data.clip_start = 0.025
    p = b.context.preferences.addons["cycles"].preferences

    s.render.engine = "CYCLES"
    c = s.cycles
    optix = "--cpu" not in args and any(
        x.type == "OPTIX" for x in p.get_devices_for_type("OPTIX")
    )
    if optix:
        p.compute_device_type = "OPTIX"
        for device in p.devices:
            device.use = device.type == "OPTIX"
    c.device = "GPU" if optix else "CPU"
    c.use_denoising = True
    c.denoiser = "OPTIX" if optix else "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.samples = 12
    c.use_adaptive_sampling = False
    c.use_animated_seed = False
    c.max_bounces = 6
    c.diffuse_bounces = 2
    c.glossy_bounces = 3
    c.transparent_max_bounces = 144
    c.sample_clamp_indirect = 3.5
    r = s.render
    r.use_persistent_data = True
    r.use_motion_blur = False
    r.use_stamp = False
    r.use_sequencer = False
    r.film_transparent = False
    r.resolution_x = 960
    r.resolution_y = 540
    r.resolution_percentage = 100
    r.image_settings.file_format = "JPEG"
    r.image_settings.color_mode = "RGB"
    r.image_settings.quality = 96
    s.view_settings.look = "AgX - High Contrast"
    s.view_settings.exposure = 0.15
    if new:
        m = next(m for m in b.data.materials if "连续画面" in m.name)
        substrate(m)
        nt = m.node_tree
        em = nt.nodes["Emission"]
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (0.806, 0.929, 1.02, 1)
        nt.links.new(em.inputs[0].links[0].from_socket, mix.inputs[2])
        nt.links.new(mix.outputs[0], em.inputs[0])
    ceiling.clear()
    if not new:
        swing = entrance()
    stage(s)
    edge = dissolve(new)
    for i in group:
        edge_val = boundary(i)
        if abs(edge.default_value - edge_val) > 1e-5:
            edge.default_value = edge_val
        x, y, z, a, d, f = pose(i)
        if not new and (i == group[0] or 50 <= i <= 128):
            swing(opened(i))
        for obj, opacity in ceiling:
            opacity.default_value = smooth((i - 52) / 13) * smooth((415 - i) / 13)
        cam.location = (x, y, z)
        cam.rotation_euler = (
            Vector((sin(radians(a)), cos(radians(a)), -tan(radians(d))))
            .to_track_quat("-Z", "Y")
            .to_euler()
        )
        cam.data.lens = f
        if new:
            mix.inputs[0].default_value = smooth((i - 233) / 20)
            em.inputs[1].default_value = (
                1.05
                + 0.28 * smooth((i - 233) / 22)
                + 0.32 * smooth((i - 284) / 42)
                - 0.22 * smooth((i - 387) / 38)
            )
        b.context.view_layer.update()
        metadata[i] = dict(pose=list(pose(i)), edge=edge_val, open=opened(i))
        path = dst / f"f{i:03}.jpg"
        r.filepath = str(path)
        result = b.ops.render.render(write_still=True)
        if "FINISHED" not in result or not path.is_file():
            raise RuntimeError(f"Render failed at frame {i}")
        print("OK", path.name, flush=True)
meta_file.write_text(json.dumps(metadata, indent=1), encoding="utf8")
