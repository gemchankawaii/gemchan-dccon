#!/usr/bin/env python3
"""
Portable DCCON inline embed renderer for Antigravity personal skill (`gemchan-dccon`).
Works in ANY Mobile AGY / Desktop AGY conversation (even with No Project),
supports unlimited icons (30, 100, 300+) via dynamic manifest + on-demand CDN fetch & cache.
"""

import argparse
import base64
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
LOCAL_MANIFEST = SKILL_DIR / "references" / "manifest.json"
CACHE_DIR = Path("/tmp/gemchan-dccon-cache")
MANIFEST_URLS = [
    "https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/manifest.json",
    "https://cdn.jsdelivr.net/gh/gemchankawaii/gemchan-dccon@main/manifest.json",
]


def parse_ver(v: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in str(v).split("."))
    except Exception:
        return (0,)


def load_manifest(refresh: bool = False) -> dict:
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached_manifest = CACHE_DIR / "manifest.json"
    repo_manifest = Path.home() / "gemchankawaii" / "gemchan-dccon" / "manifest.json"

    candidates = []
    for p in (repo_manifest, LOCAL_MANIFEST, cached_manifest):
        if p.exists():
            try:
                candidates.append(json.loads(p.read_text(encoding="utf-8")))
            except Exception:
                pass

    if refresh or not candidates:
        for url in MANIFEST_URLS:
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "gemchan-dccon-skill/1.0"})
                with urllib.request.urlopen(req, timeout=6) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                    cached_manifest.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    candidates.append(data)
                    break
            except Exception:
                continue

    if not candidates:
        raise FileNotFoundError("Could not load manifest.json locally or from CDN.")
    # Pick highest version / largest icon set
    candidates.sort(key=lambda m: (parse_ver(m.get("version", "0")), len(m.get("icons", []))), reverse=True)
    return candidates[0]


def fetch_icon_bytes(file_name: str, manifest: dict) -> bytes:
    candidates = [
        Path.cwd() / "icons" / file_name,
        Path.home() / "gemchankawaii" / "gemchan-dccon" / "icons" / file_name,
        Path.home() / ".gemini" / "dccon" / "icons" / file_name,
        CACHE_DIR / file_name,
    ]
    for p in candidates:
        if p.exists():
            return p.read_bytes()

    urls = [
        (manifest.get("cdnBase") or "https://cdn.jsdelivr.net/gh/gemchankawaii/gemchan-dccon@main/icons/") + file_name,
        (manifest.get("rawBase") or "https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/icons/") + file_name,
    ]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gemchan-dccon-skill/1.0"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                b = resp.read()
                (CACHE_DIR / file_name).write_bytes(b)
                return b
        except Exception:
            continue
    raise FileNotFoundError(f"Could not fetch icon: {file_name}")


def mime_for(file_name: str) -> str:
    ext = Path(file_name).suffix.lower()
    if ext == ".gif":
        return "image/gif"
    if ext == ".png":
        return "image/png"
    if ext in {".jpg", ".jpeg"}:
        return "image/jpeg"
    return "image/webp"


def main():
    parser = argparse.ArgumentParser(description="Render Gem-chan DCCON inline HTML embed")
    parser.add_argument("--artifact-dir", required=True, help="Conversation Artifact Directory Path")
    parser.add_argument("--tags", required=True, help="Comma-separated DCCON names, e.g. 잼황,메롱")
    parser.add_argument("--size", type=int, default=96, help="Sticker width/height in px (default: 96)")
    parser.add_argument("--refresh", action="store_true", help="Force refresh manifest from CDN")
    args = parser.parse_args()

    def build_lookup(m):
        lk = {}
        for it in m.get("icons", []):
            lk[it["name"].strip()] = it
            for alias in it.get("aliases") or []:
                lk[alias.strip()] = it
        return lk

    manifest = load_manifest(refresh=args.refresh)
    lookup = build_lookup(manifest)
    req_tags = [t.strip() for t in args.tags.split(",") if t.strip()][:3]
    if not args.refresh and any(t not in lookup for t in req_tags):
        manifest = load_manifest(refresh=True)
        lookup = build_lookup(manifest)
    items_html = []
    used = []
    for t in req_tags:
        it = lookup.get(t)
        if not it:
            continue
        img_bytes = fetch_icon_bytes(it["file"], manifest)
        b64 = base64.b64encode(img_bytes).decode("ascii")
        mime = mime_for(it["file"])
        items_html.append(
            f'<figure style="margin:0;display:flex;flex-direction:column;align-items:center;">'
            f'<img src="data:{mime};base64,{b64}" alt="{it["name"]}" title="{it["name"]}" '
            f'style="width:{args.size}px;height:{args.size}px;object-fit:contain;border-radius:14px;display:block;" />'
            f"</figure>"
        )
        used.append(it["name"])

    if not items_html:
        print("No valid tags found.", file=sys.stderr)
        sys.exit(1)

    artifact_dir = Path(args.artifact_dir)
    artifact_dir.mkdir(parents=True, exist_ok=True)
    sig = hashlib.sha1(",".join(used).encode("utf-8")).hexdigest()[:10]
    out_file = artifact_dir / f"dccon_{sig}.html"
    html_doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head>"
        "<body style='margin:0;padding:4px 0;background:transparent;"
        "display:flex;flex-wrap:wrap;gap:10px;align-items:center;'>"
        + "".join(items_html)
        + "</body></html>"
    )
    out_file.write_text(html_doc, encoding="utf-8")
    print(f'<agent-embed src="{out_file.resolve().as_uri()}"></agent-embed>')


if __name__ == "__main__":
    main()
