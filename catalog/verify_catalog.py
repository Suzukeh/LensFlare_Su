# -*- coding: utf-8 -*-
"""カタログ JSON（通常版・GUIインポート版）と配布 ZIP・画像の整合性を検証する。"""
from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

import xxhash
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
CAT_DIR = ROOT / "catalog"
GUI_JSON = CAT_DIR / "Suzuke.LensFlare_Su.gui-import.json"
RAW_JSON = CAT_DIR / "Suzuke.LensFlare_Su.json"
IMG_DIR = CAT_DIR / "images"


def main() -> None:
    gui_data = json.loads(GUI_JSON.read_text(encoding="utf-8"))
    assert isinstance(gui_data, list) and len(gui_data) == 1, "gui-import.json must be a 1-element JSON array"
    entry = gui_data[0]

    src = entry["installer"]["source"]
    assert "direct" in src and src["direct"] is None, "gui-import.json must include installer.source.direct = null"
    assert src["github"]["owner"] == "Suzukeh"
    assert src["github"]["repo"] == "LensFlare_Su"

    raw_entry = json.loads(RAW_JSON.read_text(encoding="utf-8"))
    assert isinstance(raw_entry, dict), "raw catalog json must be an object"
    assert raw_entry["latest-version"] == entry["latest-version"]

    version = entry["latest-version"]
    zip_path = ROOT / "dist" / f"LensFlare_Su-{version}.zip"
    assert zip_path.is_file(), f"Release zip not found: {zip_path}"
    assert re.match(src["github"]["pattern"], zip_path.name), "zip name does not match github.pattern"

    # 画像存在＆推奨解像度チェック（サムネイル 206x206、説明画像 1280x720）
    for img_group in entry["images"]:
        thumb_path = IMG_DIR / Path(img_group["thumbnail"]).name
        assert thumb_path.is_file() and thumb_path.stat().st_size > 0, f"Missing thumbnail: {thumb_path}"
        assert Image.open(thumb_path).size == (206, 206), f"Thumbnail size must be 206x206, got {Image.open(thumb_path).size}"
        for rel in img_group.get("infoImg", []):
            fpath = IMG_DIR / Path(rel).name
            assert fpath.is_file() and fpath.stat().st_size > 0, f"Missing infoImg: {fpath}"
            assert Image.open(fpath).size == (1280, 720), f"infoImg size must be 1280x720, got {Image.open(fpath).size}"

    # XXH3_128 を配布 ZIP 内の実バイトおよび Script/ 配下と照合
    ver_entries = [v for v in entry["version"] if v["version"] == version]
    assert len(ver_entries) == 1
    with zipfile.ZipFile(zip_path) as zf:
        for fitem in ver_entries[0]["file"]:
            fname = Path(fitem["path"]).name
            zip_member = f"Script/{fname}"
            expected = fitem["XXH3_128"]
            actual_zip = xxhash.xxh3_128_hexdigest(zf.read(zip_member))
            actual_src = xxhash.xxh3_128_hexdigest((ROOT / "Script" / fname).read_bytes())
            assert actual_zip == expected, f"ZIP XXH3_128 mismatch for {fname}: {actual_zip} != {expected}"
            assert actual_src == expected, f"Script/ XXH3_128 mismatch for {fname}: {actual_src} != {expected}"
            print(f"[OK] XXH3_128 verified ({fname}): {expected}")

    print("[OK] gui-import.json array format & direct:null verified")
    print("[OK] catalog images verified")
    print("[OK] github.pattern & release zip verified")
    print("ALL CATALOG CHECKS PASSED")


if __name__ == "__main__":
    main()
