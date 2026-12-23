# Shorts Master Design & Retention Spec · `dark-mint-pixel` v3.0

> 시청 유지율(Retention)에 특화된 IT·임베디드 숏폼(릴스/쇼츠) 시리즈 전 편(EP01 ~ EPNN)이 공유하는 **마스터 디자인·유지율 규격서**.
> v3.0에서는 채널 공식 8비트 칩-로봇 마스코트(`assets/mascot/chipbot.png`)의 컬러·도트 감성을 계승해 **8비트 레트로 게임 UI + 마스코트 해설자(RPG 대화창)** 콘셉트로 전면 고도화했다. (기존 `v2.1` / `v1.0` `dark-mint` 에피소드 하위 호환 유지)

| 항목 | 값 |
|---|---|
| 규격 버전 | `schema_version: "3.0"` (v2.1 / v1.0 하위 호환) · 기본 테마 **`dark-mint-pixel`** |
| 마스코트 자산 | `assets/mascot/chipbot.png` (`CHIP-BOT`, 8비트 픽셀 칩-로봇 해설자) |
| 캔버스 | `1080 × 1920` px, 9:16, **60fps 고정** |
| 길이 & 템포 | 기본 고속 리텐션 **32~38초** 또는 심화 이론 해설 **45~58초**(쇼츠 60초 이내), **8~9개 씬** |
| 입력 데이터 | `episodes/epNN_storyboard.json` (본 문서 §6·부록 B 스키마 100% 준수) |
| 출력 템플릿 | `shorts_stage.html` — **에피소드 텍스트 하드코딩 금지**, JSON만 바꾸면 어떤 편이든 렌더 |
| 기본 음성 | `edge-tts` 남성 음성 **`ko-KR-InJoonNeural`**, `rate="+5%"` (고속형 `+15%`), `pitch="+0Hz"` |
| 좌표 단위 | 모든 수치는 캔버스 절대 px. 컴포넌트 내부는 **카드 로컬 좌표**(카드 좌상단 = `0,0`) |
| 시간 단위 | 초(s). `scene.start/end`만 에피소드 절대 시간, 씬 내부 모든 시간은 **씬 상대 시간** |

```mermaid
flowchart LR
  A["sources/ 강의 자료"] --> B["Phase 1~2: 주제 선정 + epNN_storyboard.json (v3.0 + mascot)"]
  B --> C["gen_audio.py: edge-tts + WordBoundary 실측 재동기화"]
  C --> D["shorts_stage.html: 8-bit Pixel Stage + Mascot Presenter + 60fps 렌더"]
  D --> E["build_shorts.py: Playwright 캡처 + FFmpeg 60fps 병합 + ffprobe 검증"]
```

---

## 1. 캔버스 & 세이프존 (v3.0 · 8-Bit Game Stage + Mascot RPG Dialogue)

릴스/쇼츠 플랫폼 UI(하단 캡션·버튼, 우측 아이콘 레일)에 가려지지 않도록 **모든 게임 HUD·도식·마스코트·RPG 대화창은 `y ≤ 1640` 안전 구역 안에만** 배치한다.

```
y=0     ┌──────────────────── 1080 ────────────────────┐
        │   [8-BIT PCB CIRCUIT & DOT TILE BACKGROUND]  │
y=104   │   ■ STAGE 02 · HOOK             QUEST 01/09  │ eyebrow HUD (h48)
y=164   │   한 보드의 비밀                              │ headline (h132, 픽셀 그림자)
y=320   │   ╔═══════ PIXEL CARD 940×830 (notched) ═══╗ │
        │   ║                                        ║ │
        │   ║         component (6종 중 1)           ║ │
        │   ║                                        ║ │
y=1150  │   ╚════════════════════════════════════════╝ │
y=1182  │      [chip]    [chip]    [chip]              │ pixel chips (h76, 하드 섀도우)
y=1296  │   ┌─[CHIP-BOT]─────────────────────────────┐ │
        │   │ ┌──────┐  자율 로봇이 [모터를] 제어하고, │ │ Z_MASCOT (196×196)
        │   │ │ 👾   │  (1줄/최대2줄 RPG 대화 자막)   │ │ + Z_DIALOGUE RPG 대화창
y=1566  │   └─┴──────┴────────────────────────────▼──┘ │ (y 1296–1566)
y=1596  │   [■■■][■■■][■■■][   ][   ][   ]  XP BAR h18 │ 8비트 세그먼트 진행 게이지
y=1640  ├──────────────────────────────────────────────┤
        │                                              │ ← 플랫폼 하단 UI 존: 텍스트 금지
y=1920  └──────────────────────────────────────────────┘
          x=70                                  x=1010
```

| 영역 ID | x | y | w | h | 용도 |
|---|---|---|---|---|---|
| `Z_EYEBROW` | 70 | 104 | 940 | 48 | 상단 게임 HUD (`STAGE · KEYWORD` + 우측 `QUEST 01/09`) |
| `Z_HEADLINE` | 70 | 164 | 940 | 132 | 헤드라인 (≤10자, 1줄, 픽셀 하드 드롭 섀도우) |
| `Z_CARD` | 70 | 320 | 940 | 830 | 8비트 노치 코너 컴포넌트 카드 (서술형 줄글 금지) |
| `Z_CHIPS` | 70 | 1182 | 940 | 76 | 8비트 픽셀 배지 칩 2~3개 (중앙 고정 배치, idle 0.28 → Cue 시 팝) |
| `Z_MASCOT` | 88 | 1332 | 196 | 196 | **마스코트 해설자(`assets/mascot/chipbot.png`)** 슬롯 (`image-rendering: pixelated`, 발화 연동 바운스·감정 말풍선) |
| `Z_DIALOGUE` | 70 | 1296 | 940 | 270 | **8비트 RPG 대화창** (좌측 마스코트 슬롯 + 우측 `x=304..990` 키네틱 자막 + 상단 `CHIP-BOT` 네임플레이트 + 우하단 깜빡이는 `▼`) |
| `Z_PROGRESS` | 70 | 1596 | 940 | 18 | 8비트 게임 세그먼트 XP/HP 진행 게이지 (`episode.show_progress`) |
| `Z_UNSAFE_BOTTOM` | 0 | 1640 | 1080 | 280 | **텍스트·도식 금지** (플랫폼 하단 UI 존, 8비트 배경만) |

- 콘텐츠 가로 세이프 폭: `x 70 – 1010` (폭 `940px`, 좌우 대칭 여백 `70px`).
- v2.1의 플로팅 자막을 v3.0에서는 **마스코트 해설자가 직접 말하는 RPG 대화창(`Z_DIALOGUE`)**으로 통합하되, 하단 안전선(`y=1640`) 위 배치를 엄수한다.

### 1.1 8비트 게임 배경 레이어 (z-index 순)

| z | 레이어 | 규격 |
|---|---|---|
| 0 | 콘솔 베이스 | 전체 `#0e1214` (마스코트 배경과 동일 톤) |
| 1 | 8비트 도트 타일맵 | `image-rendering: pixelated`. `32×32px` 픽셀 격자(`#141c1d` 바탕 + `4×4px` 정사각형 도트 `#253434`). 하단 `y > 1640`으로 자연 페이드 |
| 2 | 픽셀 PCB 회로 & 비아 패드 | 마스코트(`chipbot.png`) 네 귀퉁이 패턴을 계승한 **45° 꺾임 픽셀 회로 배선(`#344646`, 4px 스텝)** + **사각 민트 비아 패드(`16×16px`, `#77e1bd` 외곽 + 어두운 중앙 홀)**를 캔버스 외곽 코너에 배치. 씬 진행에 맞춰 미세 픽셀 데이터 펄스 이동 |
| 3 | 미세 CRT 스캔라인 & 비트 파티클 | `repeating-linear-gradient(0deg, transparent 0 3px, rgba(0,0,0,.14) 3px 4px)` (opacity `.35`, 가독성 저해 금지) + 천천히 부유하는 `6×6px` 정사각 민트 픽셀 파티클 6~8개 |
| 10 | 씬 콘텐츠 | 상단 게임 HUD(`eyebrow`) · 헤드라인 · 8비트 픽셀 카드 · 픽셀 칩 |
| 20 | 마스코트 & RPG 대화창 · XP 바 | `Z_DIALOGUE`(`Z_MASCOT` + 키네틱 자막) + `Z_PROGRESS`(세그먼트 XP 바) 항상 최상위 |

---

## 2. 디자인 토큰

### 2.1 컬러 (원본 HTML 계승값 + 출처)

