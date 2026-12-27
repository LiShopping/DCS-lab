"""Rebuild the archived v11 report from verified local inputs. Python 3.11+."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


REPORT = Path("干湿闭环_滚动样片_v11")
PAGE = REPORT / "自进化干湿闭环装备.html"
FROZEN = Path("EZY_设备与读出_v11/回退基线/输入")


def matches(path, expected):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest() == expected


def copy_verified(source, target, expected):
    target.parent.mkdir(parents=True, exist_ok=True)
    with source.open("rb") as src, target.open("xb") as dst:
        shutil.copyfileobj(src, dst)
    if not matches(target, expected):
        raise ValueError(f"复制校验失败 {target.name}")


def main():
    parser = argparse.ArgumentParser(description="检查或恢复 v11 单文件网页")
    parser.add_argument("root", type=Path, help="本地项目根目录")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--check", action="store_true", help="只读检查构建输入")
    group.add_argument("--restore", action="store_true", help="在新目录交付校验通过的网页")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    manifest = json.loads(Path(__file__).with_name("version.json").read_text("utf-8"))
    missing, chosen = [], {}
    for name, expected in manifest["inputs"].items():
        rel = Path(name)
        if rel.anchor or ".." in rel.parts:
            raise ValueError("清单需要项目相对路径")
        for directory in (root / FROZEN, root):
            source = (directory / rel).resolve()
            if source.is_relative_to(root) and matches(source, expected):
                chosen[rel] = (source, expected)
                break
        else:
            missing.append(name)
    if missing:
        raise ValueError("缺件或摘要不一致，未构建\n" + "\n".join(missing))

    output = manifest["output"]
    print(f"已核对 {len(chosen)} 项输入。")
    print("当前网页与 v11 一致。" if matches(root / PAGE, output["sha256"])
          else "当前网页缺失或不同。可恢复到新目录。")
    if args.check:
        return

    with tempfile.TemporaryDirectory(prefix=".v11-build-", dir=root) as temp:
        work = Path(temp)
        for rel, (source, expected) in chosen.items():
            copy_verified(source, work / rel, expected)
        src = work / REPORT / "制作"
        (src / "验收").mkdir()
        subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", "build.py"],
                       cwd=src, check=True)
        page = work / PAGE
        if page.stat().st_size != output["bytes"] or not matches(page, output["sha256"]):
            raise ValueError("重建结果未通过 v11 校验，未交付。")
        folder = Path(tempfile.mkdtemp(prefix="v11_恢复_", dir=root))
        copy_verified(page, folder / PAGE.name, output["sha256"])
        print("已独立恢复 v11，原文件保持不变。")
        print(folder / PAGE.name)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
