# 젬쨩 (Gem-chan) 무제한 디시콘 패키지

모바일 AIS (`aistudio.google.com`), 모바일 Gemini 웹 (`gemini.google.com`), 그리고 Antigravity (모바일 AGY / PC AGY)에서 젬쨩 페르소나의 `[[콘:이름]]` 태그를 실제 디시콘 이미지로 자동 렌더링하는 확장형 저장소입니다.

- **무제한 확장**: `manifest.json` 동적 로딩 구조라 30개 제한 없이 50개, 100개, 300개+까지 자유롭게 추가할 수 있습니다.
- **유저스크립트 재설치 불필요**: 새 디시콘을 추가하고 푸시하면 모바일 AIS 유저스크립트가 자동으로 최신 목록을 불러옵니다.

## 1. Android 모바일 AIS 원클릭 설치
1. Android에서 **Firefox**, **Edge Canary**, 또는 **Lemur Browser** 설치 후 **Tampermonkey** 확장 설치
2. 아래 링크를 탭해 유저스크립트 설치:
   - https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/userscript/gemchan-dccon.user.js
3. `https://aistudio.google.com` 접속 → **System Instructions**에 `PROMPT.md` 내용을 붙여넣고 **Save**

## 2. 모바일 AGY 사용법
- **전용 프로젝트 모드**: Antigravity Mobile에서 `gemchankawaii/gemchan-dccon` 프로젝트를 선택해 대화하면 `GEMINI.md`와 `.agents/hooks.json`(`PostInvocation` 훅)이 자동 동작합니다.
- **어디서나 쓰는 개인 스킬 모드**: 계정에 등록된 `gemchan-dccon` 스킬을 통해 빈 대화(프로젝트 없음)나 다른 저장소에서도 바로 호출할 수 있습니다.

## 3. 새 디시콘 추가 방법 (30개 이상 무제한)
```bash
# 디시콘 URL로 추가 (여러 개 동시 가능)
python3 scripts/import_dccon.py --dccon-url "https://dccon.dcinside.com/#12345"

# 로컬 폴더 또는 Google Drive에서 받은 zip으로 추가
python3 scripts/import_dccon.py --from-path ./my_dccons.zip --category "추가콘"
```
실행 후 `git add . && git commit -m "Add DCCONs" && git push` 하면 모바일 AIS와 AGY에 자동 반영됩니다.