| 토큰 | HEX | 원본 출처 (`sources/Embedded_Linux_W01_L01.html`) | 숏폼 용도 |
|---|---|---|---|
| `--bg` | `#101214` | `:root --bg` | 캔버스 베이스, 자막 밴드 |
| `--grid-bg` | `#121619` | `.gridbg background-color` | 도트 그리드 바탕 |
| `--grid-dot` | `#36414199` | `.gridbg radial-gradient` | 도트 |
| `--pane` | `#171a1d` | `:root --pane` | 컴포넌트 카드 |
| `--pane-2` | `#202529` | `.chip`, `.route button` | 칩, idle 타일 |
| `--pane-3` | `#111518` | `.numbers>div` | 카드 내부 셀(versus 값, summary 행) |
| `--line` | `#30353a` | `:root --line` | 카드 보더, 디바이더 |
| `--line-2` | `#343b40` | `.chip border` | 칩 보더, 타일 보더 |
| `--line-3` | `#394249` | `.route button border` | flow idle 보더 |
| `--rule` | `#292d31` | `header border-bottom` | 자막 밴드 구분선 |
| `--text` | `#f0f2f3` | `:root --text` | 본문 강조 텍스트, 자막 지난 단어 |
| `--text-2` | `#c2c9ce` | `p color` | 보조 본문 |
| `--chip-text` | `#d5dfe1` | `.chip color` | 칩 텍스트 |
| `--muted` | `#a9b1b9` | `:root --muted` | 보조 텍스트, idle 라벨 |
| `--dim` | `#919aa4` | `:root --dim` | 자막 미발음 단어, 씬 카운터 |
| `--faint` | `#616a72` | `.route>.i` | 비활성 화살표·아이콘 |
| `--accent` | `#77e1bd` | `:root --accent` | **포인트 민트** (핵심어·점등) |
| `--accent-hi` | `#9debd2` | `.primary:hover` | 글로우 하이라이트 |
| `--accent-ink` | `#0b2820` | `.primary color` | 민트 면 위 텍스트 (자막 활성 단어) |
| `--accent-edge` | `#62d4ad` | 계층도 on edge | 점등 레이어 보더 |
| `--accent-line` | `#5aab91` | `.route button.sel border` | 활성 타일 보더 |
| `--accent-deep` | `#477d6a` | `.bit.on i border` | 완료/틴트 보더 |
| `--tint` | `#1c342e` | `:root --tint` | 민트 틴트 면 |
| `--tint-2` | `#192725` | `.note background` | 약한 틴트 면 |
| `--plate-off-a / -b` | `#323e47 → #192027` | `linearGradient#normal` | 스택 레이어 off |
| `--plate-on-a / -b` | `#305d51 → #192e2b` | `linearGradient#active` | 스택 레이어 on |
| `--plate-side-off / -on` | `#101418` / `#163d34` | 계층도 측면 | 레이어 3D 하단 두께 |
| `--edge-off` | `#687580` | 계층도 off edge | off 레이어 보더 |
| `--label-off` | `#bfccd3` | 계층도 off 라벨 | off 레이어 라벨 |
| `--dash` | `#72868a` | 계층도 점선 | 커넥터, absent 레이어 |
| `--glow` | `#57d9a9` | `radialGradient#glow` | 점등 글로우 (불투명도 .10~.24) |
| `--warn` ⚠️확장 | `#f0a986` | *(원본에 없음)* | **MYTH 배지·취소선·경고 말풍선 전용**. 그 외 사용 금지 |
| `--warn-bg` ⚠️확장 | `#2a211d` | *(원본에 없음)* | MYTH 배지 바탕 |
| `--px-grid` 🆕v3.0 | `#253434` | `chipbot.png` 배경 도트 | 8비트 사각 도트 타일(`4×4px` / `32px` 간격) |
| `--px-circuit` 🆕v3.0 | `#455859` | `chipbot.png` 코너 회로 | 45° 계단형 픽셀 PCB 배선 |
| `--px-bevel-hi` 🆕v3.0 | `#495b62` | 8비트 픽셀 하이라이트 | 픽셀 카드/대화창 상·좌측 베벨 |
| `--px-bevel-lo` 🆕v3.0 | `#080b0d` | 8비트 하드 섀도우 | 블러 없는 계단형 하드 드롭 섀도우 (`8px 8px 0`) |
| `--px-hp-bg` 🆕v3.0 | `#1a2326` | 8비트 게이지 빈 칸 | 세그먼트 XP/HP 진행 바 비활성 칸 |
| `--mascot-body` 🆕v3.0 | `#d3dbe0` | `chipbot.png` 본체 | 마스코트 본체 기준 색 (팔레트 조화용) |

> [!IMPORTANT]
> 민트(`--accent`)는 "시선이 꽂힐 곳"에만 쓴다. **씬당 민트 텍스트 강조는 최대 2개**(§9 규칙 R6). 점등된 도식 면(on 레이어, active 스텝, accent 셀)은 한 순간에 1개만 존재한다.

### 2.2 타이포그래피

| 토큰 | 값 |
|---|---|
| `--font-ko` | `"Pretendard", "Noto Sans KR", "Malgun Gothic", sans-serif` — **1순위 `"Pretendard"` 고정(`Malgun Gothic` 1순위 금지)**. 로컬 `assets/fonts/Pretendard-*.woff2`(400/600/700/800) 또는 jsDelivr CDN `@import`로 로드 |
| `--font-mono` | `"JetBrains Mono", Consolas, "Liberation Mono", monospace` — 로컬 `assets/fonts/JetBrainsMono-*.woff2`(400/600/700) 또는 CDN 로드 |
| 로드 보장 | `window.stage.ready`에서 `document.fonts.load(...)` + `await document.fonts.ready` 완료를 보장한 뒤 레이아웃 측정·렌더 시작 |
| 굵기 | Pretendard **600(칩·보조강조) / 700(자막·라벨) / 800(헤드라인·히어로)**, JetBrains Mono **400 / 600 / 700** 사용 |
| 한글 줄바꿈 | `word-break: keep-all; overflow-wrap: anywhere;` (원본 계승) |

| 스타일 ID | 폰트 | size / line-height | weight | letter-spacing | 색 |
|---|---|---|---|---|---|
| `T_CAPTION` | ko | 68 / 1.38 | 700 | -0.03em | 상태별 (§4) |
| `T_EYEBROW` | mono | 32 / 1.4 | 700 | 0.09em, UPPERCASE | `--accent` |
| `T_COUNTER` | mono | 30 / 1.4 | 400 | 0.06em | `--dim` |
| `T_HEADLINE` | ko | 96 / 1.35 | 800 | -0.04em | `--text`, accent 토큰 `--accent` |
| `T_HERO` | ko | 152 / 1.15 | 800 | -0.04em | hook keyword |
| `T_LABEL_L` | ko | 64 / 1.25 | 800 | -0.03em | 레이어·스텝 라벨 |
| `T_LABEL_M` | ko | 56 / 1.25 | 800 | -0.03em | 타일·셀 값 |
| `T_SUB` | mono | 30 / 1.4 | 600 | 0.08em, UPPERCASE | `--muted` / 활성 시 `--accent` |
| `T_CHIP` | mono+ko | 34 / 1.5 | 600 | -0.01em | `--chip-text` |
| `T_BADGE` | mono | 34 / 1 | 700 | 0.12em, UPPERCASE | 톤별 |

**자동 맞춤(auto-fit)**: 모든 한글 텍스트 요소는 지정 폭을 넘으면 `2px` 단위로 폰트를 줄인다. 최소값: headline 76, hero 104, label 38, chip 26, caption 56. 최소값에서도 넘치면 프리뷰 모드에서 빨간 경고 테두리(`#ff5a5a` 4px) 표시.

### 2.3 스케일·간격·형태 (v3.0 · 8-Bit Stepped Pixel Geometry)

v3.0(`dark-mint-pixel`)에서는 둥근 모던 카드(`36px` radius)와 흐릿한 글래스 그림자를 폐기하고, **`4px` 픽셀 그리드 기반의 각진 계단형(notched corner) 레트로 게임 UI**를 기본 형태로 채택한다.

| 토큰 | v2.1 (`dark-mint`) | **v3.0 (`dark-mint-pixel` 기본)** |
|---|---|---|
| `--px-unit` | — | **`4px`** (모든 픽셀 스텝·테두리·그림자의 기본 배수) |
| `--r-card` | `36px` | **`0px` + 8비트 노치 코너(`clip-path` 12px 계단 컷)** |
| `--r-tile` | `32px` | **`4px` (각진 픽셀 타일)** |
| `--r-cell` | `24px` | **`4px`** |
| `--r-chip` | `16px` | **`4px` (8비트 픽셀 배지)** |
| `--bw` / `--bw-strong` | `2px / 3px` | **`4px / 4px` (이중 픽셀 보더 `outline + inset bevel`)** |
| eyebrow bar | `52×5` 선 | **`16×16` 픽셀 사각 아이콘(`■`) + 20px gap** |
| 카드 그림자 | `0 40px 120px #00000066` | **`10px 10px 0 #080b0d`** (블러 없는 8비트 하드 드롭 섀도우) |
| 점등 글로우 | 부드러운 광채 | **`0 0 0 4px #77e1bd, 8px 8px 0 #0c261f`** (픽셀 아웃라인 강조) |
| 스프라이트 렌더링 | 기본 보간 | **`image-rendering: pixelated;`** (마스코트·8비트 아이콘 필수) |

### 2.4 이징

| 토큰 | 값 | 용도 |
|---|---|---|
| `--ease-out` | `cubic-bezier(.2,.8,.2,1)` | 등장, 이동 |
| `--ease-pop` | `cubic-bezier(.34,1.56,.64,1)` | 칩·배지·리빌 팝 |
| `--ease-io` | `cubic-bezier(.65,0,.35,1)` | 취소선, 선 그리기, 퇴장 |
| `easeOutCubic(x)` | `1 - (1-x)^3` | JS 보간 (자막 박스) |

### 2.5 CSS `:root` (그대로 복사해 사용)

```css
:root{
  color-scheme:dark;
  --bg:#101214; --grid-bg:#121619; --grid-dot:#36414199;
  --pane:#171a1d; --pane-2:#202529; --pane-3:#111518;
  --line:#30353a; --line-2:#343b40; --line-3:#394249; --rule:#292d31;
  --text:#f0f2f3; --text-2:#c2c9ce; --chip-text:#d5dfe1; --muted:#a9b1b9; --dim:#919aa4; --faint:#616a72;
  --accent:#77e1bd; --accent-hi:#9debd2; --accent-ink:#0b2820;
  --accent-edge:#62d4ad; --accent-line:#5aab91; --accent-deep:#477d6a;
  --tint:#1c342e; --tint-2:#192725;
  --plate-off-a:#323e47; --plate-off-b:#192027; --plate-on-a:#305d51; --plate-on-b:#192e2b;
  --plate-side-off:#101418; --plate-side-on:#163d34;
  --edge-off:#687580; --label-off:#bfccd3; --dash:#72868a; --glow:#57d9a9;
  --warn:#f0a986; --warn-bg:#2a211d;
  --font-ko:"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif;
  --font-mono:"JetBrains Mono",Consolas,"Liberation Mono",monospace;
  --r-card:36px; --r-tile:36px; --r-cell:28px; --r-chip:18px;
  --ease-out:cubic-bezier(.2,.8,.2,1); --ease-pop:cubic-bezier(.34,1.56,.64,1); --ease-io:cubic-bezier(.65,0,.35,1);
  --glow-on:0 0 0 6px #77e1bd22, 0 24px 80px #57d9a93d;
}
:root[data-theme="dark-mint-pixel"]{
  --bg:#0e1214; --grid-bg:#11191a; --grid-dot:#253434;
  --pane:#151b1e; --pane-2:#1d2629; --pane-3:#0e1416;
  --line:#3a4b4f; --line-2:#45585c; --line-3:#4d6166; --rule:#273336;
  --px-unit:4px; --px-grid:#253434; --px-circuit:#455859;
  --px-bevel-hi:#51666b; --px-bevel-lo:#080b0d; --px-hp-bg:#1a2326;
  --mascot-body:#d3dbe0;
  --r-card:0px; --r-tile:4px; --r-cell:4px; --r-chip:4px;
  --px-shadow:10px 10px 0 #080b0d;
  --px-shadow-sm:6px 6px 0 #080b0d;
  --glow-on:0 0 0 4px #77e1bd, 8px 8px 0 #0c261f;
}
#stage{width:1080px;height:1920px;position:relative;overflow:hidden;background:var(--bg);
  font-family:var(--font-ko);color:var(--text);word-break:keep-all;overflow-wrap:anywhere;letter-spacing:-.02em}
```

