"""Verify the local v18 sources or reassemble one exact offline page. Python 3.11+."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
from tempfile import mkdtemp


HERE = Path(__file__).resolve().parent
META = json.loads((HERE / "version.json").read_text(encoding="utf-8"))
BASE = Path("干湿闭环_滚动样片_v18") / "制作" / "回退基线"
SOURCES = {
    "before": BASE / "before.part",
    "tour08": Path("EZY_实验室焕新预演_08") / "干湿闭环装备_漫游08.mp4",
    "after": BASE / "after.part",
}
PAGE = "自进化干湿闭环装备.html"


def verify(path, spec):
    if not path.is_file() or path.stat().st_size != spec["bytes"]:
        raise ValueError(f"缺件或长度不符 · {path.name}")
    with path.open("rb") as src:
        digest = hashlib.file_digest(src, "sha256").hexdigest()
    if digest != spec["sha256"]:
        raise ValueError(f"SHA-256 不符 · {path.name}")


def assemble(root, destination):
    # Only the film needs base64 encoding. No re-encoding of video or text.
    with destination.open("xb") as output:
        for key, rel in SOURCES.items():
            with (root / rel).open("rb") as stream:
                while data := stream.read(3 * 1024 * 1024):
                    output.write(base64.b64encode(data) if key == "tour08" else data)
    verify(destination, META["output"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="本地项目根目录")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="只校验输入")
    mode.add_argument("--restore", action="store_true", help="在新目录重建")
    mode.add_argument("--verify", metavar="HTML", type=Path, help="只校验已有单文件")
    args = parser.parse_args()
    if args.verify is not None:
        verify(args.verify, META["output"])
        print("PASS v18 HTML", META["output"]["sha256"])
        return
    specs = {spec["id"]: spec for spec in META["inputs"]}
    if set(specs) != set(SOURCES) or len(META["inputs"]) != len(SOURCES):
        raise ValueError("输入清单与恢复工具不匹配")
    for key, rel in SOURCES.items():
        verify(args.root / rel, specs[key])
        print("PASS", key)
    if args.restore:
        target = Path(mkdtemp(prefix="v18_恢复_", dir=args.root))
        pending = target / "rebuild.part"
        try:
            assemble(args.root, pending)
            pending.rename(target / PAGE)
        except Exception:
            pending.unlink(missing_ok=True)
            raise
        print("PASS v18 HTML", META["output"]["sha256"])
        print(target.name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
