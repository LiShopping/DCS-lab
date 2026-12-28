"""按 E09 的推进节奏重绘中柱到蓝球的 80 帧片段，所有帧号从片段首帧算起。"""

import argparse
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

W, H = SIZE = (1920, 1080)
COUNT, FPS = 80, 48
START, STOP = 27, 75  # 两个锚点原样保留，只画它们之间的帧
YUV_BYTES = W * H * 3 // 2
BICUBIC = Image.Resampling.BICUBIC
Y, X = (axis.astype(np.float32) for axis in np.ogrid[:H, :W])


def mix(a, b, t):
    return a + (b - a) * t


def ease(a, b, x):
    u = np.clip((x - a) / (b - a), 0., 1.)
    return u * u * u * (10 + u * (6 * u - 15))


def byte(x):
    return np.uint8(np.clip(x + .5, 0, 255))


def fit(anchors, motion):
    """各坐标单独对齐起终点。保留接入速度，让镜头在终点静止。"""
    if anchors.shape != (3, 3) or motion.shape != (STOP - START + 1, 4):
        raise ValueError("锚点需要 3 行 3 列，运动参考需要 49 行 4 列")
    if not np.isfinite(anchors).all() or not np.isfinite(motion).all():
        raise ValueError("轨迹中存在非有限数")
    previous, start, end = anchors
    observed = motion[:, :3]
    span = observed[-1] - observed[0]
    if np.any(span == 0) or np.any(anchors[:, 2] <= 0) or np.any(observed[:, 2] <= 0):
        raise ValueError("运动参考的三个坐标都应有位移且锚点半径必须为正")
    if not np.allclose(motion[[0, -1], 3], [1, 0]) or np.any(np.diff(motion[:, 3]) > 0):
        raise ValueError("发丝剩余行程应由 1 单调降至 0")
    target = start + (end - start) * (observed - observed[0]) / span
    t = np.linspace(0., 1., len(target))[:, None]
    path = mix(start, end, t * t * (3 - 2 * t))
    path += (start - previous) * (STOP - START) * t * (1 - t)**2

    # 修正项在两端的值和一阶导数都为零，拟合只改变中段。
    basis = t**2 * (1 - t)**2 * np.hstack([(2 * t - 1)**i for i in range(3)])
    path += basis @ np.linalg.lstsq(basis, target - path, rcond=None)[0]

    # 发丝的剩余行程按左侧画面的累计变化量单独拟合。
    t = t[:, 0]
    rest = (1 - t)**2
    basis = np.stack([t**i * rest for i in range(1, 4)], axis=1)
    hair = rest + basis @ np.linalg.lstsq(basis, motion[:, 3] - rest, rcond=None)[0]
    if np.any(path[:, 2] <= 0) or np.any(np.diff(hair) > 0):
        raise ValueError("请检查半径和发丝剩余行程")
    return path, hair


def layers(folder):
    def load(name):
        with Image.open(folder / f"{name}.png") as image:
            if image.size != SIZE or image.mode != "RGB":
                raise ValueError(f"{name}.png 应为 1920×1080 的 RGB 图层")
            return image.copy()

    names = "bg", "core", "rim", "side", "caption", "still"
    bg, core, rim, side, caption, still = map(load, names)
    # 加性前景分层时舍去的负差值，在落位时按球面坐标扣回。
    excess = np.int16(bg) + np.asarray(core) + np.asarray(rim) + np.asarray(side)
    excess += np.asarray(caption)
    excess -= np.asarray(still)
    if excess.min() < 0 or excess.max() > 255:
        raise ValueError("图层应使用相同底图和分色方式")
    return np.asarray(bg), core, rim, side, np.asarray(caption), Image.fromarray(np.uint8(excess))


def side_art(image, pose, end):
    """球端随镜头，靶点只走三成位移。两端保持等比，仅在连线处衔接投影。"""
    def projection(p):
        return p[0] + .5, p[1] + .5, p[2] / end[2]

    cx, cy = end[:2] + .5
    x0, y0, z0 = projection(pose)
    x1, y1, z1 = projection(mix(pose, end, .70))
    a = round(x0 + (1246 - cx) * z0)
    b = round(x1 + (1370 - cx) * z1)
    if not 0 < a < b < W:
        raise ValueError("连线区间超出画面或顺序错误")
    left, right = cx + (a - x0) / z0, cx + (b - x1) / z1

    def column(x):
        t = min(1, max(0, (x - a) / (b - a)))
        u = t * t * (3 - 2 * t)
        if x <= a:
            sx = cx + (x - x0) / z0
        elif x >= b:
            sx = cx + (x - x1) / z1
        else:
            # 三次 Hermite 曲线让水平缩放率在两端分别接到 1/z0 和 1/z1。
            sx = mix(left, right, u) + (b - a) * t * (1 - t) * ((1 - t) / z0 - t / z1)
        top = cy + mix(-y0 / z0, -y1 / z1, u)
        bottom = cy + mix((H - y0) / z0, (H - y1) / z1, u)
        return sx, top, sx, bottom

    knots = [0, *range(a, b, 5), b, W]
    mesh = []
    for lo, hi in zip(knots, knots[1:]):
        edge = column(hi)
        mesh.append(((lo, 0, hi, H), column(lo) + edge[2:] + edge[:2]))
    return np.array(image.transform(SIZE, Image.Transform.MESH, mesh, BICUBIC))


