"""Reassemble the approved C05 master and its 48 fps chapter sheet. Python 3.11+."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FPS = 48
PARTS = ("head", "lab", "tail")
PICKS = ("E10", "E09", "G03", "G05", "B07", "A05", "D04")


def clock(seconds):
    return f"{seconds // 3600:02d}:{seconds // 60 % 60:02d}:{seconds % 60:02d}"


def time_labels(frame):
    """Round to milliseconds only for readers. Chapter offsets stay integral."""
    ms = (1000 * frame + FPS // 2) // FPS
    return (f"{clock(ms // 1000)}.{ms % 1000:03d}",
            f"{clock(frame // FPS)}:{frame % FPS:02d}")


def sheet(stops):
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter="\t", lineterminator="\n")
    writer.writerow(["幕号", "起始时间", "时间码（48 fps）", "起始帧（从 0 起）", "讲解标题"])
    for stop in stops:
        frame = stop["frame"]
        writer.writerow([f"{stop['scene']:02d}", *time_labels(frame), frame, stop["title"]])
    return buffer.getvalue().encode("utf-8-sig")


def metadata(plan, ticks=1):
    """Write source chapters at 48 Hz or compare the MP4 readback at 48 kHz."""
    lines = [";FFMETADATA1"]
    stops = plan["stops"]
    ends = [s["frame"] for s in stops[1:]] + [plan["frames"]]
    for stop, end in zip(stops, ends, strict=True):
        text = "".join(("\\" if c in "\\=;#" else "") + c for c in stop["title"])
        lines.extend(("[CHAPTER]", f"TIMEBASE=1/{FPS * ticks}",
                      f"START={stop['frame'] * ticks}", f"END={end * ticks}",
                      f"title={stop['scene']:02d} · {text}"))
    return "\n".join(lines) + "\n"


def validate(plan):
    parts = plan["inputs"]
    if (plan["version"], plan["fps"], plan["frames"]) != ("C05", FPS, 14953):
        raise ValueError("Unexpected C05 time base or length")
    if plan["size"] != [1920, 1080] or plan["audio"] is not False:
        raise ValueError("Expected 1080p without audio")
    for spec in [*parts, plan["output"]]:
        if (type(spec["bytes"]) is not int or spec["bytes"] <= 0
                or not re.fullmatch("[0-9a-f]{64}", spec["sha256"])):
            raise ValueError("Invalid file manifest")
    if tuple(p["part"] for p in parts) != PARTS or [p["frames"] for p in parts] != [4743, 6326, 3884]:
        raise ValueError("Unexpected segment order or length")

    stops = plan["stops"]
    if [s["scene"] for s in stops] != list(range(1, 36)):
        raise ValueError("Expected chapters 1 through 35 in sequence")
    frames = [s["frame"] for s in stops]
    if (any(type(f) is not int for f in frames) or frames != sorted(set(frames))
            or frames[0] != 0 or frames[-1] >= plan["frames"]):
        raise ValueError("Invalid chapter positions")
    for stop in stops:
        title = stop["title"]
        if not title.strip() or any(c in title for c in "\r\n\t\0"):
            raise ValueError("Invalid chapter title")
    if hashlib.sha256(sheet(stops)).hexdigest() != plan["tsv_sha256"]:
        raise ValueError("Chapter sheet differs from the approved C05 timeline")

    edits = plan["edits"]
    if tuple(e["id"] for e in edits) != PICKS:
        raise ValueError("Unexpected shot order")
    previous = parts[0]["frames"]
    for e in edits:
        start, end = e["start"], e["end_exclusive"]
        if not all(type(v) is int for v in (start, end, e["source_start"])):
            raise ValueError("Expected integer frame positions")
        if not previous <= start < end <= parts[0]["frames"] + parts[1]["frames"]:
            raise ValueError(f"Invalid or overlapping interval for {e['id']}")
        if e["source_fps"] != (24 if e["id"] == "A05" else 48):
            raise ValueError(f"Unexpected source rate for {e['id']}")
        if (end - start) % (FPS // e["source_fps"]) or e["source_start"] < 0:
            raise ValueError(f"Invalid source interval for {e['id']}")
        previous = end
    if (edits[1]["end_exclusive"] != frames[17] or edits[2]["start"] < frames[19]
            or edits[2]["end_exclusive"] != edits[3]["start"]
            or previous != parts[0]["frames"] + parts[1]["frames"]):
        raise ValueError("Shot changes no longer align with the C05 edit")


def load_plan():
    plan = json.loads((HERE / "version.json").read_text(encoding="utf-8"))
    validate(plan)
    return plan


def check_file(path, spec):
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        raise ValueError(f"Missing or wrong size: {path.name}")
    with path.open("rb") as src:
        actual = hashlib.file_digest(src, "sha256").hexdigest()
    if actual != spec["sha256"]:
        raise ValueError(f"SHA-256 mismatch: {path.name}")
    return actual


def playlist(paths, parts):
    lines = ["ffconcat version 1.0"]
    for path, part in zip(paths, parts, strict=True):
        name = path.resolve().as_posix()
        if "\n" in name or "\r" in name:
            raise ValueError("Line breaks in file names are unsupported")
        quoted = name.replace("'", "'\\''")
        lines.extend([f"file '{quoted}'", f"duration {part['frames'] / FPS:.12f}"])
    return "\n".join(lines) + "\n"


def assemble(plan, paths, output, ffmpeg):
    if output.exists() or output.is_symlink():
        raise FileExistsError(f"Choose a new output directory: {output}")
    for path, spec in zip(paths, plan["inputs"], strict=True):
        check_file(path, spec)
    command = [ffmpeg, "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n"]
    with TemporaryDirectory(dir=output.parent) as tmp:
        work = Path(tmp)
        listing = work / "clips.ffconcat"
        chapters = work / "chapters.ffmeta"
        movie = work / "C05.mp4"
        listing.write_text(playlist(paths, plan["inputs"]), encoding="utf-8", newline="\n")
        chapters.write_text(metadata(plan), encoding="utf-8", newline="\n")
        subprocess.run(command + [
            "-protocol_whitelist", "file", "-f", "concat", "-safe", "0",
            "-auto_convert", "0", "-i", listing, "-f", "ffmetadata", "-i", chapters,
            "-map", "0:v:0", "-map_metadata", "1", "-map_chapters", "1", "-an", "-sn",
            "-c:v", "copy", "-movie_timescale", "48000", "-video_track_timescale", "48000",
            "-movflags", "+faststart", "-f", "mp4", movie,
        ], check=True)
        raw = subprocess.check_output(command + ["-i", movie, "-f", "ffmetadata", "-"])
        readback = raw.decode("utf-8").replace("\r\n", "\n").splitlines()
        expected = metadata(plan, ticks=1000).splitlines()[1:]
        if readback[readback.index("[CHAPTER]"):] != expected:
            raise ValueError("MP4 chapter mismatch")
        digest = check_file(movie, plan["output"])
        tsv = work / "35幕时间码.tsv"
        tsv.write_bytes(sheet(plan["stops"]))
        output.mkdir()
        movie.rename(output / movie.name)
        tsv.rename(output / tsv.name)
        return digest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("check", help="check the timeline without media")
    verify = actions.add_parser("verify", help="verify the exact archived MP4")
    verify.add_argument("movie", type=Path)
    build = actions.add_parser("build", help="join the three approved MP4 segments")
    for key in PARTS:
        build.add_argument("--" + key, type=Path, required=True)
    build.add_argument("--out", type=Path, required=True, help="new directory in an existing parent")
    build.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    plan = load_plan()
    if args.action == "check":
        print("PASS C05 · 35 chapters · 7 edits · 14953 frames")
    elif args.action == "verify":
        print("PASS C05", check_file(args.movie, plan["output"]))
    else:
        paths = [getattr(args, key) for key in PARTS]
        print("PASS C05", assemble(plan, paths, args.out, args.ffmpeg))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        raise SystemExit(str(error)) from error
