"""将已选镜头合入 C04 实验室段。帧从零开始，区间右端不含在内。"""

import argparse
import mmap
import os
import struct
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

import numpy as np
from PIL import Image

WIDTH, HEIGHT, FPS = 1920, 1080, 48
PIXELS = WIDTH * HEIGHT
FRAME_BYTES = PIXELS * 3 // 2
TOTAL = 6326


class Cut(NamedTuple):
    name: str
    start: int       # 实验室段的第一帧
    stop: int        # 下一段的第一帧
    offset: int      # 对应净片的第一帧
    length: int      # 净片总帧数
    fps: int = FPS


# 顺序对应开场、推进、台面宽景、微距、接板、黑玻璃和展台。
# 宽景的最后一帧取 G03 +215，下一帧取 G05 +30，重合部分只播一次。
CUTS = (
    Cut("e10",    0,   75,   0, 196),
    Cut("push",1192, 1272,   0,  80),
    Cut("g03", 3262, 3478,   0, 348),
    Cut("g05", 3478, 3822,  30, 418),
    Cut("b07", 4423, 4576,  45, 240),
    Cut("a05", 5200, 5358,  26, 125, 24),
    Cut("d04", 5928, TOTAL,130, 528),
)

MP4 = [
    "-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1",
    "-an", "-sn", "-dn", "-video_track_timescale", "48000",
    "-movie_timescale", "1000", "-movflags", "+faststart", "-f", "mp4",
]


def box(data, name):
    """仅处理本剪辑所用的普通单轨 MP4，逐级定位唯一的 32 位长度盒。"""
    pos = 0
    result = None
    while pos < len(data):
        size, kind = struct.unpack_from(">I4s", data, pos)
        if size < 8 or pos + size > len(data):
            raise ValueError(f"无效或不支持的 MP4 盒 {kind!r}")
        if kind == name:
            if result is not None:
                raise ValueError(f"重复的 MP4 盒 {name!r}")
            result = data[pos + 8:pos + size]
        pos += size
    if result is None:
        raise ValueError(f"缺少 MP4 盒 {name!r}")
    return result


def inspect(path, count, fps=FPS, *, source=False):
    """核对素材帧序。需拼接的各段还必须与基片的解码参数相同。"""
    with path.open("rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
        track = box(box(data, b"moov"), b"trak")
    media = box(track, b"mdia")
    header = box(media, b"mdhd")
    table = box(box(media, b"minf"), b"stbl")
    sample = box(box(table, b"stsd")[8:], b"avc1")
    if struct.unpack_from(">HH", sample, 24) != (WIDTH, HEIGHT):
        raise ValueError(f"{path} 画幅应为 {WIDTH}×{HEIGHT}")
    if (header[0] != 0 or struct.unpack_from(">II", header, 12) != (fps * 1000, count * 1000)
            or struct.unpack(">4I", box(table, b"stts")) != (0, 1, count, 1000)):
        raise ValueError(f"{path} 应为 {count} 帧、{fps} fps、每帧 1000 个时基单位")
    if source:
        return

    sync = box(table, b"stss")
    keys = [i - 1 for i, in struct.iter_unpack(">I", sync[8:])]
    if not keys or keys[0] or keys[-1] >= count or keys != sorted(set(keys)):
        raise ValueError(f"{path} 关键帧表异常")
    config = tuple(box(sample[78:], key) for key in (b"avcC", b"colr", b"pasp"))
    avc, color, aspect = config
    if (avc[1] != 100 or avc[3] != 42 or color != b"nclx" + struct.pack(">HHHB", 1, 1, 1, 0)
            or aspect != struct.pack(">II", 1, 1)):
        raise ValueError(f"{path} 需要 H.264 High 4.2、BT.709 有限范围和方形像素")
    return keys, config


def caption_planes(path):
    """将单张 RGBA 叠层预乘透明度后转换成 BT.709 有限范围 4:2:0 平面。"""
    with Image.open(path) as image:
        if image.mode != "RGBA" or image.size != (912, 270):
            raise ValueError("字幕须为 912×270 的 RGBA 图层")
        rgba = np.asarray(image, dtype=np.float32) / 255
    r, g, b, alpha = rgba.transpose(2, 0, 1)
    y = .2126 * r + .7152 * g + .0722 * b

    def half(plane):
        h, w = plane.shape
        return plane.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))

    chroma = half(alpha)
    return (
        (alpha, (16 + 219 * y) * alpha),
        (chroma, half((128 + 112 * (b - y) / .9278) * alpha)),
        (chroma, half((128 + 112 * (r - y) / .7874) * alpha)),
    )


