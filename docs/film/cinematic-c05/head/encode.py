"""用已授权的原始 PNG 和前段时序生成可直接拼接的无声视频。"""

import argparse
import json
import os
import struct
import subprocess
import tempfile
from pathlib import Path

FPS = 48
COUNT = 4743
FILTER = (
    "scale=1920:1080:in_range=pc:out_range=tv:out_color_matrix=bt709:"
    "flags=lanczos+accurate_rnd,format=yuv420p,setsar=1,"
    "setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
)


def check_inputs(frames, timeline):
    plan = json.loads(timeline.read_text(encoding="utf-8"))
    stops = plan["stops"]
    if (plan["fps"], plan["frames"], len(stops), plan["ecoOrigin"]) != (FPS, COUNT, 15, 4092):
        raise ValueError("需要 C05 前段的 48 fps 时间线")
    cursor = 0
    for scene, stop in enumerate(stops, 1):
        begin = cursor + stop["hold"]
        travel = (stop["ms"] * FPS + 500) // 1000
        end = begin + travel - 1
        if (stop["scene"], stop["frame"], stop["begin"], stop["travel"], stop["end"]) != (
            scene, cursor, begin, travel, end
        ):
            raise ValueError(f"第 {scene} 幕时间线不连续")
        cursor = end + 1
    if cursor != COUNT or stops[13]["begin"] != plan["ecoOrigin"] or stops[14]["hold"] != 336:
        raise ValueError("第 15 幕的公转起点或停留时长不符")
    if len(list(frames.glob("f?????.png"))) != COUNT:
        raise ValueError(f"需要 {COUNT} 张连续的 PNG")
    for i in range(COUNT):
        with (frames / f"f{i:05d}.png").open("rb") as source:
            header = source.read(24)
        if not header.startswith(b"\x89PNG\r\n\x1a\n") or header[16:] != struct.pack(">II", 1920, 1080):
            raise ValueError(f"帧 {i} 不是 1920 × 1080 PNG")
    return [stop["frame"] for stop in stops]


def atom(header, tag):
    """仅检查本流程两份 faststart、单视频轨文件头中的短配置块。"""
    pos = header.index(tag)
    size = struct.unpack_from(">I", header, pos - 4)[0]
    if not 8 <= size <= len(header) - pos + 4:
        raise ValueError(f"文件头不完整 {tag!r}")
    return header[pos + 4 : pos + size - 4]


def verify(movie, reel, starts):
    with movie.open("rb") as file, reel.open("rb") as reference:
        head, source = file.read(1 << 20), reference.read(1 << 20)
    for tag in (b"avcC", b"colr", b"pasp"):
        if atom(head, tag) != atom(source, tag):
            raise ValueError(f"与参照片配置不同 {tag!r}")
    if struct.unpack(">IIII", atom(head, b"stts")) != (0, 1, COUNT, 1000):
        raise ValueError("帧数或帧间隔异常")
    sync = {n - 1 for (n,) in struct.iter_unpack(">I", atom(head, b"stss")[8:])}
    if not sync.issuperset(starts):
        raise ValueError("讲解停点缺少关键帧")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", required=True, type=Path)
    parser.add_argument("--timeline", required=True, type=Path)
    parser.add_argument("--reel", required=True, type=Path, help="C03 独立视频")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    starts = check_inputs(args.frames, args.timeline)
    forced = "expr:" + "+".join(f"eq(n,{frame})" for frame in starts)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.output.parent) as work:
        movie = Path(work) / "head.mp4"
        subprocess.run([
            args.ffmpeg, "-hide_banner", "-nostdin", "-xerror", "-n",
            "-framerate", str(FPS), "-threads", "3", "-start_number", "0",
            "-i", str(args.frames / "f%05d.png"), "-frames:v", str(COUNT),
            "-filter_threads", "2", "-vf", FILTER,
            "-c:v", "libx264", "-preset", "fast", "-crf", "15", "-threads", "6",
            "-profile:v", "high", "-g", "72", "-force_key_frames", forced,
            "-x264-params", f"open-gop=0:scenecut=0:zones=0,{COUNT - 1},b=1.27",
            "-bsf:v", "filter_units=remove_types=6", "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_trc", "bt709",
            "-color_primaries", "bt709", "-fps_mode", "cfr", "-r", str(FPS),
            "-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1",
            "-an", "-sn", "-dn", "-video_track_timescale", "48000",
            "-movie_timescale", "48000", "-movflags", "+faststart", str(movie),
        ], check=True)
        verify(movie, args.reel, starts)
        os.link(movie, args.output)  # 校验后才发布，目标已存在时拒绝覆盖。


if __name__ == "__main__":
    main()