---

## 3. 공통 씬 레이아웃

모든 씬은 **[eyebrow] + [headline 1개] + [card 1개 = 컴포넌트 1종] + [chips 2~3개]** 로만 구성한다. 카드 안에 문장(서술형 줄글)을 넣지 않는다.

### 3.1 Eyebrow (`Z_EYEBROW` x70 y110 w940 h48)
- 좌측: 민트 바 `56×5` → gap 24 → `T_EYEBROW` 텍스트 (예: `EP01 · HOOK`). 원본 `.eyebrow:before` 계승.
- 우측(오른쪽 정렬, x=1010): `T_COUNTER` 씬 카운터 `01/07` — 엔진이 자동 생성(JSON에 쓰지 않음).

### 3.2 Headline (`Z_HEADLINE` x70 y172 w940 h138)
- `T_HEADLINE`, 1줄, 좌측 정렬, **≤10자**(공백·기호 포함).
- `headline.accent[]`에 든 부분 문자열만 `--accent` + `text-shadow: 0 0 28px #77e1bd55`. 최대 2개.

### 3.3 Card (`Z_CARD` x70 y340 w940 h850)
- `background: var(--pane); border: 2px solid var(--line); border-radius: 36px; box-shadow: 0 40px 120px #00000066; overflow: hidden;`
- 카드 상단 내부에 1px 하이라이트: `inset 0 1px 0 #ffffff0a`.
- 컴포넌트 내부 좌표는 카드 로컬(`0,0` = 절대 `70,340`).

### 3.4 Chips (`Z_CHIPS` x70 y1220 w940 h80)
- 가운데 정렬, gap 22, 칩 높이 80, padding `0 32px`, `T_CHIP`, radius 18.
- 모든 칩은 씬 시작부터 최종 중앙 정렬 위치에 **비활성(`opacity: 0.25`) 상태로 고정 배치**해 먼저 등장한 칩이 한쪽으로 쏠리지 않게 하고, `chip.at` Cue 시점에 `scale(.92→1.07→1)`·`opacity(.25→1)`로 팝/점등된다.
- 톤 `default`: bg `--pane-2`, border 2px `--line-2`, text `--chip-text`.
- 톤 `accent`: 활성 시 bg `--tint`, border 2px `--accent-deep`, text `--accent` (**씬당 1개까지**).
- `strike_at` 도달 시: `--warn` 4px 취소선이 좌→우로 그어지고(300ms `--ease-io`), 칩 전체 opacity → 0.45.
- 칩 텍스트 ≤8자. 칩 앞 `#` 기호 쓰지 않음.

---

## 4. 마스코트 해설자 & RPG 대화창 키네틱 자막 규격 (v3.0 핵심)

v3.0에서는 채널 마스코트 **`CHIP-BOT` (`assets/mascot/chipbot.png`)**이 화면 하단 좌측에 상시 등장해 **8비트 RPG 게임 대화창** 안에서 직접 설명하는 연출을 기본으로 한다.

### 4.1 마스코트 해설자 (`Z_MASCOT` x88 y1332 w196 h196)

| 속성 | 규격 |
|---|---|
| 기본 스프라이트 | `assets/mascot/chipbot.png` (`image-rendering: pixelated`, 코너 프레임 크롭 또는 캐릭터만 분리 배치) |
| 배치 위치 | 기본 `left` (`Z_DIALOGUE` 좌측 슬롯 `196×196`, 상단으로 살짝 돌출 허용 `y=1312`~`1548`). `scene.mascot.position: "right"` 시 우측 반전(`scaleX(-1)`) 가능 |
| **발화 연동 애니메이션** | `narration[].words[]` 구간 동안(음성이 나오는 순간에만!) 2스텝 8비트 픽셀 바운스(`translateY(0 → -8px → 0)`, 스텝 주기 `180ms` `steps(2)`) + 안테나 민트 글로우 펄스. 쉼 구간에는 즉시 정지(idle)해 진짜 말하는 느낌 구현 |
| **감정 상태 (`scene.mascot.mood`)** | 5종 프리셋을 씬 성격에 맞게 지정:<br>• `question` (`hook`): 좌우 미세 틸트(`±4°`) + 머리 위 8비트 픽셀 말풍선 `[ ? ]` (`--accent`)<br>• `alert` (`myth`): 빠른 픽셀 쉐이크(`±6px`, 240ms) + 주황 말풍선 `[ ! ]` (`--warn`)<br>• `explain` (`core`): 카드 도식 방향으로 살짝 기울임 + 주기적 민트 안테나 펄스<br>• `talk` (기본): 안정적인 발화 바운스<br>• `celebrate` (`summary`): 2연속 픽셀 점프(`-14px`) + 안테나 주변 `6×6px` 민트 반짝이 3개 |
| 감정 말풍선 (`scene.mascot.bubble`) | 선택 문자열(≤4자, 예: `"?"`, `"!"`, `"OK"`, `"CPU"`). 마스코트 우상단(`x+148, y-22`)에 8비트 픽셀 말풍선 박스로 팝 |

### 4.2 RPG 대화창 & 키네틱 자막 (`Z_DIALOGUE` x70 y1296 w940 h270)

| 속성 | 값 |
|---|---|
| 외형 (RPG 박스) | bg `--pane #151b1e`, `4px solid var(--line-2)`, 내부 `inset 0 0 0 4px #0b1012`, 하드 섀도우 `10px 10px 0 #080b0d` (v2.1 `dark-mint` 테마에서는 기존 투명 플로팅 자막 유지) |
| 화자 네임플레이트 | 대화창 좌상단 테두리 위(`x=304, y=1274`)에 8비트 배지 **`CHIP-BOT`** (`JetBrains Mono` 26px 700, `--accent-ink` on `--accent`, `4px 4px 0 #080b0d`) |
| 자막 텍스트 영역 | `x=308..978` (폭 `670px`), 세로 중앙, **1줄 권장 / 최대 2줄** (1줄 기준 12~16자, 초과 시 자연 2줄) |
| 폰트 | `T_CAPTION`: `"Pretendard","Noto Sans KR","Malgun Gothic",sans-serif` `56px/1.34`, `700`, `-0.03em` (v2.1 플로팅 모드 `68px`, auto-fit 최소 `44px`) |
| 어절 간격 & 박스 정렬 | `column-gap: 28px`(플로팅 `32px`), `row-gap: 8px`. 하이라이트 박스 패딩 `±12px` (`x = word.left - 12`, `w = word.width + 24`), `h = 72`(플로팅 `82`), 한글 광학 세로 중심 `+2px` 보정, **라인 진입 `activeLineOffsetY`를 박스에 동일 적용**해 텍스트·박스 100% 픽셀 락 |
| 단어 색 상태 | 미발음 `--dim #919aa4` · 발음 완료 `--text #f0f2f3` · 발음 중 `--accent-ink #0b2820` (민트 박스 위) · `emphasis` 지정 어절 `--accent` |
| 하이라이트 박스 | 단일 절대배치 요소 1개가 단어 사이를 `translate3d`로 이동(`110ms` `easeOutCubic`), 각진 `4px` 픽셀 반경 + `4px 4px 0 #0b2820` 섀도우 |
| 진행 커서 (`▼`) | 대화창 우하단(`right: 24px, bottom: 18px`)에 8비트 민트 역삼각형 `▼`가 `0.6s` 주기로 깜빡임 (`steps(2)`) |
| 첫 프레임 | 에피소드 첫 라인과 마스코트는 `t=0`부터 표시 (썸네일용) |

### 4.1 단어 타이밍 결정 순서
1. `narration[].words[]`(TTS WordBoundary로 주입된 `t0/t1`)가 있으면 그대로 사용 — `timing.mode: "tts"`.
2. 없으면 **폴백 분배**(`timing.mode: "estimated"`): 라인 `[start, end]`를 어절 가중치 비율로 나눈다.
   - 가중치 `w = (한글 음절 수) + (ASCII 영숫자 수 × 1.0)` (예: `CPU랑` = 3+1 = 4, `LED` = 3), 최소 1.
   - 어절이 `, ? ! .`로 끝나고 라인의 마지막 어절이 아니면 **쉼 가중치 +0.6**을 그 어절 뒤에 추가(단어 구간에는 미포함).
   - `t0_i = start + (end−start) × Σ(w before i)/W`, `t1_i = t0_i + (end−start) × w_i/W`.

```js
// 박스 위치 (render 모드: 순수 함수)
function capBox(t, words, rects){            // rects = 레이아웃 측정값
  let i = words.findLastIndex(w => w.t0 <= t); if(i < 0) return null;
  const k = Math.min(1, (t - words[i].t0) / 0.110), e = 1 - Math.pow(1 - k, 3);
  const a = rects[Math.max(0, i-1)], b = rects[i], from = i ? a : b;
  return { x: lerp(from.x, b.x, e) - 14, y: lerp(from.cy, b.cy, e) - 39, w: lerp(from.w, b.w, e) + 28, h: 78 };
}
```

---

## 5. 재사용 시각 컴포넌트 5종

공통: `component.type`으로 분기. 모든 `at` 필드는 **Cue**(§6.3: 씬 상대 초 또는 `{line, word}`)다. 컴포넌트 기본 등장은 씬 상대 `0.20s`(카드 등장, §7). Cue 시간이 카드 등장보다 이르면 `0.20s`로 클램프한다.

### 5.1 `hook_card` — 질문/오해 강조 대형 키워드 카드 + 상태 배지

**variant `pair`** (질문/대결 구도: A vs B)

