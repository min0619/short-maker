# IT·임베디드 숏폼(릴스/쇼츠) 대화형 제작 워크플로우 (v2.1)

> 향후 경량 모델 세션에서도 이 문서와 `design_spec.md`만 읽고 동일한 시청 유지율(Retention) 품질로 숏폼을 자동 제작할 수 있도록 정리한 실행 지침서입니다.

---

## 0. 폴더 구조 & 핵심 파일

| 경로 | 역할 |
|---|---|
| `sources/` | 강의·기술 원고 자료 전용 폴더 (`.html`, `.md`, `.txt` 등 모든 원본 자료를 이곳에 투입) |
| `episodes/` | 에피소드 스토리보드 JSON 저장 폴더 (`epNN_storyboard.json`) |
| `output/` | 최종 렌더링 MP4 저장 폴더 (`epNN_shorts.mp4`) |
| `tmp_preview/` | 렌더링 완료 후 자동 저장되는 대표 씬 스크린샷 2장 (레이아웃 검수용) |
| `design_spec.md` | v2.1 마스터 디자인·유지율·컴포넌트·JSON 스키마 규격서 |
| `gen_audio.py` | `edge-tts` (`ko-KR-InJoonNeural`, `+15%`, `+0Hz`) 음성 생성 및 WordBoundary 실측 타이밍 재동기화 |
| `shorts_stage.html` | `1080×1920` 60fps 범용 렌더러 (`window.__STORYBOARD__` 동적 렌더링, 하드코딩 금지) |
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

선택된 주제로 아래 **v2.1 시청 유지율 극대화 규칙**과 `design_spec.md` 스키마를 100% 준수해 `episodes/epNN_storyboard.json` 초안을 작성합니다.

### 2.1 길이 · 템포 · 컴포넌트 규칙
- **전체 길이:** 실제 오디오 기준 **32~38초** (`schema_version: "2.1"`, `fps: 60`, `1080×1920`, `theme: "dark-mint"`)
- **씬 수 & 전환:** **8~9개 씬** (`s01`~`s09`), 씬당 **3.0~4.5초** 고속 전환
- **컴포넌트 교차 배치:** 5종(`hook_card`, `stack_diagram`, `versus_card`, `flow_card`, `summary_card`) 중 선택하되, **인접 씬에서 같은 `component.type` 연속 사용 금지**
  - 예: `hook_card(pair)` → `hook_card(single)` 연속 대신, 2씬 MYTH에 `hook_card(single)`을 쓸 경우 1씬은 `versus_card`를 쓰거나, 1씬 `hook_card(pair)` 후 2씬 `versus_card`(오해 vs 진실) → 3씬 `hook_card(single)` 등으로 교차 배치하여 같은 타입 연속 사용을 피할 것!
  - *(주의: 만약 0~3.5s `hook_card(pair)` 바로 뒤에 3.5~8.5s `hook_card(single)`이 필요하다면, 1씬을 `versus_card` 또는 `flow_card`로 두거나 `hook_card` 중복 규칙 위반 여부를 반드시 확인)*
- **텍스트 밀도 제한:**
  - `headline.text`: 10자 이내 1줄, 민트 강조(`accent`) 1~2개만
  - `chips`: 2~3개(각 8자 이내), `tone: "accent"` 최대 1개
  - 카드 내부 서술형 줄글 금지(키워드·아이콘·도식만 사용)
  - `narration[].text`: **1문장 12~20자 구어체**, 씬당 1~3줄
  - 발음 교정이 필요한 영문/약어는 `narration[].tts`에 한글 발음을 기입하며 **화면 `text`와 어절 수를 정확히 일치**시킬 것 (예: `"LED 켜는 법"` ↔ `"엘이디 켜는 법"`)
  - 씬당 민트 강조 총합(`headline.accent` + accent 칩 + `summary_card.line.accent`) ≤ 2
  - 핵심 애니메이션 리빌은 가급적 어절 Cue(`{ "line": 0, "word": 2 }`)를 사용해 TTS 실측 타이밍과 자동 동기화

