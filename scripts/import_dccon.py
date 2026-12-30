#!/usr/bin/env python3
"""
Import DCCON images from:
  1) Local folder or .zip archive (e.g., downloaded from Google Drive)
  2) DCInside DCCON package URL or numeric package_idx (e.g., https://dccon.dcinside.com/#12345)

Features:
  - Unlimited sticker count (30, 100, 300+)
  - Converts static PNG/JPG/WebP -> compact 200x200 WebP (quality 85)
  - Preserves animation for animated GIF/WebP
  - Auto-updates manifest.json and runs sync_prompts.py
"""

import argparse
import hashlib
import io
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path
from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
ICONS_DIR = ROOT / "icons"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}


def slugify_filename(name: str, ext: str = ".webp") -> str:
    # Keep ASCII alphanumerics or produce deterministic short hash for Korean names
    ascii_part = re.sub(r"[^a-zA-Z0-9_-]+", "", name).lower()
    h = hashlib.sha1(name.encode("utf-8")).hexdigest()[:8]
    if ascii_part:
        return f"{ascii_part}_{h}{ext}"
    return f"con_{h}{ext}"


def convert_to_compact_webp(src_bytes: bytes, out_path: Path, max_size: int = 200) -> str:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(io.BytesIO(src_bytes)) as im:
        is_animated = getattr(im, "is_animated", False) and getattr(im, "n_frames", 1) > 1
        if is_animated:
            frames = []
            durations = []
            for frame in ImageSequence.Iterator(im):
                f = frame.convert("RGBA")
                f.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                frames.append(f)
                durations.append(frame.info.get("duration", im.info.get("duration", 80)))
            frames[0].save(
                out_path,
                format="WEBP",
                save_all=True,
                append_images=frames[1:],
                duration=durations,
                loop=im.info.get("loop", 0),
                quality=80,
                method=4,
            )
        else:
            rgba = im.convert("RGBA")
            rgba.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            rgba.save(out_path, format="WEBP", quality=85, method=6)
    return out_path.name


def fetch_dccon_package(url_or_id: str) -> list[tuple[str, bytes]]:
    m = re.search(r"(\d{3,})", url_or_id)
    if not m:
        raise ValueError(f"Could not extract DCCON package ID from: {url_or_id}")
    pkg_idx = m.group(1)

    # Fetch package metadata from DCInside DCCON detail endpoint
    req = urllib.request.Request(
        "https://dccon.dcinside.com/index/package_detail",
        data=urllib.parse.urlencode({"package_idx": pkg_idx}).encode("utf-8"),
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
            "Referer": f"https://dccon.dcinside.com/#{pkg_idx}",
            "X-Requested-With": "XMLHttpRequest",
            "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8", errors="ignore")
    data = json.loads(raw)
    detail = data.get("detail") or []
    if not detail:
        raise RuntimeError(f"No stickers returned for package_idx={pkg_idx}. Response: {raw[:200]}")

    results = []
    for idx, item in enumerate(detail, 1):
        title = (item.get("title") or f"콘{idx}").strip()
        path = item.get("path", "")
        if not path:
            continue
        img_url = f"https://dcimg5.dcinside.com/dccon.php?no={path}"
        img_req = urllib.request.Request(
            img_url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Referer": "https://dccon.dcinside.com/",
            },
        )
        with urllib.request.urlopen(img_req, timeout=20) as img_resp:
            img_bytes = img_resp.read()
        results.append((title, img_bytes))
    return results


def load_from_path(src: Path) -> list[tuple[str, bytes]]:
    results = []
    if src.is_file() and src.suffix.lower() == ".zip":
        with zipfile.ZipFile(src, "r") as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                p = Path(info.filename)
                if p.name.startswith(".") or "__MACOSX" in p.parts:
                    continue
                if p.suffix.lower() in IMAGE_EXTS:
                    results.append((p.stem.strip(), zf.read(info)))
    elif src.is_dir():
        for p in sorted(src.rglob("*")):
            if p.is_file() and not p.name.startswith(".") and p.suffix.lower() in IMAGE_EXTS:
                results.append((p.stem.strip(), p.read_bytes()))
    else:
        raise FileNotFoundError(f"Unsupported source path: {src}")
    return results


def bump_patch(version: str) -> str:
    parts = version.split(".")
    if len(parts) == 3 and all(x.isdigit() for x in parts):
        parts[2] = str(int(parts[2]) + 1)
        return ".".join(parts)
    return "1.0.1"


def main():
    parser = argparse.ArgumentParser(description="Import DCCON stickers into gemchan-dccon")
    parser.add_argument("--dccon-url", action="append", default=[], help="DCInside DCCON URL or package ID (repeatable)")
    parser.add_argument("--from-path", action="append", default=[], help="Local directory or .zip path (repeatable)")
    parser.add_argument("--category", default="추가 디시콘", help="Default category for newly added stickers")
    parser.add_argument("--replace-all", action="store_true", help="Clear existing placeholder icons before importing")
    parser.add_argument("--max-size", type=int, default=200, help="Max width/height in pixels (default: 200)")
    args = parser.parse_args()

    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    existing = {} if args.replace_all else {it["name"]: it for it in manifest.get("icons", [])}

    incoming: list[tuple[str, bytes]] = []
    for u in args.dccon_url:
        incoming.extend(fetch_dccon_package(u))
    for p in args.from_path:
        incoming.extend(load_from_path(Path(p)))

    if not incoming:
        print("No stickers to import. Provide --dccon-url or --from-path.", file=sys.stderr)
        sys.exit(1)

    added, updated = 0, 0
    for name, img_bytes in incoming:
        if name in existing:
            file_name = existing[name]["file"]
            convert_to_compact_webp(img_bytes, ICONS_DIR / file_name, max_size=args.max_size)
            updated += 1
        else:
            # Handle duplicate names gracefully
            unique_name = name
            suffix = 2
            while unique_name in existing:
                unique_name = f"{name}{suffix}"
                suffix += 1
            file_name = slugify_filename(unique_name)
            convert_to_compact_webp(img_bytes, ICONS_DIR / file_name, max_size=args.max_size)
            existing[unique_name] = {
                "name": unique_name,
                "file": file_name,
                "category": args.category,
                "desc": "",
                "aliases": [],
            }
            added += 1

    manifest["icons"] = list(existing.values())
    manifest["version"] = bump_patch(manifest.get("version", "1.0.0"))
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_prompts.py")], check=True)
    print(f"Import complete: updated={updated}, added={added}, total={len(manifest['icons'])}, version={manifest['version']}")


if __name__ == "__main__":
    main()
