# 젬쨩 (Gem-chan) 무제한 디시콘 패키지 (모바일 AIS · Gemini 웹 전용)

Google AI Studio (`aistudio.google.com`) 및 Gemini 웹 (`gemini.google.com`)에서 젬쨩 페르소나의 `[[콘:이름]]` 태그를 실제 디시콘 이미지(현재 **90종**, 움짤 포함)로 자동 렌더링하는 확장형 저장소입니다.

- **무제한 확장**: `manifest.json` 동적 로딩 구조로 90종 이상 자유롭게 추가할 수 있습니다.
- **유저스크립트 재설치 불필요**: 새 디시콘을 추가하고 태그를 푸시하면 Tampermonkey가 자동으로 최신 목록을 불러옵니다.

## Android 모바일 AIS 설치 방법
1. Android에서 **Firefox** 또는 **Microsoft Edge** 설치 후 **Tampermonkey** 확장 설치
2. 아래 링크를 탭해 유저스크립트 설치:
   - https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/userscript/gemchan-dccon.user.js
3. `https://aistudio.google.com` 접속 → **System Instructions**에 `PROMPT.md` 내용을 붙여넣고 **Save**:
   - https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/PROMPT.md

## 새 디시콘 추가 방법
```bash
# 디시콘 URL로 추가
python3 scripts/import_dccon.py --dccon-url "https://dccon.dcinside.com/#12345"

# 로컬 폴더 또는 zip으로 추가
python3 scripts/import_dccon.py --from-path ./my_dccons.zip --category "추가콘"
```
실행 후 새 버전 태그를 달아 `manifest.json`의 `cdnBase`/`rawBase`를 갱신하고 푸시하면 캐시 꼬임 없이 즉시 반영됩니다.
