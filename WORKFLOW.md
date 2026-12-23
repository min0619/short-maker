# IT·임베디드 숏폼(릴스/쇼츠) 대화형 제작 워크플로우 (v3.0 · 8-Bit Game & Mascot)

> 향후 경량 모델 세션에서도 이 문서와 `design_spec.md`만 읽고 동일한 **8비트 레트로 게임 + 마스코트 해설자(`CHIP-BOT`)** 품질로 숏폼을 자동 제작할 수 있도록 정리한 실행 지침서입니다.

---

## 0. 폴더 구조 & 핵심 파일

| 경로 | 역할 |
|---|---|
| `sources/` | 강의·기술 원고 자료 전용 폴더 (`.html`, `.md`, `.txt` 등 모든 원본 자료를 이곳에 투입) |
| `assets/mascot/` | 채널 공식 8비트 칩-로봇 마스코트 스프라이트 (`chipbot.png`) |
| `episodes/` | 에피소드 스토리보드 JSON 저장 폴더 (`epNN_storyboard.json`) |
| `output/` | 최종 렌더링 MP4 저장 폴더 (`epNN_shorts.mp4`) |
| `tmp_preview/` | 렌더링 완료 후 자동 저장되는 대표 씬 스크린샷 2장 (레이아웃 검수용) |
| `design_spec.md` | v3.0 마스터 디자인(8비트 게임·마스코트 RPG 대화창)·유지율·JSON 스키마 규격서 |
| `gen_audio.py` | `edge-tts` (`ko-KR-InJoonNeural`, 기본 `+5%` / 고속 `+15%`, `+0Hz`) 음성 생성 및 WordBoundary 실측 타이밍 재동기화 |
| `shorts_stage.html` | `1080×1920` 60fps 범용 렌더러 (`window.__STORYBOARD__` 동적 렌더링, `dark-mint-pixel` 8비트 게임 UI + `CHIP-BOT` 마스코트 연출 지원) |
| `build_shorts.py` | 원스톱 빌드 스크립트 (`gen_audio` → Playwright 60fps 캡처 → FFmpeg 병합 → `ffprobe` 검증) |

---

## [Phase 1] 사용자가 "스타트"라고 입력하면 실행 (자료 분석 → 주제 3~5개 제안)

1. **`sources/` 하위 폴더의 강의 자료**(`.html`, `.md`, `.txt` 등)와 기존 **`episodes/*_storyboard.json`**을 스캔합니다.
   - 새 스토리보드의 `episode.source` 필드는 반드시 `sources/<파일명>` 형식으로 기록합니다.
2. 기존 에피소드와 겹치지 않으면서 **입문자가 끝까지 볼 만한 핵심 주제 3~5가지**를 추출해 아래 형식으로 제안합니다.
   - `[번호] 주제 제목`
   - `0~3초 훅(오픈 루프 한 줄)` / `8초 반전(리훅) 포인트` / `후반부 실전 결론`
3. 주제를 임의로 결정하지 말고 반드시 아래 문장으로 사용자 선택을 기다립니다.
   > **"몇 번 주제로 진행할까요? (수정하고 싶은 포인트가 있으면 함께 말씀해 주세요)"**

---

## [Phase 2] 사용자가 주제를 선택하면 실행 (유지율 대본 설계 → 제작 확인)

선택된 주제로 아래 **v3.0 8비트 게임 · 마스코트 해설자 규칙**과 `design_spec.md` 스키마를 100% 준수해 `episodes/epNN_storyboard.json` 초안을 작성합니다.

### 2.1 길이 · 템포 · 마스코트 · 컴포넌트 규칙
- **전체 규격:** `schema_version: "3.0"`, `fps: 60`, `1080×1920`, `theme: "dark-mint-pixel"`, `voice.rate: "+5%"`(여유로운 해설 기본; 고속형은 `"+15%"`)
- **전체 길이:** 기본 고속 리텐션 **32~38초** 또는 이론 심화 해설 **45~58초**(쇼츠 60초 이내), **8~9개 씬** (`s01`~`s09`)
- **마스코트 해설자(`CHIP-BOT`) 연출 필수 지정:**
  - 최상위 `episode.mascot`: `{ "name": "CHIP-BOT", "sprite": "assets/mascot/chipbot.png", "style": "8bit-rpg" }`
  - 각 씬 `scene.mascot`: 씬 역할에 맞는 `mood`(`question` / `alert` / `explain` / `talk` / `celebrate`)와 선택적 8비트 감정 말풍선 `bubble`(`"?"`, `"!"`, `"CPU"`, `"OK"` 등 ≤4자)을 지정해 마스코트가 RPG 대화창 옆에서 직접 설명하는 흐름을 연출
