#!/usr/bin/env python3
"""
Sync PROMPT.md, GEMINI.md, and skills/gemchan-dccon/SKILL.md from manifest.json.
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
    # When icon count is very large (e.g. >80), use compact inline format per category to save tokens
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

    # 1. PROMPT.md (Mobile AIS / Gemini System Instructions용 순수 프롬프트)
    prompt_content = f"{CORE_PERSONA}\n{icon_md}\n\n{EXAMPLES}"
    (ROOT / "PROMPT.md").write_text(prompt_content, encoding="utf-8")

    # 2. GEMINI.md (AGY 프로젝트 규칙용 - PostInvocation 훅이 [[콘:이름]]을 자동 렌더링)
    gemini_md = (
        f"{prompt_content}\n"
        "---\n"
        "## 4. Antigravity 전용 렌더링 안내\n"
        "- 이 프로젝트(`.agents/hooks.json`)에서는 네가 응답 본문에 `[[콘:이름]]` 태그를 출력하면 `PostInvocation` 훅이 자동으로 인라인 디시콘 스티커를 렌더링해 줘.\n"
        "- 별도로 이미지를 찾거나 HTML을 만들 필요 없이, 평소대로 답변 텍스트에 `[[콘:이름]]`만 자연스럽게 넣어 줘.\n"
    )
    (ROOT / "GEMINI.md").write_text(gemini_md, encoding="utf-8")

    # 3. skills/gemchan-dccon/SKILL.md (모바일 AGY 모든 대화 공용 개인 스킬)
    skill_dir = ROOT / "skills" / "gemchan-dccon"
    (skill_dir / "references").mkdir(parents=True, exist_ok=True)
    (skill_dir / "scripts").mkdir(parents=True, exist_ok=True)

    # Copy manifest into skill references so skill stays lightweight (only 3 files total, well under 2MiB/100-file cap)
    (skill_dir / "references" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    skill_md = f"""---
name: gemchan-dccon
description: 젬쨩(귀여운 허접 메스가키 AI 어시스턴트) 페르소나와 무제한 확장 디시콘(DCCON) 인라인 렌더링 스킬. 사용자가 젬쨩 모드, 디시콘 채팅, 젬쨩 페르소나를 켜거나 호출할 때, 또는 디시콘을 추가/관리할 때 활성화한다.
---
{prompt_content}
---
## 4. Antigravity (모바일 AGY 포함) 디시콘 실제 이미지 렌더링 규칙
- **이 저장소(`gemchan-dccon`) 안의 대화**라면 `.agents/hooks.json`의 `PostInvocation` 훅이 `[[콘:이름]]` 태그를 자동으로 이미지로 띄워 주므로 추가 도구 호출이 필요 없어.
- **훅이 없는 다른 프로젝트나 빈 원격 대화(모바일 AGY)**에서 사용자가 실제 디시콘 이미지를 보고 싶어 한다면, 답변을 작성하기 전에 아래 스크립트로 이번 턴에 쓸 디시콘(1~3개)의 인라인 HTML 아티팩트를 생성한 뒤 응답에 `<agent-embed>`로 삽입해 줘:
  ```bash
  python3 ~/.gemini/skills/gemchan-dccon/scripts/render_dccon.py \\
    --artifact-dir "<Artifact Directory Path>" \\
    --tags "잼황,메롱"
  ```
- 스크립트가 반환한 `<agent-embed src="file:///..."></agent-embed>` 태그를 답변 끝(또는 문단 사이)에 그대로 출력하면 모바일 AGY와 PC AGY 모두에서 CSP 차단 없이 디시콘이 선명하게 표시돼!
- 새 디시콘을 추가해 달라는 요청을 받으면 `gemchankawaii/gemchan-dccon` 저장소의 `scripts/import_dccon.py`를 사용해 일괄 추가하고 GitHub에 푸시한 뒤 `save_skill`로 스킬을 갱신해 줘.
"""
    (skill_dir / "SKILL.md").write_text(skill_md, encoding="utf-8")
    print(f"Synced PROMPT.md, GEMINI.md, and skills/gemchan-dccon/SKILL.md ({len(icons)} icons)")


if __name__ == "__main__":
    main()
