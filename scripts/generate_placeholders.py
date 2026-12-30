#!/usr/bin/env python3
"""Generate clean temporary WebP placeholder stickers for any missing icons in manifest.json."""

import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"
ICONS_DIR = ROOT / "icons"

CATEGORY_STYLE = {
    "자랑·허세·칭찬": ("#FFF3C4", "#F59E0B", "#78350F", "★"),
    "약 올림·장난·메스가키": ("#FCE7F3", "#EC4899", "#831843", "♡"),
    "당황·충격·억울·발뺌": ("#E0F2FE", "#0EA5E9", "#0C4A6E", "?!"),
    "지침·피곤·마무리": ("#EDE9FE", "#8B5CF6", "#4C1D95", "zzz"),
}
DEFAULT_STYLE = ("#F3F4F6", "#6B7280", "#111827", "♪")

FONT_CANDIDATES = [
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc",
]


def load_font(size: int):
    for fp in FONT_CANDIDATES:
        if Path(fp).exists():
            try:
                return ImageFont.truetype(fp, size=size, index=0)
            except Exception:
                continue
    return ImageFont.load_default()


def make_placeholder(name: str, category: str, out_path: Path):
    bg, border, fg, badge = CATEGORY_STYLE.get(category, DEFAULT_STYLE)
    size = 200
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Rounded sticker card
    draw.rounded_rectangle(
        [8, 8, size - 8, size - 8],
        radius=36,
        fill=bg,
        outline=border,
        width=6,
    )

    # Cute top pill
    font_small = load_font(20)
    font_badge = load_font(34)
    font_main = load_font(44 if len(name) <= 3 else 34)

    pill_text = "젬쨩콘 (임시)"
    bbox = draw.textbbox((0, 0), pill_text, font=font_small)
    pw = bbox[2] - bbox[0]
    draw.text(((size - pw) / 2, 24), pill_text, fill=border, font=font_small)

    # Center badge
    bb = draw.textbbox((0, 0), badge, font=font_badge)
    bw = bb[2] - bb[0]
    draw.text(((size - bw) / 2, 56), badge, fill=border, font=font_badge)

    # Main sticker name
    mb = draw.textbbox((0, 0), name, font=font_main)
    mw = mb[2] - mb[0]
    mh = mb[3] - mb[1]
    draw.text(((size - mw) / 2, 118 + (52 - mh) / 2), name, fill=fg, font=font_main)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="WEBP", quality=88, method=6)


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    ICONS_DIR.mkdir(parents=True, exist_ok=True)
    created = 0
    for item in manifest.get("icons", []):
        out = ICONS_DIR / item["file"]
        if not out.exists():
            make_placeholder(item["name"], item.get("category", ""), out)
            created += 1
    print(f"Placeholders created: {created} (total icons in manifest: {len(manifest.get('icons', []))})")


if __name__ == "__main__":
    main()