### 2.2 초반 8초 이탈 방지 & 38초 리텐션 구조
1. **`0~3.5초` [Hook + 오픈 루프] (`phase: "hook"`)**
   - 정답 스포일러 절대 금지. 후반부 결론이 궁금해지는 질문·대결 구도 제시.
2. **`3.5~8.5초` [1차 리훅 · 오해 깨기] (`phase: "myth"`)**
   - 8초 직전에 흔한 오해를 부정하고 취소선(`MYTH` → `reveal`)으로 1차 반전 공개.
3. **`8.5~20초` [핵심 원리 고속 시각화 · 3~4씬] (`phase: "core"`)**
   - 씬당 개념 1개만 다룸. 레지스터 주소·어셈블리·비트연산·EL0/EL1·`volatile` 등 깊은 디테일 제외.
   - 1문장 12~20자 구어체로 속도감 유지.
4. **`20~24초` [2차 리훅 · 구체적 사례/실무 전환] (`phase: "rehook"` 또는 `"core"`)**
   - 실제 상황·동작 흐름·실무 비교 예시로 시선 환기.
5. **`24~33초` [결정적 결론 · 실전 선택 기준] (`phase: "conclusion"` 또는 `"core"`)**
   - 초반 오픈 루프를 명확히 회수하고 1줄 실전 선택 공식 제시.
6. **`33~38초` [이탈 신호 없는 엔딩] (`phase: "summary"`)**
   - **금지어:** *"정리하면"*, *"지금까지"*, *"구독"*, *"좋아요"*, *"마무리"* 등 시청 이탈 신호 표현 절대 금지.
   - 짧은 펀치라인, 양자택일 댓글 질문, 또는 1씬으로 자연스럽게 이어지는 루프 엔딩으로 즉시 종료.

### 2.3 사용자 확인 절차
- `episodes/epNN_storyboard.json` 작성 후, 아래 항목을 표로 요약해 보여줍니다.
  - 씬 ID / 예상 시간 구간 / `phase` / 컴포넌트 타입 / 헤드라인 / 내레이션 전문
- 반드시 **"이 구성으로 영상을 렌더링할까요?"**라고 최종 확인을 받고 승인을 기다립니다.

---

## [Phase 3] 사용자가 제작을 승인하면 실행 (렌더링 & 검증)

1. 프로젝트 가상환경 Python(또는 `python`)으로 아래 명령을 실행합니다.
   ```powershell
   .\venv\Scripts\python.exe build_shorts.py --story episodes/epNN_storyboard.json --out output/epNN_shorts.mp4
   ```
   *(가상환경이 활성화된 경우 `python build_shorts.py --story episodes/epNN_storyboard.json --out output/epNN_shorts.mp4`)*
2. 빌드 완료 후 아래 항목을 검증해 보고합니다.
   - **`ffprobe` 결과:** 해상도 `1080×1920`, 프레임레이트 `60fps`, `yuv420p` / `aac 192k`, 실측 길이 **32~38초** 충족 여부
   - **스테이지 검증:** `window.stage.errors` (R1~R14) 0건 여부 및 폰트(`Pretendard`, `JetBrains Mono`) 로드 여부
   - **`tmp_preview/` 스크린샷 2장 점검:** `read_file`로 이미지를 직접 열어 폰트 깨짐, 자막 겹침, 칩 중앙 정렬, 카드 여백, 하단 안전 구역(`y≤1640`) 침범 여부를 시각적으로 확인하고 결과를 보고합니다.
3. 만약 실측 오디오 길이가 32~38초를 벗어나거나 시각적 결함이 발견되면, 스토리보드를 미세 조정해 재렌더링한 뒤 최종 결과를 보고합니다.