```json
{
  "type": "hook_card",
  "variant": "pair",
  "badge": { "text": "VS", "tone": "accent", "at": { "line": 0, "word": 2 } },
  "items": [
    { "label": "아두이노",     "sub": "BARE-METAL", "icon": "mcu",   "at": { "line": 0, "word": 0 } },
    { "label": "라즈베리파이", "sub": "LINUX",      "icon": "board", "at": { "line": 0, "word": 1 } }
  ]
}
```

**variant `single`** (오해 → 취소선 → 진실 리빌)

```json
{
  "type": "hook_card",
  "variant": "single",
  "badge":   { "text": "MYTH", "tone": "warn", "at": 0.2 },
  "keyword": { "text": "성능 차이", "at": { "line": 0, "word": 1 } },
  "strike":  { "at": { "line": 2, "word": 0 } },
  "reveal":  { "text": "구조 차이", "icon": "check", "at": { "line": 2, "word": 3 } }
}
```

| 필드 | 타입 | 제약 |
|---|---|---|
| `variant` | `"pair" \| "single"` | 필수 |
| `badge.text` | string | 대문자 ASCII ≤6 (`VS`, `MYTH`, `Q`, `WHY`…) |
| `badge.tone` | `"accent" \| "outline" \| "warn"` | `warn`은 MYTH 전용 |
| `items[2]` | pair 전용, 정확히 2개 | `label` ≤6자, `sub` 대문자 ASCII ≤14, `icon` 부록 A |
| `keyword` | single 필수 | `text` ≤6자 |
| `strike` | single 선택 | 취소선 시점 |
| `reveal` | single 선택 | `text` ≤6자, `icon` 선택 |

**카드 로컬 레이아웃 (940×850)**

| 요소 | pair | single |
|---|---|---|
| 배지 | VS 원형 d=144, 중심 `(470, 415)`, bg `--accent`/`--tint`, border 3px 톤색 | pill h72, 상단 중앙 y=92, padding `0 36` |
| 타일 / 키워드 | 좌 `x44 y125 w384 h580`, 우 `x512 y125 w384 h580`, bg `--pane-3`, border 2px `--line-2`, radius 36. 내부: 아이콘 164px(타일 상단 +96), `T_LABEL_M` 라벨(+320 중앙), `T_SUB` sub(+416) | `T_HERO` 152px, 중심 y=355, 최대 폭 820 |
| 취소선 | — | 두께 12px `--warn`, 키워드 bbox 폭+32px, 키워드 세로 중앙+4px |
| 리빌 | — | 중심 y=600, pill bg `--tint`, border 3px `--accent-deep`, padding `26 56`, radius 32, 체크 아이콘 92px + 110px 800 `--accent` |

배지 톤: `accent` = bg `--accent` / text `--accent-ink` · `outline` = bg `--tint` / border `--accent` / text `--accent` · `warn` = bg `--warn-bg` / border 3px `--warn` / text `--warn`.

**애니메이션**

| 이벤트 | 시점 | 길이 | 동작 |
|---|---|---|---|
| 좌 타일 | `items[0].at` | 420ms `--ease-out` | translateX `−60→0`, opacity `0→1` |
| 우 타일 | `items[1].at` | 420ms `--ease-out` | translateX `+60→0`, opacity |
| VS 배지 | `badge.at` | 360ms `--ease-pop` | scale `.4→1`, rotate `−8°→0` |
| MYTH 배지 | `badge.at` | 280ms `--ease-pop` | scale `.8→1`, opacity |
| 키워드 | `keyword.at` | 420ms `--ease-out` | translateY `36→0`, opacity |
| 취소선 | `strike.at` | 320ms `--ease-io` | `scaleX 0→1` (origin left); 종료 후 키워드 color → `--dim`, opacity .6 (200ms) |
| 리빌 | `reveal.at` | 420ms `--ease-pop` | translateY `40→0`, scale `.9→1`, opacity; 이후 `--glow-on` 1회 펄스 600ms |

### 5.2 `stack_diagram` — 3단 계층 스택 (특정 층 민트 점등·확대)

```json
{
  "type": "stack_diagram",
  "mode": "linux",
  "layers": [
    { "key": "app",    "label": "앱",       "sub": "USER SPACE", "icon": "app",      "state": "present" },
    { "key": "kernel", "label": "커널",     "sub": "KERNEL",     "icon": "kernel",   "state": "present" },
    { "key": "hw",     "label": "하드웨어", "sub": "HARDWARE",   "icon": "hardware", "state": "present" }
  ],
  "focus": [ { "layer": "kernel", "at": { "line": 0, "word": 3 } } ],
  "link": "through"
}
```

| 필드 | 타입 | 제약 |
|---|---|---|
| `mode` | `"linux" \| "baremetal"` | 의미 태그 (`baremetal`이면 보통 kernel `absent` + `link: bypass`) |
| `layers[3]` | 정확히 3개, **위→아래 순서 `app`, `kernel`, `hw` 고정** | `label` ≤6자, `sub` 대문자 ASCII ≤12 |
| `layers[].state` | `"present" \| "absent"` | `absent` = 점선 빈 슬롯 ("없음" 표현) |
| `focus[]` | 1~3개, 시간순 | 각 시점에 해당 층만 on, 직전 층은 off로 복귀 |
| `link` | `"through" \| "bypass"` | `through`: 층 사이 세로 점선 커넥터. `bypass`: 우측 우회 화살표(앱→하드웨어 직결) |
| `bypass_at` | Cue | `link = "bypass"`일 때 필수 |

**카드 로컬 레이아웃 (940×850)**
- 레이어 슬랩: `x80 w780 h182`, y = **76 / 334 / 592** (간격 76). radius 32.
- 3D 두께: 슬랩 아래 `16px` 측면 (`--plate-side-off` / `--plate-side-on`), 원본 아이소메트릭 플레이트 계승.
- 슬랩 내부: 아이콘 92px @ x+48 · `T_LABEL_L` 라벨 @ x+174 · `T_SUB` sub 오른쪽 정렬 @ 우측−48.
- 커넥터(`through`): 중심 x=470, 각 층 하단→다음 층 상단(76px), 5px `--dash`, `stroke-dasharray: 12 14`.
- 우회 화살표(`bypass`): path `M860 167 H910 V683 H876` + 화살촉(삼각 28px), stroke 7px `--accent`, round cap.
- 포커스 글로우: 포커스 층 중심에 `960×420` 타원 `radial-gradient(#57d9a9 .18 → 0)`.

**레이어 상태 스타일**

| 상태 | fill | border | 라벨 / 아이콘 | 기타 |
|---|---|---|---|---|
| off (포커스 없음) | `linear-gradient(135deg, --plate-off-a, --plate-off-b)` | 2px `--edge-off` | `--label-off` / `#99a9b6` | opacity 1 |
| off (타 층 포커스 중) | 동일 | 동일 | 동일 | opacity **.45** |
| **on** | `linear-gradient(135deg, --plate-on-a, --plate-on-b)` | 3px `--accent-edge` | `--accent` / `--accent` | **scale 1.06**, `box-shadow: var(--glow-on)`, sub 색 `--accent` |
| absent | transparent | 4px dashed `--dash` | `--dim` / 아이콘 `x` | 측면 두께 없음 |
| absent + focus | transparent | 4px dashed `--accent` | `--accent` | border opacity 펄스 `1→.4→1` 900ms × 2회 |

**애니메이션**

| 이벤트 | 시점 | 길이 | 동작 |
|---|---|---|---|
| 층 등장 | 0.20 + i×0.12 (i = 아래층부터 0,1,2: hw→kernel→app 쌓기) | 360ms `--ease-out` | translateY `+50→0`, opacity |
| 커넥터 | 0.60 | 300ms | opacity `0→1` |
| 포커스 전환 | `focus[k].at` | 300ms `--ease-out` | 이전 on → off, 대상 → on (scale·fill·border·글로우 동시) |
| 우회 화살표 | `bypass_at` | 600ms `--ease-io` | `stroke-dashoffset: L→0` (선 그리기), 종료 시 `hw` 층 border를 400ms간 `--accent-edge`로 플래시 |

### 5.3 `versus_card` — 좌우 2단 비교 (항목당 키워드 1~2개)

```json
{
  "type": "versus_card",
  "left":  { "title": "아두이노",     "tag": "BARE-METAL", "icon": "mcu" },
  "right": { "title": "라즈베리파이", "tag": "LINUX",      "icon": "board" },
  "rows": [
    { "label": "프로그램", "left": "1개",  "right": "여러 개",   "accent": "none",  "at": { "line": 0, "word": 2 } },
    { "label": "하드웨어", "left": "직접", "right": "커널 경유", "accent": "right", "at": { "line": 1, "word": 1 } }
  ]
}
```

| 필드 | 타입 | 제약 |
|---|---|---|
| `left / right` | object | `title` ≤6자, `tag` 대문자 ASCII ≤12, `icon` |
| `rows[]` | 1~3개 | `label` ≤5자, `left`/`right` 각 ≤5자(키워드 1~2개) |
| `rows[].accent` | `"left" \| "right" \| "none"` | 컴포넌트 전체에서 `none` 아닌 행 **최대 1개** |

**카드 로컬 레이아웃 (940×850)**
- 중앙 디바이더: x=470, y48–802, 2px `--line`. VS 원형 d=108 @ `(470,174)`, bg `--bg`, border 3px `--line`, mono 38px 700 `--muted`.
- 열 헤더: 좌 `x36–436`, 우 `x504–904`. 아이콘 112px 상단 y=46 · `T_SUB` 태그 y=178 (`--accent`) · `T_LABEL_M` 58px 타이틀 y=224.
- 행 영역: `y332–808`(476px), gap 24, `rowH = (476 − 24(n−1)) / n` → n=2: 226, n=3: 142.
  - 행 라벨: 중앙 x=470, 행 상단+12, mono 28px `--dim`, 디바이더 가림용 pill bg `--pane` padding `4 20`.
  - 값 셀: 좌 `x36 w400`, 우 `x504 w400`, 행 상단+58 ~ 행 하단, bg `--pane-3`, radius 28, 값 `T_LABEL_M`(n=3이면 50px) 가운데.
  - accent 셀: bg `--tint`, border 3px `--accent-line`, text `--accent`, scale 1.04, `--glow-on`.

