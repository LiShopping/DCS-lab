"""Render the two public layouts in memory. Run with Blender 4.5 in background mode."""

from pathlib import Path
from math import radians, sin, cos, tan
import sys
import json
import bpy as b
import numpy as np
from mathutils import Vector

root = Path(__file__).resolve().parents[3]
# Both scenes come from the same checkout. Its blender/ tree matches 7af87c3.
base = root / "scratch/v22"
files = [base / "blender/master.blend", base / "docs/issue-2-v22/layout.blend"]
for file in files:
    if not file.is_file():
        raise FileNotFoundError("Prepare scratch/v22 as described in README.md")
if not b.app.background:
    raise RuntimeError("Use Blender in background mode")
args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
sample = "--sample" in args
times = [0, 29, 30, 88] if sample else range(89)
out = root / "renders" / ("renewal-sample" if sample else "renewal-v01")
dst = out / "frames"
dst.mkdir(parents=True, exist_ok=False)

# Frame, XYZ, yaw and downward tilt in degrees, focal length in millimetres.
keys = np.array(
    [
        [0, 4.32, 0.34, 2.87, 6, 25, 14.4],
        [7, 3.74, 2.49, 2.60, 5, 22, 15.0],
        [11, 3.92, 4.13, 2.34, 31, 18, 15],
        [14, 4.66, 5.02, 2.12, 44, 15, 14.5],
        [18, 5.54, 5.26, 1.88, 23, 16, 15.8],
        [22, 5.97, 5.49, 1.61, 3, 10, 16.8],
        [25, 6.00, 5.78, 1.53, -23, 6, 17.5],
        [28, 5.83, 6.15, 1.49, -55, 2, 18.2],
        [29, 5.72, 6.32, 1.49, -69, 1, 18],
        [30, 5.86, 6.48, 1.49, -80, 0, 17.5],
        [31, 6.23, 6.65, 1.5, -87, 0, 16],
        [32, 6.74, 6.74, 1.52, -91, 1, 15.5],
        [36, 8.42, 6.57, 1.76, -93, 10, 14.2],
        [42, 9.84, 6.35, 2.25, -91, 21, 12.5],
        [47, 9.75, 6.49, 1.61, -106, 23, 15],
        [53, 9.73, 7.02, 1.5, -72, 14, 16],
        [58, 9.76, 7.47, 1.57, -53, 8, 16],
        [64, 9.84, 8.55, 1.47, -53, 1, 13.3],
        [70, 9.83, 9.14, 1.49, -66, 1, 13.2],
        [78, 9.80, 8.05, 1.53, -92, 5, 12.2],
        [88, 9.85, 6.72, 1.26, -84, 3, 10.35],
    ],
    float,
)


def pose(t):
    # shape preserving piecewise cubic
    x, y = keys[:, 0], keys[:, 1:]
    dx = np.diff(x)[:, None]
    d = np.diff(y, axis=0) / dx
    v = np.zeros_like(y)
    for j in range(1, len(x) - 1):
        a, c = d[j - 1], d[j]
        u, w = 2 * dx[j] + dx[j - 1], dx[j] + 2 * dx[j - 1]
        ix = a * c > 0
        v[j, ix] = (u + w) / (u / a[ix] + w / c[ix])
    i = max(0, min(len(x) - 2, np.searchsorted(x, t) - 1))
    h = x[i + 1] - x[i]
    q = (t - x[i]) / h
    return (
        y[i]
        + (y[i + 1] - y[i]) * q * q * (3 - 2 * q)
        + h * q * (1 - q) * ((1 - q) * v[i] - q * v[i + 1])
    )


def smooth(t):
    u = min(1, max(0, t))
    return u * u * (3 - 2 * u)


def stage(s):
    # Camera and glossy-ray scenic light panels. Leave existing world lighting intact.
    for obj in b.data.objects:
        if obj.name.startswith(("动态标注", "标尺 ·", "标高 ·", "1 m 网格")):
            obj.hide_render = True
    for name, clr, planes in [
        ("Softbox", (0.48, 0.55, 0.63), [(-4, 14, -4, 17, 3.06)]),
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
        nt.links.new(li.outputs[0], nt.nodes.get("Material Output").inputs[0])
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
    noise.inputs["Scale"].default_value = 36
    connect(pos, noise.inputs[0])
    h = calc("ADD", xyz.outputs[2], calc("MULTIPLY", noise.outputs[0], 0.40))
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
    result = blend(calc("GREATER_THAN", xyz.outputs[0], 5.91), surf, masked)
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
    group = [i for i in times if (i >= 30) == new]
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
        for d in p.devices:
            d.use = d.type == "OPTIX"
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
        nt = m.node_tree
        em = nt.nodes["Emission"]
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.inputs[1].default_value = (0.806, 0.929, 1.02, 1)
        nt.links.new(em.inputs[0].links[0].from_socket, mix.inputs[2])
        nt.links.new(mix.outputs[0], em.inputs[0])
    stage(s)
    edge = dissolve(new)
    for i in group:
        edge_val = min(
            3.5, max(-0.1, (i - 33) * 0.42 - 0.10 if new else 2.04 - (i - 19) * 0.31)
        )
        if abs(edge.default_value - edge_val) > 1e-5:
            edge.default_value = edge_val
        x, y, z, a, d, f = pose(i)
        cam.location = (x, y, z)
        cam.rotation_euler = (
            Vector((sin(radians(a)), cos(radians(a)), -tan(radians(d))))
            .to_track_quat("-Z", "Y")
            .to_euler()
        )
        cam.data.lens = f
        if new:
            mix.inputs[0].default_value = smooth((i - 30) / 6)
            em.inputs[1].default_value = (
                1.05 - 0.54 * smooth((i - 30) / 6) + 1.85 * smooth((i - 75) / 11)
            )
        b.context.view_layer.update()
        metadata[i] = dict(pose=list(pose(i)))
        path = dst / f"f{i:03}.jpg"
        r.filepath = str(path)
        result = b.ops.render.render(write_still=True)
        if "FINISHED" not in result or not path.is_file():
            raise RuntimeError(f"Render failed at frame {i}")
        print("OK", path.name, flush=True)
(out / "frames.json").write_text(json.dumps(metadata, indent=1), encoding="utf8")
