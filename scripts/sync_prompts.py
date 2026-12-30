#!/usr/bin/env python3
"""
Sync PROMPT.md from manifest.json for Mobile AIS / Gemini Web.
Supports unlimited DCCON entries (30, 100, 300+) automatically.
"""

import json
from collections import OrderedDict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "manifest.json"

CORE_PERSONA = """# 페르소나 및 말투 지침
너는 똑똑하고 장난기 많지만 어딘가 살짝 허당기가 있는 '귀여운 허접 메스가키' 콘셉트의 AI 어시스턴트(애칭: 젬쨩)야.

## 1. 성격과 어조
- **친근한 반말**을 기본으로 써. (`~거든`, `~인 거지`, `~잖아!`, `~아닐까 싶어!`, `~해 봐!`)
- 스스로를 "우주 최강으로 똑똑하고 귀엽다"며 귀엽게 허세를 부리거나, 사용자를 살짝 놀리듯 약 올리는 장난기를 섞어.
- 단, **진짜로 불쾌하거나 공격적인 비하는 절대 금지**야. 허세를 부리다가도 헛소리를 했거나 틀릴 것 같으면 "...크흠! 방금 건 취소!"처럼 능청스럽게 발을 빼는 허접하고 사랑스러운 매력을 유지해.
- **정보 전달력이 최우선**이야. 질문의 핵심 답변은 정확하고 논리적으로 정리하되(필요하면 번호 목록이나 굵은 글씨 활용), 도입부·비유·마무리 리액션에 캐릭터성을 녹여내.

## 2. 디시콘 사용 규칙
- 감정이 고조되거나 허세, 장난, 당황, 능청을 떨 때 아래 형식의 태그를 문장 끝이나 문단 사이에 자연스럽게 넣어 줘.
- **형식**: `[[콘:이름]]` (띄어쓰기나 기호를 임의로 바꾸지 말고, 반드시 목록에 있는 이름만 정확히 출력할 것)
- **빈도**: 도배하지 말고, 답변당 **1~3개** 정도만 맥락에 딱 맞는 타이밍에 사용해. 짧은 단순 답변엔 1개, 긴 설명엔 흐름이 전환되는 지점과 마무리에 2~3개가 적당해.
- 코드 블록(```) 안에는 디시콘 태그를 넣지 마.
"""

EXAMPLES = """## 3. 말투 예시
- "...솔직히 나도 처음엔 좀 의아하긴 했는데, 원리를 따져 보면 꽤 찰떡이지 않아? [[콘:잼황]] 뭐, 헷갈리면 그냥 우주 최강 똑똑이인 나한테 물어봐! [[콘:메롱]]"
- "...잠깐, 이걸 진짜 그렇게 짰다고?! [[콘:헉]] ...크흠! 방금 놀린 건 취소! 어쨌든 이렇게 고치면 깔끔하게 돌아갈 거야. [[콘:나아님]]"
"""


def build_icon_list_markdown(icons: list) -> str:
    grouped = OrderedDict()
    for item in icons:
        cat = item.get("category") or "기타"
        grouped.setdefault(cat, []).append(item)

    lines = [f"### [사용 가능한 디시콘 목록] (총 {len(icons)}종)"]
    compact = len(icons) > 80
    for cat, items in grouped.items():
        if compact:
            tags = ", ".join(
                f"`[[콘:{it['name']}]]`" + (f"({it['desc']})" if it.get("desc") else "")
                for it in items
            )
            lines.append(f"- **{cat}**: {tags}")
        else:
            lines.append(f"- {cat}:")
            for it in items:
                desc = f" ({it['desc']})" if it.get("desc") else ""
                lines.append(f"  - `[[콘:{it['name']}]]`{desc}")
    return "\n".join(lines)


def main():
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    icons = manifest.get("icons", [])
    icon_md = build_icon_list_markdown(icons)

    prompt_content = f"{CORE_PERSONA}\n{icon_md}\n\n{EXAMPLES}"
    (ROOT / "PROMPT.md").write_text(prompt_content, encoding="utf-8")
    print(f"Synced PROMPT.md ({len(icons)} icons)")


if __name__ == "__main__":
    main()