**애니메이션**

| 이벤트 | 시점 | 길이 | 동작 |
|---|---|---|---|
| 좌/우 헤더 | 0.20 | 420ms `--ease-out` | 좌 translateX `−40→0`, 우 `+40→0`, opacity |
| VS 원형 | 0.45 | 300ms `--ease-pop` | scale `.5→1` |
| 행 라벨 | `row.at` | 200ms | opacity |
| 좌 셀 → 우 셀 | `row.at` / `row.at + 0.12` | 300ms `--ease-pop` | scale `.85→1`, opacity |
| accent 적용 | `row.at + 0.25` | 300ms `--ease-out` | 셀 스타일 → accent |

### 5.4 `flow_card` — 3단계 흐름 화살표 순차 점등

```json
{
  "type": "flow_card",
  "orientation": "vertical",
  "steps": [
    { "label": "앱 요청",   "sub": "REQUEST", "icon": "app",    "at": { "line": 0, "word": 4 } },
    { "label": "커널 검사", "sub": "CHECK",   "icon": "kernel", "at": { "line": 1, "word": 1 } },
    { "label": "LED 켜짐",  "sub": "ACTION",  "icon": "led",    "at": { "line": 1, "word": 3 } }
  ]
}
```

| 필드 | 타입 | 제약 |
|---|---|---|
| `orientation` | `"vertical" \| "horizontal"` | 세로 권장(9:16). horizontal은 라벨 ≤4자 권장 |
| `steps[3]` | 정확히 3개, `at` 오름차순 | `label` ≤6자, `sub` 대문자 ASCII ≤10 |

**카드 로컬 레이아웃 (940×850)**

| | vertical | horizontal |
|---|---|---|
| 타일 | `x80 w780 h182`, y = 66 / 334 / 602, radius 32 | `w252 h440`, x = 36 / 344 / 652, y=205, radius 32 |
| 타일 내부 | 번호 `01` mono 34px @ x+44 · 아이콘 84px @ x+126 · `T_LABEL_L` @ x+242 · `T_SUB` 우측−44 | 세로 스택: 번호(상단+32) · 아이콘 108px · 라벨 44px · sub |
| 화살표 | 중심 x=470, 타일 사이 86px 구간 중앙, `arrow_down` 64px | 타일 사이 56px 구간 중앙, `arrow` 52px |
| 패킷 | d=28 원, `--accent`, `box-shadow: 0 0 28px #77e1bd`, `translate3d` 보간 | 동일 |

**스텝 상태**

| 상태 | bg | border | 라벨 / 아이콘 / 번호 | 기타 |
|---|---|---|---|---|
| idle | `--pane-2` | 2px `--line-3` | `--muted` / `--faint` / `--faint` | opacity .6 |
| **active** | `--tint` | 3px `--accent-line` | `--accent` / `--accent` / `--accent` | scale 1.05, `--glow-on` |
| done | `--pane` | 2px `--accent-deep` | `--text` / `--accent` / 번호 → `check` 아이콘 | — |

**애니메이션**

| 이벤트 | 시점 | 길이 | 동작 |
|---|---|---|---|
| 타일 등장 (idle) | 0.20 + i×0.10 | 320ms `--ease-out` | translateY `30→0`, opacity `0→.6` |
| 화살표 등장 | 0.50 | 240ms | opacity, 색 `--faint` |
| 스텝 0 활성 | `steps[0].at` | 300ms | idle → active |
| 패킷 이동 (k≥1) | `steps[k].at` ~ +350ms | 350ms `--ease-io` | 이전 타일 하단 → 다음 타일 상단, 들어온 화살표 색 → `--accent` |
| 스텝 k 활성 | `steps[k].at + 0.20` | 300ms | 이전 스텝 active → done, 스텝 k → active |
| 마지막 스텝 | 활성 후 +0.30 | 600ms | `--glow-on` 1회 펄스 (동작 완료 강조) |

### 5.5 `summary_card` — 한 줄 핵심 정리 + 댓글 유도 질문 배지

```json
{
  "type": "summary_card",
  "line": { "text": "차이 = 커널 유무", "accent": ["커널"], "at": { "line": 0, "word": 1 } },
  "pairs": [
    { "left": "아두이노",     "right": "직접 제어", "accent": false, "at": { "line": 0, "word": 2 } },
    { "left": "라즈베리파이", "right": "커널 경유", "accent": true,  "at": { "line": 0, "word": 3 } }
  ],
  "comment": { "badge": "COMMENT", "text": "첫 보드는 뭐였나요?", "icon": "comment", "pulse": true, "at": { "line": 1, "word": 0 } }
}
```

| 필드 | 타입 | 제약 |
|---|---|---|
| `line` | 필수 | `text` ≤12자(한 줄 핵심), `accent[]` ≤2 |
| `pairs[]` | 0~2개 | `left`/`right` ≤6자, `accent: true`는 최대 1개 |
| `comment` | 필수 | `badge` 대문자 ASCII ≤10, `text` ≤14자(질문형), `pulse` 기본 true |

**카드 로컬 레이아웃 (940×850)**
- `line`: 중심 y=152, 92px 800, 가운데 정렬, accent 토큰 `--accent`. 아래 y=232에 민트 바 `140×9` radius 5 (가운데).
- `pairs`: 행 i는 `x64 w812 h132`, y = 286 + i×154, radius 28. 좌 라벨 52px `--text` (좌측+48) · 중앙 `arrow` 54px `--faint` @ x=470 · 우 값 52px 800 (우측−48). 일반 행 bg `--pane-3`; accent 행 bg `--tint`, border 2px `--accent-deep`, 우 값 `--accent`.
- `comment`: 중심 y=712, h126, 폭 auto(최대 840), radius 63, bg `--tint`, border 3px `--accent`. 내부: `comment` 아이콘 64px `--accent` · 배지 pill(mono 26px 700 `--accent-ink` on `--accent`, h50, padding `0 18`) · 텍스트 50px 700 `--text`. gap 22.

**애니메이션**

| 이벤트 | 시점 | 길이 | 동작 |
|---|---|---|---|
| line 리빌 | `line.at` | 500ms `--ease-out` | `clip-path: inset(0 100% 0 0) → inset(0 0 0 0)` + 민트 바 `scaleX 0→1` |
| pair 행 | `pair.at` | 320ms `--ease-out` | translateY `24→0`, opacity |
| comment 배지 | `comment.at` | 400ms `--ease-pop` | scale `.7→1`, opacity |
| comment 펄스 | `comment.at + 0.4` ~ 씬 끝 | 주기 1.2s 무한 | scale `1↔1.035`, `box-shadow 0 0 0 0 → 0 0 0 14px #77e1bd00` 링 확산 |

---

## 6. 스토리보드 JSON 구조 (v3.0)

### 6.1 최상위

```json
{
  "schema_version": "3.0",
  "episode": {
    "id": "ep03", "series": "…", "title": "…", "topic": "…",
    "source": "sources/lecture.html",
    "duration": 36.0, "fps": 60, "canvas": { "w": 1080, "h": 1920 },
    "theme": "dark-mint-pixel", "show_progress": true,
    "mascot": {
      "name": "CHIP-BOT",
      "sprite": "assets/mascot/chipbot.png",
      "style": "8bit-rpg"
    }
  },
  "voice":  { "engine": "edge-tts", "voice": "ko-KR-InJoonNeural", "rate": "+5%", "pitch": "+0Hz" },
  "timing": { "mode": "estimated" },
  "scenes": [ /* Scene × 8~9 (같은 컴포넌트 연속 금지, 씬별 mascot mood 지정) */ ]
}
```

### 6.2 Scene

```json
{
  "id": "s03",
  "phase": "core",
  "start": 12.5,
  "end": 17.8,
  "eyebrow": "STAGE 03 · SCHEDULER",
  "headline": { "text": "CPU 시간 배분", "accent": ["시간 배분"] },
  "mascot": { "mood": "explain", "position": "left", "bubble": "CPU" },
  "component": { "type": "stack_diagram", "...": "..." },
  "chips": [
    { "text": "CFS", "tone": "default", "at": { "line": 0, "word": 0 } },
    { "text": "sched", "tone": "default", "at": { "line": 0, "word": 1 } }
  ],
  "narration": [
    { "id": "s03n1", "text": "스케줄러가 실행 시간을 쪼개요.", "start": 0.08, "end": 2.2, "emphasis": [0] }
  ],
  "director_note": "렌더러는 무시. 연출 의도 메모."
}
```

| 필드 | 규칙 |
|---|---|
| `id` | `s01`~`s09`, 배열 순서와 일치 |
| `phase` | `hook` → `myth` → `core` → `rehook`(선택) → `conclusion`(선택) → `summary` 순서 (`rehook`/`conclusion`을 `core`로 표기해도 허용) |
| `start / end` | **에피소드 절대 초**. `scenes[0].start = 0`, `scenes[i].start = scenes[i−1].end`, 마지막 `end = episode.duration` |
| `eyebrow` | 대문자 ASCII·숫자·공백·`·`·`/`·`-`, ≤28자. 관례 `STAGE NN · KEYWORD` 또는 `EPNN · KEYWORD` |
| `headline` | `text` ≤10자, `accent[]` ≤2 (text의 부분 문자열) |
| `mascot` 🆕v3.0 | 선택(v3.0 권장). `{ mood: "talk"\|"question"\|"alert"\|"explain"\|"celebrate", position: "left"\|"right", bubble?: string(≤4자) }` |
| `component` | 5종(+ `robot_demo`) 중 1개 (§5). **인접 씬에서 같은 `component.type` 연속 사용 금지** |
| `chips` | 2~3개. `tone: "accent"` ≤1. `at` 생략 시 `0.35 + i×0.08` |
| `narration` | 1~3줄. **`start/end`는 씬 상대 초**. `text` **12~20자** 구어체 1문장 |
| `narration[].tts` | 선택. 발음 교정용(예: `LED`→`엘이디`). **어절 수가 `text`와 같아야 함** (단어 타이밍 정렬) |
| `narration[].emphasis` | 선택. 민트로 표시할 어절 인덱스, 최대 1개 |
| `narration[].words` | 선택. TTS 단계에서 주입: `[{ "w": "커널은", "t0": 0.08, "t1": 0.45 }]` (씬 상대 초, 어절 수 일치) |