def caption(frame, n, planes):
    """只对 B07 净片叠一次左上角 AGV 字幕，包括原有的衬底与阴影。"""
    def ease(t):
        t = min(1., max(0., t))
        return t * t * (3 - 2 * t)

    opacity = ease((n - 4436) / 18) * ease((4569 - n) / 20)
    if not opacity:
        return frame
    output = bytearray(frame)
    raw = np.frombuffer(output, dtype=np.uint8)
    y, u, v = np.split(raw, [PIXELS, PIXELS * 5 // 4])
    for plane, (alpha, ink) in zip((y, u, v), planes, strict=True):
        h, w = alpha.shape
        region = plane.reshape(-1, WIDTH if plane is y else WIDTH // 2)[:h, :w]
        region[:] = np.rint(region * (1 - opacity * alpha) + ink * opacity).clip(0, 255)
    return output


def decode(ff, path, start, count, fps=FPS):
    """从整秒定位再按显示顺序裁帧，保持原始 YUV 数值。"""
    if not count:
        return
    seconds, skip = divmod(start, fps)
    command = ff + [
        "-threads", "3", "-ss", str(seconds), "-i", path,
        "-vf", f"trim=start_frame={skip}", "-frames:v", str(count),
        "-fps_mode", "passthrough", "-pix_fmt", "yuv420p",
        "-threads", "1", "-f", "rawvideo", "pipe:1",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as reader:
        for _ in range(count):
            frame = reader.stdout.read(FRAME_BYTES)
            if len(frame) != FRAME_BYTES:
                raise ValueError(f"{path} 解码帧不完整")
            yield frame
        if reader.wait():
            raise RuntimeError(f"{path} 解码失败")


def frames(ff, args, planes, start, stop):
    """一个重编区间内的两端余帧和镜头间隙均取自 C04。"""
    pos = start
    for cut in CUTS:
        if not start <= cut.start < stop:
            continue
        yield from decode(ff, args.base, pos, cut.start - pos)
        path = getattr(args, cut.name)
        if cut.name == "push":
            with path.open("rb") as f:
                for _ in range(cut.length):
                    yield f.read(FRAME_BYTES)
        else:
            repeat = FPS // cut.fps
            count = (cut.stop - cut.start) // repeat
            for i, frame in enumerate(decode(ff, path, cut.offset, count, cut.fps)):
                if cut.name == "b07":
                    frame = caption(frame, cut.start + i, planes)
                for _ in range(repeat):
                    yield frame
        pos = cut.stop
    yield from decode(ff, args.base, pos, stop - pos)


def chunks(keys):
    """以原片闭合 GOP 为单位，将相邻的同类区间合并。"""
    start = 0
    previous = None
    for left, right in zip(keys, keys[1:] + [TOTAL], strict=True):
        edit = any(c.start < right and left < c.stop for c in CUTS)
        if left and previous != edit:
            yield start, left, previous
            start = left
        previous = edit
    yield start, TOTAL, previous


def encode(ff, path, data, count, keys):
    points = "expr:" + "+".join(f"eq(n,{i})" for i in keys)
    command = ff + [
        "-threads", "1", "-f", "rawvideo", "-pixel_format", "yuv420p",
        "-video_size", f"{WIDTH}x{HEIGHT}", "-framerate", str(FPS), "-i", "pipe:0",
        "-vf", "setsar=1,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
        "-fps_mode", "cfr", "-r", str(FPS), "-c:v", "libx264",
        "-preset", "fast", "-threads", "4", "-profile:v", "high",
        "-crf", "15.5", "-g", "72", "-force_key_frames", points,
        "-x264-params", f"open-gop=0:scenecut=0:zones=0,{count - 1},b=2.5",
        "-bsf:v", "filter_units=remove_types=6", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709",
        "-color_trc", "bt709", "-color_primaries", "bt709",
    ] + MP4 + [path]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as writer:
        for _, frame in zip(range(count), data, strict=True):
            if len(frame) != FRAME_BYTES:
                raise ValueError("输入帧长度错误")
            writer.stdin.write(frame)
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError(f"{path.name} 编码失败")


def assemble(args, work):
    ff = [args.ffmpeg, "-nostdin", "-hide_banner", "-xerror", "-nostats",
          "-filter_threads", "1", "-filter_complex_threads", "1", "-v", "error", "-n"]
    keys, config = inspect(args.base, TOTAL)
    planes = caption_planes(args.overlay)
    for cut in CUTS:
        path = getattr(args, cut.name)
        if cut.name == "push":
            if path.stat().st_size != cut.length * FRAME_BYTES:
                raise ValueError("推进段须为 80 帧无头 yuv420p")
        else:
            inspect(path, cut.length, cut.fps, source=True)

    listing = work / "parts.ffconcat"
    with listing.open("x", encoding="ascii", newline="\n") as out:
        out.write("ffconcat version 1.0\n")
        for start, stop, edit in chunks(keys):
            part = work / f"{start:04d}.mp4"
            count = stop - start
            local = [i - start for i in keys if start <= i < stop]
            print(f"F{start}–{stop - 1}  {'重编' if edit else '复制'}", flush=True)
            if edit:
                encode(ff, part, frames(ff, args, planes, start, stop), count, local)
            else:
                subprocess.run(ff + [
                    "-ss", f"{start / FPS:.9f}", "-i", args.base,
                    "-frames:v", str(count), "-c:v", "copy",
                ] + MP4 + [part], check=True)
            if inspect(part, count) != (local, config):
                raise ValueError(f"{part.name} 的关键帧或 H.264 参数与基片不匹配")
            out.write(f"file {part.name}\nduration {count / FPS:.9f}\n")

    movie = work / "result.mp4"
    subprocess.run(ff + [
        "-f", "concat", "-auto_convert", "0", "-i", listing, "-c:v", "copy",
    ] + MP4 + [movie], check=True)
    if inspect(movie, TOTAL) != (keys, config):
        raise ValueError("拼接后关键帧表或编码参数改变")
    os.link(movie, args.output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ffmpeg", default="ffmpeg", help="FFmpeg 可执行文件")
    parser.add_argument("--base", type=Path, required=True, help="C04 实验室段 MP4")
    parser.add_argument("--overlay", type=Path, required=True, help="单层 AGV 字幕 PNG")
    for cut in CUTS:
        label = "推进段 yuv420p" if cut.name == "push" else f"{cut.name.upper()} 独立净片 MP4"
        parser.add_argument("--" + cut.name, type=Path, required=True, help=label)
    parser.add_argument("--output", type=Path, required=True, help="新的 MP4 路径")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("输出已存在，请换用新文件名")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as folder:
        assemble(args, Path(folder))


if __name__ == "__main__":
    main()
