"""将本地网页采样编码为 48 fps，接回上一版后段的闭合 GOP。"""

import argparse
import math
from pathlib import Path
import shutil
import subprocess
import tempfile


RATE = 24
FPS = 2 * RATE
HOLD = round(1.5 * RATE)
MOVE = 4.3
GOP = 72

# 设备宽度在转场进度 0.52 时回归原轨迹。取其后第一个完整 GOP 边界。
MATCH = math.ceil(0.52 * MOVE * RATE)
CUT = math.ceil(2 * (HOLD + MATCH) / GOP) * GOP
MUX = ["-video_track_timescale", "48000", "-movie_timescale", "1000", "-movflags", "+faststart"]
VIDEO = ["-map", "0:v:0", "-map_metadata", "-1", "-map_chapters", "-1", "-an", "-sn", "-dn"]


def sample(folder, index):
    return (folder / f"{index:04d}.png").read_bytes()


def encode_prefix(ff, frames, output):
    still = sample(frames, 0)
    if still != sample(frames, 1):
        raise ValueError("静止底图和推镜起点不一致")

    filters = (
        "scale=in_range=pc:out_range=tv:out_color_matrix=bt709:"
        "flags=bicubic+accurate_rnd+full_chroma_int,format=yuv420p,setsar=1,"
        f"fps={FPS},setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709"
    )
    cmd = [
        *ff, "-threads", "3", "-f", "image2pipe", "-framerate", str(RATE),
        "-c:v", "png", "-i", "pipe:0", *VIDEO, "-vf", filters, "-filter_threads", "3",
        "-fps_mode", "cfr", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast",
        "-threads", "4", "-profile:v", "high", "-crf", "15.5", "-g", str(GOP),
        "-x264-params", f"open-gop=0:scenecut=0:zones=0,{CUT - 1},b=1.32",
        "-bsf:v", "filter_units=remove_types=6", "-pix_fmt", "yuv420p",
        "-color_range", "tv", "-colorspace", "bt709", "-color_trc", "bt709",
        "-color_primaries", "bt709", *MUX, output,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        with encoder.stdin as pipe:
            for _ in range(HOLD):
                pipe.write(still)
            for index in range(1, CUT // 2 - HOLD + 1):
                pipe.write(sample(frames, index))
        if encoder.wait():
            raise subprocess.CalledProcessError(encoder.returncode, cmd)


def packets(ff, clip):
    """读取 AVC 参数集摘要及视频包的时间戳、长度、SHA-256。"""
    cmd = [*ff, "-i", clip, "-map", "0:v:0", "-c:v", "copy", "-f", "framehash", "-hash", "sha256", "-"]
    lines = subprocess.check_output(cmd, text=True).splitlines()
    headers = {"#tb 0: 1/48000", "#codec_id 0: h264", "#dimensions 0: 1920x1080"}
    config = [line for line in lines if line.startswith("#extradata ")]
    if not headers.issubset(lines) or len(config) != 1:
        raise ValueError("需要兼容的 1080p AVC 视频和 1/48000 时间基")
    rows = [line.split(",") for line in lines if not line.startswith("#")]
    pts = sorted(int(row[2]) for row in rows)
    if pts != list(range(0, len(rows) * 1000, 1000)) or any(int(row[3]) != 1000 for row in rows):
        raise ValueError("显示时间戳不符合恒定 48 fps")
    return config, rows


def assemble(ff, frames, previous, work):
    prefix, suffix = work / "start.mp4", work / "rest.mp4"
    config, old = packets(ff, previous)
    if len(old) <= CUT or int(old[CUT][2]) != CUT * 1000:
        raise ValueError("旧后段缺少预期接点")
    encode_prefix(ff, frames, prefix)
    new_config, start = packets(ff, prefix)
    if new_config != config or len(start) != CUT:
        raise ValueError("新片头与旧后段的 AVC 参数或切点不一致")

    # 输入端从关键帧定位。关闭拼接器默认的码流转换，直接复用 AVCC 视频包。
    remaining = len(old) - CUT
    subprocess.run([
        *ff, "-ss", str(CUT / FPS), "-i", previous, *VIDEO, "-c:v", "copy",
        "-frames:v", str(remaining), *MUX, suffix,
    ], check=True)
    concat = work / "parts.ffconcat"
    concat.write_text(
        f"ffconcat version 1.0\nfile {prefix.name}\nduration {CUT / FPS:.9f}\n"
        f"file {suffix.name}\nduration {remaining / FPS:.9f}\n", encoding="ascii"
    )
    result = work / "joined.mp4"
    subprocess.run([
        *ff, "-f", "concat", "-auto_convert", "0", "-i", concat,
        *VIDEO, "-c:v", "copy", *MUX, result,
    ], check=True)
    if packets(ff, result) != (config, start + old[CUT:]):
        raise ValueError("拼接后视频包或时序有变化，请检查旧片的闭合 GOP")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames", type=Path, required=True, help="新采样目录")
    parser.add_argument("--reference", type=Path, help="可选的旧版原始 PNG 目录，用于逐张核对重合区")
    parser.add_argument("--previous", type=Path, required=True, help="上一版的独立后段 MP4")
    parser.add_argument("--out", type=Path, required=True, help="新后段 MP4 文件名")
    parser.add_argument("--ffmpeg", default="ffmpeg", help="带 libx264 的 FFmpeg 可执行文件")
    args = parser.parse_args()
    if args.out.exists():
        parser.error("输出文件已存在")
    if args.reference:
        for index in range(1 + MATCH, round(MOVE * RATE) + 2):
            if sample(args.frames, index) != sample(args.reference, index):
                parser.error(f"采样 {index} 与旧版 PNG 不一致，请核对机位、模板及渲染环境")
    ff = [args.ffmpeg, "-nostdin", "-n", "-v", "error", "-xerror"]
    with tempfile.TemporaryDirectory(dir=args.out.parent) as tmp:
        result = assemble(ff, args.frames, args.previous.resolve(), Path(tmp))
        with result.open("rb") as source, args.out.open("xb") as target:
            shutil.copyfileobj(source, target)


if __name__ == "__main__":
    main()
