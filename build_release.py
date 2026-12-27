# -*- coding: utf-8 -*-
"""配布 zip を作る。

  python build_release.py --version v1.0.0

`Script/` と `docs/` をまとめ、README の絶対 URL を zip 内の相対パスへ書き換える。
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DIST = ROOT / "dist"
PACKAGE = "LensFlare_Su"
SCRIPTS = [
    "LensFlare_Su.anm2",
    "LensFlareObj_Su.obj2",
]
REPO_URL = "https://github.com/Suzukeh/LensFlare_Su"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--version", default="v1.0.0")
    args = parser.parse_args()
    version = args.version

    build = ROOT / "build" / "pkg"
    if build.exists():
        shutil.rmtree(build)
    (build / "Script").mkdir(parents=True)
    (build / "docs").mkdir(parents=True)

    for script in SCRIPTS:
        shutil.copy2(ROOT / "Script" / script, build / "Script" / script)

    for source in (ROOT / "docs").rglob("*"):
        if source.is_file() and source.suffix.lower() in {".md", ".png", ".gif"}:
            target = build / "docs" / source.relative_to(ROOT / "docs")
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)

    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    readme = readme.replace(f"{REPO_URL}/blob/main/docs/", "docs/")
    readme = readme.replace(
        "https://raw.githubusercontent.com/Suzukeh/LensFlare_Su/refs/heads/main/docs/",
        "docs/",
    )
    (build / "README.md").write_text(readme, encoding="utf-8", newline="\n")

    shutil.copy2(ROOT / "LICENSE", build / "LICENSE")

    DIST.mkdir(exist_ok=True)
    zip_path = DIST / f"{PACKAGE}-{version}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(build.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(build).as_posix())

    print(f"{zip_path} ({zip_path.stat().st_size / 1024:.1f} KiB)")
    for path in sorted(build.rglob("*")):
        if path.is_file():
            print(f"  {path.relative_to(build).as_posix()}  {sha256(path)}")


if __name__ == "__main__":
    main()