- **컴포넌트 교차 배치:** 5종(`hook_card`, `stack_diagram`, `versus_card`, `flow_card`, `summary_card`) + 필요 시 `robot_demo` 중 선택하되, **인접 씬에서 같은 `component.type` 연속 사용 금지**
- **텍스트 밀도 & 어조 제한:**
  - `headline.text`: 10자 이내 1줄, 민트 강조(`accent`) 1~2개만
  - `chips`: 2~3개(각 8자 이내), `tone: "accent"` 최대 1개
  - 카드 내부 서술형 줄글 금지(키워드·아이콘·도식만 사용)
  - `narration[].text`: **1문장 12~18자 구어체** (RPG 대화창 1~2줄 가독성 유지), 씬당 1~3줄
  - 발음 교정이 필요한 영문/약어는 `narration[].tts`에 한글 발음을 기입하며 **화면 `text`와 어절 수를 정확히 일치**시킬 것 (예: `"AI 추론"` ↔ `"에이아이 추론"`)
  - **금지 표현:** *"정리하면"*, *"지금까지"*, *"구독"*, *"좋아요"*, 설교형 문구(*"외울 이론이 아녜요"*), 억지 비유(*"장애 지도"*) 금지. 실무 표준 용어 사용(*"메모리 보호"* 등)
  - 씬당 민트 강조 총합(`headline.accent` + accent 칩 + `summary_card.line.accent`) ≤ 2
  - 핵심 애니메이션 리빌은 가급적 어절 Cue(`{ "line": 0, "word": 2 }`)를 사용해 TTS 실측 타이밍과 자동 동기화

### 2.2 초반 이탈 방지 & 이론 심화 구성
1. **`s01` [구체적 예시 훅 + 오픈 루프] (`phase: "hook"`, `mascot.mood: "question"`)**
   - 추상적 나열 대신 구체적 실무·기기 시나리오(예: 자율주행 로봇 등)로 흥미 유발. 이전 편 의존 표현 금지.
2. **`s02` [필요성 부각 · 오해 깨기] (`phase: "myth"`, `mascot.mood: "alert"`)**
   - 흔한 오해를 깨거나 핵심 기술이 왜 꼭 필요한지 대비 구도로 제시.
3. **`s03~s08` [핵심 이론 원리 시각화] (`phase: "core"` / `"rehook"` / `"conclusion"`, `mascot.mood: "explain"`)**
   - 씬당 개념 1개씩 **"왜 필요한지 → 어떻게 동작하는지"**를 2~3문장으로 명확히 설명. 레지스터 주소·어셈블리·비트연산·EL0/EL1·`volatile` 등 과도한 저수준 디테일은 제외하되, 카드 서브라벨·하단 칩에 실제 커널/시스템 심볼(`CFS`, `MMU`, `VFS`, `IRQ` 등)을 시각적으로 노출.
4. **`s09` [핵심 역할 요약 엔딩] (`phase: "summary"`, `mascot.mood: "celebrate"`)**
   - 이탈 신호 표현(*"정리하면"*, *"구독"*) 없이 주제의 핵심 역할/구조를 명쾌하게 한눈에 요약하며 마무리.

### 2.3 사용자 확인 절차
- `episodes/epNN_storyboard.json` 작성 후, 아래 항목을 표로 요약해 보여줍니다.
  - 씬 ID / 예상 시간 구간 / `phase` / 마스코트 `mood` / 컴포넌트 타입 / 헤드라인 / 내레이션 전문
- 반드시 **"이 구성으로 영상을 렌더링할까요?"**라고 최종 확인을 받고 승인을 기다립니다.

---

## [Phase 3] 사용자가 제작을 승인하면 실행 (렌더링 & 검증)

1. 프로젝트 가상환경 Python(또는 `python`)으로 아래 명령을 실행합니다.
   ```powershell
   .\venv\Scripts\python.exe build_shorts.py --story episodes/epNN_storyboard.json --out output/epNN_shorts.mp4
   ```
   *(가상환경이 활성화된 경우 `python build_shorts.py --story episodes/epNN_storyboard.json --out output/epNN_shorts.mp4`)*
2. 빌드 완료 후 아래 항목을 검증해 보고합니다.
   - **`ffprobe` 결과:** 해상도 `1080×1920`, 프레임레이트 `60fps`, `yuv420p` / `aac 192k`, 쇼츠 60초 이내(고속형 32~38초 / 심화형 45~58초) 충족 여부
   - **스테이지 검증:** `window.stage.errors` (R1~R15) 여부, 폰트(`Pretendard`, `JetBrains Mono`) 및 마스코트(`assets/mascot/chipbot.png`) 로드 여부
   - **`tmp_preview/` 스크린샷 2장 점검:** `read_file`로 이미지를 직접 열어 8비트 배경·마스코트 픽셀 선명도, RPG 대화창 자막 정렬, 칩 중앙 정렬, 카드 여백, 하단 안전 구역(`y≤1640`) 침범 여부를 시각적으로 확인하고 결과를 보고합니다.
3. 시각적 결함이나 타이밍 어긋남이 발견되면 스토리보드를 미세 조정해 재렌더링한 뒤 최종 결과를 보고합니다.