def attach_hair(sides, image, pose, end, remaining):
    """围绕发丝接点做一次等比变换，左端留在画外，接点附近羽化。"""
    x, y, radius = pose
    ax, ay = 604, 502
    scale = radius / end[2]
    ox = x + .5 + (ax - (end[0] + .5)) * scale
    oy = y + .5 + (ay - (end[1] + .5)) * scale
    if not 170 < ox < W - 30:
        raise ValueError("发丝接点已超出可用的前景区域")
    angle = np.arctan2(oy - (ay - 38 * remaining), ox - 170)
    zoom = ox / ax + .68 * abs(angle)
    c, s = np.cos(angle) / zoom, np.sin(angle) / zoom
    affine = (c, s, ax - ox * c - oy * s, -s, c, ay + ox * s - oy * c)
    width = round(ox + 30)
    hair = image.transform((width, H), Image.Transform.AFFINE, affine, BICUBIC)
    feather = ease(ox + 24, ox - 28, X[:, :width])[..., None]
    sides[:, :width] = byte(mix(np.float32(sides[:, :width]), np.float32(hair), feather))


def draw(frame, pose, end, remaining, art, incoming):
    bg, core, rim, side, caption, excess = art
    x, y, radius = pose
    ratio = end[2] / radius
    dx = end[0] + .5 - (x + .5) * ratio
    dy = end[1] + .5 - (y + .5) * ratio

    def place(image):
        affine = (ratio, 0, dx, 0, ratio, dy)
        return np.asarray(image.transform(SIZE, Image.Transform.AFFINE, affine, BICUBIC))

    sphere = place(core)
    if frame > 60:
        sphere = byte(np.float32(sphere) + ease(60, 74, frame) * place(rim))
    rgb = byte(np.float32(bg) + sphere)
    if frame < 41:
        distance = ((X - x) / radius)**2 + ((Y - y) / radius)**2
        alpha = mix(ease(23, 41, frame), 1., ease(1.01, 1.69, distance))
        rgb = byte(mix(np.float32(incoming), np.float32(rgb), alpha[..., None]))

    sides = side_art(side, pose, end)
    attach_hair(sides, side, pose, end, remaining)
    rgb = byte(np.float32(rgb) + ease(START, 44, frame) * sides)
    if frame > 53:
        rgb = byte(np.float32(rgb) + ease(53, STOP, frame) * caption)
    if frame > 60:
        rgb = byte(np.float32(rgb) - ease(60, 74, frame) * place(excess))
    return rgb


def raw(file, count, shape):
    if file.stat().st_size != count * np.prod(shape):
        raise ValueError(f"{file.name} 与约定的帧数或格式不符")
    return np.memmap(file, dtype=np.uint8, mode="r", shape=(count, *shape))


def render(folder, output, ffmpeg):
    if output.exists():
        raise FileExistsError(output)
    anchors = np.loadtxt(folder / "anchors.txt")
    poses, hair = fit(anchors, np.loadtxt(folder / "motion.txt"))
    art = layers(folder)
    base = raw(folder / "base.yuv", COUNT, (YUV_BYTES,))
    incoming = raw(folder / "incoming.rgb", 13, (H, W, 3))
    reference = raw(folder / "reference.yuv", 9, (YUV_BYTES,))
    command = [
        ffmpeg, "-nostdin", "-v", "error", "-xerror", "-filter_threads", "1",
        "-f", "rawvideo", "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-threads", "1", "-i", "pipe:0", "-vf",
        "scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p",
        "-threads", "1", "-fps_mode", "passthrough", "-f", "rawvideo", "pipe:1",
    ]
    # 转换完成并核对长度后再建输出文件，避免在内存中保存全部 RGB。
    with tempfile.TemporaryFile(dir=output.parent) as frames:
        with subprocess.Popen(command, stdin=subprocess.PIPE, stdout=frames) as proc:
            with proc.stdin:
                for i in range(1, STOP - START):
                    photo = incoming[i - 1] if i <= len(incoming) else None
                    pic = draw(START + i, poses[i], anchors[-1], hair[i], art, photo)
                    proc.stdin.write(pic.tobytes())
            if proc.wait():
                raise subprocess.CalledProcessError(proc.returncode, command)
        if frames.tell() != (STOP - START - 1) * YUV_BYTES:
            raise ValueError("FFmpeg 输出长度不符")
        frames.seek(0)
        with output.open("xb") as dst:
            dst.write(base[:START + 1])
            for n in range(START + 1, STOP):
                data = frames.read(YUV_BYTES)
                # 只补偿基片同一时刻的编码误差，不从相邻帧取像素。
                if n < 32 or n >= 70:
                    if n < 32:
                        index, weight = n - 28, ease(32, START, n)
                    else:
                        index = 4 + n - 70
                        weight = .5 - .5 * np.cos(np.pi * (n - 69) / 6)
                    error = np.int16(base[n]) - reference[index]
                    delta = np.rint(error * weight).astype(np.int16)
                    data = np.uint8(np.clip(np.frombuffer(data, np.uint8) + delta, 0, 255))
                dst.write(data)
            dst.write(base[STOP:])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path, help="输入图层和运动参数目录")
    parser.add_argument("--output", required=True, type=Path, help="待创建的 YUV 文件")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg 可执行文件")
    args = parser.parse_args()
    render(args.input, args.output, args.ffmpeg)