### 6.3 Cue (시점 지정 타입)

```ts
type Cue = number                       // 씬 상대 초 (예: 0.6)
         | { line: number; word: number }  // narration[line]의 word번째 어절 t0 (0-based)
```
- 어절 Cue를 쓰면 TTS 실측 타이밍이 주입될 때 연출이 **자동으로 음성에 재동기화**된다 → 핵심 리빌은 어절 Cue 권장.
- 해석: `resolve(cue) = max(0.08, typeof cue === "number" ? cue : words[line][word].t0)` (카드 요소 기준. 칩·헤드라인 요소는 하한 0).

### 6.4 시간 모델 & TTS 재동기화 (v2.1 고속 템포)
- `timing.mode = "estimated"`: 작성 추정치(`ko-KR-InJoonNeural` `+15%` ≈ 7.5~8.5음절/초, 씬 머리 `0.08s`, 라인 간 `0.12s`).
- `timing.mode = "tts"`: `gen_audio.py`가 실제 오디오(`WordBoundary`, 실패 시 `mutagen` 실측 길이 기반 음절 가중치 폴백)로 `narration[].start/end/words`를 덮어쓰고 `scene.start/end`, `episode.duration`을 재계산한다.
- **v2.1 타이밍 제약:**
  - 씬 시작 지연(`narration[0].start`): **≤ `0.10s`** (기본 `0.08s`, 최소 `0.05s`)
  - 문장 간 공백(`line[i].start - line[i-1].end`): **≤ `0.15s`** (기본 `0.11s`, 의도적 호흡 최대 `0.15s`)
  - 씬 꼬리 여백(`scene_len - last_line.end`): 기본 `0.22s` (최소 `0.15s`, 마지막 씬 `0.35s`)
  - 전체 길이: **32~38초** 유지 (조정 시에도 씬 시작 지연 ≤ `0.10s`, 문장 간 공백 ≤ `0.15s` 엄수)

---

## 7. 애니메이션 타이밍 마스터 표

모든 시점은 씬 상대 초. `D = scene.end − scene.start`.

| 요소 | 시작 | 길이 | keyframe | easing |
|---|---|---|---|---|
| 씬 컨테이너 등장 | 0.00 | 260ms | `kf-scene-in` (opacity 0→1, translate3d 0,36px,0→0) | `--ease-out` |
| 씬 컨테이너 퇴장 | D − 0.20 | 200ms | `kf-scene-out` (opacity 1→0, translate3d 0,0,0→0,-20px,0) | `--ease-io` |
| eyebrow 텍스트 | 0.00 | 220ms | `kf-fade` | `--ease-out` |
| eyebrow 바 | 0.00 | 260ms | `kf-bar` (width 0→56) | `--ease-out` |
| headline | 0.04 | 300ms | `kf-rise` (opacity, translate3d 0,28px,0→0) | `--ease-out` |
| card | 0.08 | 320ms | `kf-card-in` (opacity, scale .97→1) | `--ease-out` |
| chip | `chip.at` | 260ms | idle opacity 0.25 고정 → `chip.at`에서 scale `.92→1.07→1`, opacity `.25→1` 팝/점등 | `--ease-pop` |
| chip 취소선 | `chip.strike_at` | 280ms | `kf-strike` (scaleX 0→1) | `--ease-io` |
| progress 바 | 연속 | — | 씬 구간별 채움 = 경과/길이 (JS) | linear |
| 자막 | §4 | | `translate3d` 서브픽셀 보간 | |
| 컴포넌트 내부 | §5 각 표 | | 기본 요소 지연 ≤ 0.28s로 클램프해 빈 카드 방지 | |

**특수 규칙**
- **첫 씬(s01)**: 컨테이너·eyebrow·headline·card 기본 등장을 `−0.5s` 앞당겨 `t=0` 프레임이 완성된 썸네일이 되게 한다(Cue 기반 요소는 그대로).
- **마지막 씬**: 퇴장 애니메이션 없음(마지막 프레임 홀드, 루프 재생 대비).
- 씬 경계에서 이전 씬 퇴장(D−0.22~D)과 다음 씬 등장(0~0.38)은 220ms 이내로만 겹친다.
- `prefers-reduced-motion`은 무시(영상 렌더 전용).

```css
@keyframes kf-scene-in {from{opacity:0;transform:translateY(48px)}to{opacity:1;transform:none}}
@keyframes kf-scene-out{from{opacity:1;transform:none}to{opacity:0;transform:translateY(-24px)}}
@keyframes kf-fade     {from{opacity:0}to{opacity:1}}
@keyframes kf-bar      {from{width:0}to{width:52px}}
@keyframes kf-rise     {from{opacity:0;transform:translateY(36px)}to{opacity:1;transform:none}}
@keyframes kf-card-in  {from{opacity:0;transform:scale(.96)}to{opacity:1;transform:none}}
@keyframes kf-pop      {0%{opacity:0;transform:scale(.8)}60%{opacity:1;transform:scale(1.06)}100%{opacity:1;transform:scale(1)}}
@keyframes kf-strike   {from{transform:scaleX(0)}to{transform:scaleX(1)}}
@keyframes kf-slide-l  {from{opacity:0;transform:translateX(-60px)}to{opacity:1;transform:none}}
@keyframes kf-slide-r  {from{opacity:0;transform:translateX(60px)}to{opacity:1;transform:none}}
@keyframes kf-badge-vs {from{opacity:0;transform:scale(.4) rotate(-8deg)}to{opacity:1;transform:none}}
@keyframes kf-draw     {from{stroke-dashoffset:var(--len)}to{stroke-dashoffset:0}}
@keyframes kf-reveal   {from{clip-path:inset(0 100% 0 0)}to{clip-path:inset(0 0 0 0)}}
@keyframes kf-pulse    {0%,100%{transform:scale(1);box-shadow:0 0 0 0 #77e1bd66}50%{transform:scale(1.035);box-shadow:0 0 0 14px #77e1bd00}}
@keyframes kf-blink    {0%,100%{opacity:1}50%{opacity:.4}}
```

---

## 8. `shorts_stage.html` 엔진 계약 (2단계 구현 가이드)

### 8.1 입력
1. `window.__STORYBOARD__` 객체가 있으면 우선 사용 (Playwright `add_init_script`로 주입 — `file://`에서도 동작).
2. 없으면 URL `?sb=episodes/ep01_storyboard.json`을 `fetch` (로컬 HTTP 서버 필요).
3. URL `?mode=preview|render` (기본 preview), `?t=12.3` (해당 시점 정지 프레임 미리보기).

### 8.2 전역 API

```ts
window.stage = {
  ready: Promise<void>,          // JSON 로드 + document.fonts.ready + 레이아웃 측정 완료
  duration: number,              // episode.duration
  fps: number,
  seek(t: number): Promise<void>,// t초 상태로 결정적으로 그린 뒤 rAF 2회 후 resolve
  play(): void, pause(): void,   // preview 전용 (실시간 재생)
  errors: string[]               // §9 검증 위반 목록
}
```

### 8.3 결정적 렌더링 원칙
- **모든 시각 상태는 `t`의 순수 함수.** render 모드에서는 CSS `transition` 금지.
- 권장 구현: 각 애니메이션을 WAAPI(`el.animate(keyframes, {duration, delay, easing, fill:"both"})`)로 생성 후 `pause()`; `seek(t)`에서 `anim.currentTime = (t − scene.start) × 1000` 일괄 설정.
- 자막 박스·progress·패킷 등 보간 요소는 JS가 `t`로 직접 계산(§4 `capBox`).
- 활성 씬: `scene.start − 0.05 ≤ t < scene.end + 0.25`인 씬만 `display:block` (퇴장/등장 겹침 처리).
- 프레임 캡처(3단계): `for f in 0..duration×fps: await stage.seek(f/fps); screenshot()`.

### 8.4 DOM 골격 (권장)

```html
<div id="stage">
  <div class="bg"><div class="grid"></div><div class="ambient"></div></div>
  <div class="cap-band">
    <div class="progress"><i data-scene="s01"></i>…</div>
    <div class="caption"><div class="cap-line"><span class="w">아두이노랑</span>…</div><div class="cap-box"></div></div>
  </div>
  <section class="scene" data-id="s01">
    <div class="eyebrow"><span class="bar"></span><span class="txt">EP01 · HOOK</span><span class="count">01/07</span></div>
    <h1 class="headline">뭐가 <em class="ac">다를까</em>?</h1>
    <div class="card comp-hook_card">…</div>
    <div class="chips"><span class="chip">…</span></div>
  </section>
  …
</div>
```
- 컴포넌트 렌더러는 `renderers[type](componentJson, sceneCtx) → {el, animations[]}` 형태의 레지스트리로 구현해, 새 편에서 타입 추가 시 함수 하나만 등록하면 되게 한다.
- 아이콘은 부록 A의 path를 `<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round">`로 그린다(원본 `svg.i` 계승).

---

## 9. 시청 유지율(Retention) 구조 & 검증 체크리스트 (v2.1)

### 9.1 초반 8초 이탈 방지 및 전체 리텐션 타임라인

| 구간 | 역할 | `phase` | 핵심 연출 규칙 |
|---|---|---|---|
| `0~3.5초` | **Hook + 오픈 루프** | `hook` | 정답 스포일러 절대 금지. 후반부 결론이 궁금해지는 질문·대결 구도 제시 (`hook_card` pair 권장) |
| `3.5~8.5초` | **1차 리훅 · 오해 깨기** | `myth` | **8초 직전**에 흔한 오해를 부정하고 취소선(`MYTH` → `reveal`)으로 1차 반전 공개 (`hook_card` single) |
| `8.5~20초` | **핵심 원리 고속 시각화 (3~4씬)** | `core` | 씬당 개념 1개, 씬당 `3.0~4.5초`, 레지스터·어셈블리·비트연산 제외, 1문장 12~20자 구어체 |
| `20~24초` | **2차 리훅 · 실무/사례 전환** | `rehook` (또는 `core`) | 실제 상황이나 구체적 비교 예시로 시선 환기 (`flow_card` / `versus_card`) |
| `24~33초` | **결정적 결론 · 실전 선택 기준** | `conclusion` (또는 `core`) | 초반 오픈 루프 회수 및 1줄 실전 선택 공식 제시 |
| `33~38초` | **이탈 신호 없는 엔딩** | `summary` | *"정리하면"*, *"지금까지"*, *"구독 좋아요"* **절대 금지**. 짧은 펀치라인·양자택일 댓글 질문 또는 1씬 루프 엔딩으로 즉시 종료 |

