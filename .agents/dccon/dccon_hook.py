#!/usr/bin/env python3
"""
Antigravity PostInvocation Hook for Gem-chan DCCONs.
- Dynamically loads manifest.json (supports unlimited 30/100/300+ stickers)
- Parses latest assistant output in transcriptPath (ignoring code blocks)
- Builds a compact Base64 Data URI inline HTML embed in artifactDirectoryPath (CSP-safe on Mobile & Desktop AGY)
- Injects metadata.user_markdown with empty systemMessage (0 extra tokens added to model context)
"""

import base64
import hashlib
import json
import re
import sys
import urllib.request
from pathlib import Path

HOOK_DIR = Path(__file__).resolve().parent
REPO_ROOT = HOOK_DIR.parent.parent
MANIFEST_CANDIDATES = [
    REPO_ROOT / "manifest.json",
    Path.home() / ".gemini" / "dccon" / "manifest.json",
]
CACHE_DIR = Path("/tmp/gemchan-dccon-cache")

TAG_RE = re.compile(r"\[\[콘:([^\]]+)\]\]")
CODE_BLOCK_RE = re.compile(r"```[\s\S]*?```|`[^`]+`")


def load_manifest() -> tuple[dict, Path]:
    for p in MANIFEST_CANDIDATES:
        if p.exists():
            return json.loads(p.read_text(encoding="utf-8")), p.parent
    return {"icons": []}, REPO_ROOT


def build_lookup(manifest: dict) -> dict[str, dict]:
    lookup = {}
    for it in manifest.get("icons", []):
        name = (it.get("name") or "").strip()
        if not name or not it.get("file"):
            continue
        lookup[name] = it
        for alias in it.get("aliases") or []:
            if isinstance(alias, str) and alias.strip():
                lookup[alias.strip()] = it
    return lookup


def collect_strings(obj, out: list[str], depth: int = 0):
    if depth > 8:
        return
    if isinstance(obj, str):
        if "[[콘:" in obj:
            out.append(obj)
    elif isinstance(obj, dict):
        # Skip obvious user/system/prompt-instruction fields when extracting model output
        role = str(obj.get("role") or obj.get("author") or obj.get("type") or "").lower()
        if role in {"user", "system", "user_input", "system_message"}:
            return
        for k, v in obj.items():
            if k in {"systemPrompt", "systemInstruction", "userInput", "lastUserInput", "prompt"}:
                continue
            collect_strings(v, out, depth + 1)
    elif isinstance(obj, list):
        for item in obj:
            collect_strings(item, out, depth + 1)


def extract_latest_assistant_text(transcript_path: str) -> str:
    p = Path(transcript_path)
    if not p.exists():
        return ""
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    for line in reversed(lines[-40:]):
        if "[[콘:" not in line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        found: list[str] = []
        collect_strings(obj, found)
        if found:
            return "\n".join(found)
    return ""


def get_icon_bytes(file_name: str, base_dir: Path, manifest: dict) -> bytes | None:
    local_candidates = [
        base_dir / "icons" / file_name,
        Path.home() / ".gemini" / "dccon" / "icons" / file_name,
        CACHE_DIR / file_name,
    ]
    for lp in local_candidates:
        if lp.exists():
            return lp.read_bytes()

    # Fallback: fetch from CDN/raw and cache locally
    urls = [
        (manifest.get("cdnBase") or "https://cdn.jsdelivr.net/gh/gemchankawaii/gemchan-dccon@main/icons/") + file_name,
        (manifest.get("rawBase") or "https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/icons/") + file_name,
    ]
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for url in urls:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "gemchan-dccon-hook/1.0"})
            with urllib.request.urlopen(req, timeout=6) as resp:
                data = resp.read()
                (CACHE_DIR / file_name).write_bytes(data)
                return data
        except Exception:
            continue
    return None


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
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print("{}")
        return

    transcript_path = payload.get("transcriptPath") or ""
    artifact_dir_str = payload.get("artifactDirectoryPath") or ""
    conv_id = payload.get("conversationId") or "default"
    if not transcript_path or not artifact_dir_str:
        print("{}")
        return

    raw_text = extract_latest_assistant_text(transcript_path)
    if not raw_text:
        print("{}")
        return

    manifest, base_dir = load_manifest()
    lookup = build_lookup(manifest)
    if not lookup:
        print("{}")
        return

    cleaned = CODE_BLOCK_RE.sub("", raw_text)
    selected = []
    seen = set()
    for m in TAG_RE.finditer(cleaned):
        key = m.group(1).strip()
        if key in lookup and lookup[key]["name"] not in seen:
            seen.add(lookup[key]["name"])
            selected.append(lookup[key])
        if len(selected) >= 3:
            break

    if not selected:
        print("{}")
        return

    artifact_dir = Path(artifact_dir_str)
    scratch_dir = artifact_dir / "scratch"
    scratch_dir.mkdir(parents=True, exist_ok=True)
    state_file = scratch_dir / ".dccon_hook_state.json"

    try:
        state = json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
    except Exception:
        state = {}

    sig = hashlib.sha1(raw_text.encode("utf-8")).hexdigest()[:12]
    if state.get(conv_id) == sig:
        print("{}")
        return
    state[conv_id] = sig
    state_file.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")

    items_html = []
    for it in selected:
        img_bytes = get_icon_bytes(it["file"], base_dir, manifest)
        if not img_bytes:
            continue
        b64 = base64.b64encode(img_bytes).decode("ascii")
        mime = mime_for(it["file"])
        label = it["name"]
        items_html.append(
            f'<figure style="margin:0;display:flex;flex-direction:column;align-items:center;gap:4px;">'
            f'<img src="data:{mime};base64,{b64}" alt="{label}" title="{label}" '
            f'style="width:96px;height:96px;object-fit:contain;border-radius:14px;display:block;" />'
            f"</figure>"
        )

    if not items_html:
        print("{}")
        return

    html_path = artifact_dir / f"dccon_{sig}.html"
    html_doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'></head>"
        "<body style='margin:0;padding:4px 0;background:transparent;"
        "display:flex;flex-wrap:wrap;gap:10px;align-items:center;'>"
        + "".join(items_html)
        + "</body></html>"
    )
    html_path.write_text(html_doc, encoding="utf-8")

    file_uri = html_path.resolve().as_uri()
    out = {
        "injectSteps": [
            {
                "systemMessage": {
                    "systemMessage": "",
                    "metadata": {
                        "user_markdown": f'<agent-embed src="{file_uri}"></agent-embed>'
                    },
                }
            }
        ]
    }
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
