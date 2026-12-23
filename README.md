# Shorts Maker

시청 유지율(Retention)에 특화된 IT·임베디드 숏폼(릴스/쇼츠) 자동 제작 파이프라인 (v3.0 · 8-Bit Game & Mascot)

## 폴더 구조

```text
short-maker/
├── sources/          # 원본 강의·기술 자료 전용 폴더 (.html, .md, .txt 등)
├── episodes/         # 에피소드 스토리보드 JSON (epNN_storyboard.json)
├── output/           # 렌더링 완료 MP4 (epNN_shorts.mp4)
├── assets/fonts/     # 로컬 Pretendard / JetBrains Mono 폰트
├── assets/mascot/    # 8비트 칩-로봇 마스코트 스프라이트 (chipbot.png)
├── design_spec.md    # v3.0 마스터 디자인(8비트 게임·마스코트)·유지율 규격서
├── WORKFLOW.md       # Phase 1~3 대화형 제작 워크플로우
├── gen_audio.py      # edge-tts 음성 생성 및 WordBoundary 타이밍 재동기화
├── shorts_stage.html # 1080x1920 60fps 범용 렌더러
└── build_shorts.py   # 원스톱 영상 빌드 스크립트
```

## 실행 방법

1. 원본 강의·참고 자료를 `sources/` 폴더에 넣습니다.
2. 스토리보드 JSON을 작성한 뒤 아래 명령으로 렌더링합니다.

```powershell
.\venv\Scripts\python.exe build_shorts.py --story episodes/ep01_storyboard.json --out output/ep01_shorts.mp4
```