### 9.2 자동·수동 검증 체크리스트 (R1 ~ R14)

엔진은 preview/render 모드에서 아래 위반을 `stage.errors`에 기록한다(v1.0 스토리보드는 하위 호환 모드로 검증).

| # | 규칙 | 검사 |
|---|---|---|
| R1 | 전체 길이 **32~38초**, **8~9개 씬**, 씬당 **3.0~4.5초** 고속 전환 | `episode.duration`, `scenes.length`, 씬별 길이 |
| R2 | 구성 순서: `hook`(0~3.5s) → `myth`(~8.5s) → `core`(~20s) → `rehook`(~24s) → `conclusion`(~33s) → `summary`(~38s) | phase 순서, 첫 씬 `hook`, 마지막 씬 `summary` |
| R3 | 씬 연속성 | `start[i] = end[i−1]`, 마지막 `end = duration` |
| R4 | 내레이션 1문장 **12~20자**(공백·문장부호 포함), 씬당 1~3줄, 구어체 | `text.length` (코드포인트) |
| R5 | 헤드라인 ≤10자 1줄, 칩 2~3개(각 ≤8자), 카드 내 텍스트는 키워드만(§5 제한) | 길이 |
| R6 | 민트 텍스트 강조 씬당 ≤2: `headline.accent` + accent 칩 + `summary_card.line.accent` ≤ 2 | 합계 |
| R7 | 점등 면은 한 순간 1개(stack focus / flow active / versus·summary accent 1개) | 구조 |
| R8 | Cue 유효성: `line`/`word` 인덱스 존재, 컴포넌트 Cue 시간 오름차순(focus, steps) | 인덱스 |
| R9 | `tts` 어절 수 = `text` 어절 수, `words` 수 = 어절 수 | split 비교 |
| R10 | 난이도: 레지스터 주소, 비트 연산, 어셈블리, 권한 레벨(EL0/EL1), `volatile` 등 깊은 구현 디테일 금지 | 정규식 + 편집 검수 |
| R11 | 안전 영역: 렌더된 모든 텍스트·도식 bbox가 `Z_UNSAFE_BOTTOM`(`y>1640`) 및 좌우 여백(`x<70` 또는 `x>1010`)을 침범하지 않음 | bbox |
| R12 | auto-fit 최소 폰트에서도 넘침 없음 | 측정 |
| R13 | **같은 컴포넌트 타입 연속 사용 금지**: `scenes[i].component.type !== scenes[i-1].component.type` | 인접 씬 비교 |
| R14 | **이탈 신호 & 부자연스러운 표현 금지**: *"정리하면"*, *"지금까지"*, *"구독"*, *"좋아요"*, 설교형 클리셰(*"외울 이론이 아녜요"*), 억지 비유(*"장애 지도"*) 금지. 실무 표준 용어 사용(예: *"메모리 격리"* 대신 *"메모리 보호"*) | 내레이션 정규식 + 편집 검수 |
| R15 🆕v3.0 | **8비트 마스코트 정합성**: `dark-mint-pixel` 테마에서 `assets/mascot/chipbot.png` 로드 완료, `image-rendering: pixelated` 적용, 마스코트·RPG 대화창(`Z_DIALOGUE`)이 `y ≤ 1640` 안전 구역을 침범하지 않고 발화 타이밍(`words[]`)과 동기화됨 | 이미지 로드 + bbox + 발화 동기화 |

**에피소드 작성 순서 권장**: 주제 선정(오픈 루프·8초 반전·결론) → 8~9씬 리텐션 타임라인 설계 → 컴포넌트 교차 배치(연속 중복 금지) → 12~20자 구어체 내레이션 → 어절 Cue 연결 → R1~R14 셀프 체크.

| phase | 1순위 컴포넌트 | 대안 |
|---|---|---|
| `hook` | `hook_card` (pair, VS/Q 배지) | `versus_card` |
| `myth` | `hook_card` (single, MYTH + strike + reveal) | `versus_card` |
| `core` / `rehook` / `conclusion` | `stack_diagram`, `versus_card`, `flow_card` (연속 중복 금지) | `hook_card` (single) |
| `summary` | `summary_card` | — |

---

## 부록 A. 아이콘 레지스트리 (viewBox 24×24, stroke 1.65)

원본 HTML `paths` 객체 계승분 + 숏폼용 신규분.

| key | 출처 | path `d` |
|---|---|---|
| `app` | 원본 `term` | `M3 4h18v16H3zM7 9l3 3-3 3m6 0h4` |
| `kernel` | 원본 `shield` | `M12 2 4 5v6c0 5 4 9 8 11 4-2 8-6 8-11V5zM9 12l2 2 4-5` |
| `hardware` | 원본 `cpu` | `M5 5h14v14H5zM9 9h6v6H9zM9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3m14-6h3m-3 6h3` |
| `mcu` | 원본 `cpu` | (hardware와 동일) |
| `stack` | 원본 | `M12 3 2 8l10 5 10-5-10-5ZM2 12l10 5 10-5M2 16l10 5 10-5` |
| `flow` | 원본 | `M4 3h6v5H4zM14 16h6v5h-6zM7 8v8q0 2 2 2h5M15 5h4v6m-3-3 3 3 3-3` |
| `box` | 원본 | `M12 2 3 7v10l9 5 9-5V7l-9-5ZM3 7l9 5 9-5M12 12v10M7 4.7l9.2 5.1` |
| `check` | 원본 | `m5 12 4 4L19 6` |
| `arrow` | 원본 | `M4 12h16m-7-7 7 7-7 7` |
| `x` | 원본 | `M5 5l14 14M19 5 5 19` |
| `tip` | 원본 | `M12 8v.1M12 11v6M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0` |
| `swap` | 원본 | `M3 7h17l-4-4M21 17H4l4 4` |
| `play` | 원본 | `M6 3l14 9-14 9Z` |
| `quiz` | 원본 | `M9 5H5v17h14V5h-4M9 3h6v4H9zM8 14l3 3 5-6` |
| `board` | 신규 (SBC 보드) | `M2 6h20v12H2zM5 9h5v6H5zM13 9h6M13 12h6M13 15h3M6 18v2m4-2v2m4-2v2m4-2v2` |
| `led` | 신규 | `M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.3 1.1 2.2h5c0-.9.4-1.6 1.1-2.2A6 6 0 0 0 12 3Z` |
| `comment` | 신규 | `M4 4h16v12H9l-5 4ZM8 9h8M8 12h5` |
| `code` | 신규 | `M8 7l-5 5 5 5M16 7l5 5-5 5M14 4l-4 16` |
| `multi` | 신규 (여러 앱) | `M3 3h8v8H3zM13 3h8v8h-8zM3 13h8v8H3zM13 13h8v8h-8z` |
| `arrow_down` | 신규 | `M12 4v16m-7-7 7 7 7-7` |

---

## 부록 B. JSON Schema (draft 2020-12)

> 길이 제약(`maxLength`)은 코드포인트 기준이므로 한글 1자 = 1. 스키마로 표현 불가한 교차 규칙(R3, R6~R9, R11~R12)은 엔진 검증기에서 처리한다.

