# LAST SIGNAL — 작업 규칙

쯔꾸르(RPG Maker) 스타일 2D 탑다운 호러 어드벤처. Python 3.12 + pygame-ce.
진행 이력은 PROGRESS.md (긴 일지 — 필요한 장만 찾아 읽을 것).

## 사용자 결정 (2026-11-26)
- 게임은 파이썬 코드로만 만든다. 돈 드는 것 금지(유료 API·에셋·구독). 무료 도구는 .venv에 설치해 사용 가능.
- 난이도·안내는 v3.4 수준 유지. 안내 문구를 늘리거나 줄이는 변경, 난이도 변경은 사용자에게 먼저 물어본다.
- 완성 범위: (2) 그래픽·음향 업그레이드, (3) 전체 재평가 후 수정, 최종 빌드.
- 완성하면 모든 리소스(소스·assets·data·tools)를 공개 깃허브 저장소 LAST_SIGNAL에 푸시하고,
  빌드 zip은 GitHub Release로 올린 뒤 사용자에게 알린다.

## 게임 정체성 (바꾸지 말 것)
- 핵심: 11초 앞선 무전, 잡음 인간(수신체), 사물함 숨기 + 숨 참기, 잔향 덫, 3종 엔딩.
- 스토리 진실: 진짜 07은 02:16 B-3에서 사망, 플레이어는 최신 재구성체. (PROGRESS.md "2차 개선" 참고)

## 작업 방식
- 한 번에 한 작업. 요청받지 않은 기능 추가·리팩터링 금지.
- 테스트 봇(naiveplay, blindplay) 결과는 버그·막힘 탐지용. 봇에 맞춰 디자인을 바꾸지 않는다.
- 작업 하나 끝날 때마다: systems_test 통과 → 커밋. 실패한 시도는 git으로 되돌리고 다시 한다.
- PROGRESS.md에는 회차마다 짧게(10줄 이내) 추가.

## 명령
- 실행: `.venv\Scripts\python.exe main.py`
- 디버그 시작: `main.py --map central --pos 24,27 --state "{...}"`, 스크린샷: `--headless --frames N --screenshot X.png`
- 시스템 테스트: `.venv\Scripts\python.exe tests\systems_test.py` (전부 PASS)
- 전체 진행 테스트: `tests\playthrough.py`, `tests\ambush_test.py`, `tests\blindplay.py`
- 빌드: `.venv\Scripts\python.exe build.py` (버전은 build.py VERSION, engine/config.py와 맞출 것)

## 기술 규칙
- 맵: `tools/maps/m_*.py` 수정 후 재실행 → `data/maps/*.json`. json 직접 수정 금지.
- DB(아이템·문서·퀘스트·대사): `tools/build_db.py` 수정 후 재실행.
- 그래픽: `tools/art/*` 생성기 → assets/gfx. 오디오: `tools/audio/*` → assets/audio.
- `legacy/`와 원본 Codex 폴더는 읽기 전용.
- 커밋 작성자: `git -c user.name="LAST SIGNAL" -c user.email="noreply@anthropic.com" commit ...`