```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "shorts-storyboard-3.0",
  "type": "object",
  "additionalProperties": false,
  "required": ["schema_version", "episode", "voice", "timing", "scenes"],
  "properties": {
    "schema_version": { "enum": ["1.0", "2.1", "3.0"] },
    "episode": {
      "type": "object",
      "additionalProperties": false,
      "required": ["id", "series", "title", "topic", "source", "duration", "fps", "canvas"],
      "properties": {
        "id": { "type": "string", "pattern": "^ep[0-9]{2,3}$" },
        "series": { "type": "string" },
        "title": { "type": "string" },
        "topic": { "type": "string" },
        "source": { "type": "string" },
        "duration": { "type": "number", "minimum": 32, "maximum": 60 },
        "fps": { "enum": [60, 30] },
        "canvas": {
          "type": "object", "additionalProperties": false, "required": ["w", "h"],
          "properties": { "w": { "const": 1080 }, "h": { "const": 1920 } }
        },
        "theme": { "enum": ["dark-mint", "dark-mint-pixel"] },
        "show_progress": { "type": "boolean" },
        "mascot": {
          "type": "object",
          "additionalProperties": false,
          "required": ["name", "sprite"],
          "properties": {
            "name": { "type": "string", "maxLength": 14 },
            "sprite": { "type": "string" },
            "style": { "enum": ["8bit-rpg", "corner"] }
          }
        }
      }
    },
    "voice": {
      "type": "object", "additionalProperties": false, "required": ["engine", "voice"],
      "properties": {
        "engine": { "type": "string" }, "voice": { "type": "string" },
        "rate": { "type": "string", "pattern": "^[+-][0-9]{1,3}%$" },
        "pitch": { "type": "string", "pattern": "^[+-][0-9]{1,3}Hz$" }
      }
    },
    "timing": {
      "type": "object", "additionalProperties": false, "required": ["mode"],
      "properties": {
        "mode": { "enum": ["estimated", "tts"] },
        "audio": { "type": "string" }
      }
    },
    "scenes": { "type": "array", "minItems": 8, "maxItems": 9, "items": { "$ref": "#/$defs/scene" } }
  },
  "$defs": {
    "cue": {
      "oneOf": [
        { "type": "number", "minimum": 0 },
        {
          "type": "object", "additionalProperties": false, "required": ["line", "word"],
          "properties": { "line": { "type": "integer", "minimum": 0, "maximum": 2 }, "word": { "type": "integer", "minimum": 0 } }
        }
      ]
    },
    "icon": {
      "enum": ["app", "kernel", "hardware", "mcu", "stack", "flow", "box", "check", "arrow", "x", "tip", "swap", "play", "quiz",
               "board", "led", "comment", "code", "multi", "arrow_down"]
    },
    "ascii_tag": { "type": "string", "pattern": "^[A-Z0-9 .\\-/·]+$" },
    "ko_short": { "type": "string", "minLength": 1 },
    "headline": {
      "type": "object", "additionalProperties": false, "required": ["text", "accent"],
      "properties": {
        "text": { "type": "string", "minLength": 1, "maxLength": 10 },
        "accent": { "type": "array", "maxItems": 2, "items": { "type": "string", "minLength": 1 } }
      }
    },
    "chip": {
      "type": "object", "additionalProperties": false, "required": ["text", "tone"],
      "properties": {
        "text": { "type": "string", "minLength": 1, "maxLength": 8 },
        "tone": { "enum": ["default", "accent"] },
        "at": { "$ref": "#/$defs/cue" },
        "strike_at": { "$ref": "#/$defs/cue" }
      }
    },
    "word_timing": {
      "type": "object", "additionalProperties": false, "required": ["w", "t0", "t1"],
      "properties": { "w": { "type": "string" }, "t0": { "type": "number", "minimum": 0 }, "t1": { "type": "number", "minimum": 0 } }
    },
    "narration": {
      "type": "object", "additionalProperties": false, "required": ["id", "text", "start", "end"],
      "properties": {
        "id": { "type": "string", "pattern": "^s[0-9]{2}n[1-3]$" },
        "text": { "type": "string", "minLength": 12, "maxLength": 20 },
        "tts": { "type": "string" },
        "start": { "type": "number", "minimum": 0 },
        "end": { "type": "number", "minimum": 0 },
        "emphasis": { "type": "array", "maxItems": 1, "items": { "type": "integer", "minimum": 0 } },
        "words": { "type": "array", "items": { "$ref": "#/$defs/word_timing" } }
      }
    },
    "scene": {
      "type": "object", "additionalProperties": false,
      "required": ["id", "phase", "start", "end", "eyebrow", "headline", "component", "chips", "narration"],
      "properties": {
        "id": { "type": "string", "pattern": "^s0[1-9]$" },
        "phase": { "enum": ["hook", "myth", "core", "rehook", "conclusion", "summary"] },
        "start": { "type": "number", "minimum": 0 },
        "end": { "type": "number", "minimum": 0 },
        "eyebrow": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 28 }] },
        "headline": { "$ref": "#/$defs/headline" },
        "mascot": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "mood": { "enum": ["talk", "question", "alert", "explain", "celebrate"] },
            "position": { "enum": ["left", "right"] },
            "bubble": { "type": "string", "maxLength": 4 }
          }
        },
        "component": {
          "oneOf": [
            { "$ref": "#/$defs/hook_card" }, { "$ref": "#/$defs/stack_diagram" }, { "$ref": "#/$defs/versus_card" },
            { "$ref": "#/$defs/flow_card" }, { "$ref": "#/$defs/summary_card" }
          ]
        },
        "chips": { "type": "array", "minItems": 2, "maxItems": 3, "items": { "$ref": "#/$defs/chip" } },
        "narration": { "type": "array", "minItems": 1, "maxItems": 3, "items": { "$ref": "#/$defs/narration" } },
        "director_note": { "type": "string" }
      }
    },
    "badge": {
      "type": "object", "additionalProperties": false, "required": ["text", "tone", "at"],
      "properties": {
        "text": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 6 }] },
        "tone": { "enum": ["accent", "outline", "warn"] },
        "at": { "$ref": "#/$defs/cue" }
      }
    },
    "hook_card": {
      "type": "object", "additionalProperties": false, "required": ["type", "variant", "badge"],
      "properties": {
        "type": { "const": "hook_card" },
        "variant": { "enum": ["pair", "single"] },
        "badge": { "$ref": "#/$defs/badge" },
        "items": {
          "type": "array", "minItems": 2, "maxItems": 2,
          "items": {
            "type": "object", "additionalProperties": false, "required": ["label", "sub", "icon", "at"],
            "properties": {
              "label": { "type": "string", "minLength": 1, "maxLength": 6 },
              "sub": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 14 }] },
              "icon": { "$ref": "#/$defs/icon" },
              "at": { "$ref": "#/$defs/cue" }
            }
          }
        },
        "keyword": {
          "type": "object", "additionalProperties": false, "required": ["text", "at"],
          "properties": { "text": { "type": "string", "minLength": 1, "maxLength": 6 }, "at": { "$ref": "#/$defs/cue" } }
        },
        "strike": {
          "type": "object", "additionalProperties": false, "required": ["at"],
          "properties": { "at": { "$ref": "#/$defs/cue" } }
        },
        "reveal": {
          "type": "object", "additionalProperties": false, "required": ["text", "at"],
          "properties": {
            "text": { "type": "string", "minLength": 1, "maxLength": 6 },
            "icon": { "$ref": "#/$defs/icon" },
            "at": { "$ref": "#/$defs/cue" }
          }
        }
      },
      "allOf": [
        { "if": { "properties": { "variant": { "const": "pair" } } },
          "then": { "required": ["items"], "not": { "anyOf": [{ "required": ["keyword"] }, { "required": ["strike"] }, { "required": ["reveal"] }] } } },
        { "if": { "properties": { "variant": { "const": "single" } } },
          "then": { "required": ["keyword"], "not": { "required": ["items"] } } }
      ]
    },
    "stack_layer": {
      "type": "object", "additionalProperties": false, "required": ["key", "label", "sub", "icon", "state"],
      "properties": {
        "key": { "enum": ["app", "kernel", "hw"] },
        "label": { "type": "string", "minLength": 1, "maxLength": 6 },
        "sub": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 12 }] },
        "icon": { "$ref": "#/$defs/icon" },
        "state": { "enum": ["present", "absent"] }
      }
    },
    "stack_diagram": {
      "type": "object", "additionalProperties": false, "required": ["type", "mode", "layers", "focus", "link"],
      "properties": {
        "type": { "const": "stack_diagram" },
        "mode": { "enum": ["linux", "baremetal"] },
        "layers": {
          "type": "array", "minItems": 3, "maxItems": 3,
          "prefixItems": [
            { "allOf": [{ "$ref": "#/$defs/stack_layer" }, { "properties": { "key": { "const": "app" } } }] },
            { "allOf": [{ "$ref": "#/$defs/stack_layer" }, { "properties": { "key": { "const": "kernel" } } }] },
            { "allOf": [{ "$ref": "#/$defs/stack_layer" }, { "properties": { "key": { "const": "hw" } } }] }
          ]
        },
        "focus": {
          "type": "array", "minItems": 1, "maxItems": 3,
          "items": {
            "type": "object", "additionalProperties": false, "required": ["layer", "at"],
            "properties": { "layer": { "enum": ["app", "kernel", "hw"] }, "at": { "$ref": "#/$defs/cue" } }
          }
        },
        "link": { "enum": ["through", "bypass"] },
        "bypass_at": { "$ref": "#/$defs/cue" }
      },
      "if": { "properties": { "link": { "const": "bypass" } } },
      "then": { "required": ["bypass_at"] }
    },
    "versus_side": {
      "type": "object", "additionalProperties": false, "required": ["title", "tag", "icon"],
      "properties": {
        "title": { "type": "string", "minLength": 1, "maxLength": 6 },
        "tag": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 12 }] },
        "icon": { "$ref": "#/$defs/icon" }
      }
    },
    "versus_card": {
      "type": "object", "additionalProperties": false, "required": ["type", "left", "right", "rows"],
      "properties": {
        "type": { "const": "versus_card" },
        "left": { "$ref": "#/$defs/versus_side" },
        "right": { "$ref": "#/$defs/versus_side" },
        "rows": {
          "type": "array", "minItems": 1, "maxItems": 3,
          "items": {
            "type": "object", "additionalProperties": false, "required": ["label", "left", "right", "accent", "at"],
            "properties": {
              "label": { "type": "string", "minLength": 1, "maxLength": 5 },
              "left": { "type": "string", "minLength": 1, "maxLength": 5 },
              "right": { "type": "string", "minLength": 1, "maxLength": 5 },
              "accent": { "enum": ["left", "right", "none"] },
              "at": { "$ref": "#/$defs/cue" }
            }
          }
        }
      }
    },
    "flow_card": {
      "type": "object", "additionalProperties": false, "required": ["type", "orientation", "steps"],
      "properties": {
        "type": { "const": "flow_card" },
        "orientation": { "enum": ["vertical", "horizontal"] },
        "steps": {
          "type": "array", "minItems": 3, "maxItems": 3,
          "items": {
            "type": "object", "additionalProperties": false, "required": ["label", "sub", "icon", "at"],
            "properties": {
              "label": { "type": "string", "minLength": 1, "maxLength": 6 },
              "sub": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 10 }] },
              "icon": { "$ref": "#/$defs/icon" },
              "at": { "$ref": "#/$defs/cue" }
            }
          }
        }
      }
    },
    "summary_card": {
      "type": "object", "additionalProperties": false, "required": ["type", "line", "pairs", "comment"],
      "properties": {
        "type": { "const": "summary_card" },
        "line": {
          "type": "object", "additionalProperties": false, "required": ["text", "accent", "at"],
          "properties": {
            "text": { "type": "string", "minLength": 1, "maxLength": 12 },
            "accent": { "type": "array", "maxItems": 2, "items": { "type": "string" } },
            "at": { "$ref": "#/$defs/cue" }
          }
        },
        "pairs": {
          "type": "array", "maxItems": 2,
          "items": {
            "type": "object", "additionalProperties": false, "required": ["left", "right", "accent", "at"],
            "properties": {
              "left": { "type": "string", "minLength": 1, "maxLength": 6 },
              "right": { "type": "string", "minLength": 1, "maxLength": 6 },
              "accent": { "type": "boolean" },
              "at": { "$ref": "#/$defs/cue" }
            }
          }
        },
        "comment": {
          "type": "object", "additionalProperties": false, "required": ["badge", "text", "icon", "pulse", "at"],
          "properties": {
            "badge": { "allOf": [{ "$ref": "#/$defs/ascii_tag" }, { "maxLength": 10 }] },
            "text": { "type": "string", "minLength": 1, "maxLength": 14 },
            "icon": { "$ref": "#/$defs/icon" },
            "pulse": { "type": "boolean" },
            "at": { "$ref": "#/$defs/cue" }
          }
        }
      }
    }
  }
}
```
