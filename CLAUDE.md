# 201 소재타임스 — CLAUDE.md

## 개요
반도체·소재·희귀금속·산업재 전문 뉴스 자동 생성 사이트. 매일 기사 **3개** + 시세 데이터 자동 발행.

- **GitHub 저장소:** `tugman77/materials-news`
- **배포 방식:** GitHub Pages (main 브랜치 / root 디렉터리)
- **AI 모델:** `claude-sonnet-4-6`
- **DB:** 없음 (JSON 파일 기반)

### 발행 하이브리드 — 구독코인 우선 + API코인 백업
1. **로컬 구독코인:** launchd `com.aios.sojaetimes` **KST 03:00** → `소재타임스_로컬발행.command` (수집→생성→검수→기사기획브리핑→push). `LLM_BACKEND=claude_code` 헤드리스.
2. **클라우드 API코인:** Actions `자동기사생성.yml` **KST 06:00**. `articles.json`에 오늘 날짜 있으면 skip → 로컬 성공 시 API코인 미사용.

**백엔드 스위치** (`llm_backend.py`): `LLM_BACKEND=claude_code`(구독) / 미설정=`api`(SDK).

---

## 브랜드 정보

| 항목 | 내용 |
|------|------|
| **제호** | 소재타임스 / MATERIALS TIMES |
| **도메인** | materialtimes.co.kr (비아웹, 만료 2027-07-07) |
| **현재 URL** | www.materialtimes.co.kr |
| **텔레그램** | @materialtimes (공개 채널) |
| **브랜드 색상** | 블루 `#0057a8` + 레드 `#c8102e` |

브랜드 자산: `python3 scripts/make_logos.py` → `images/`에 logo-rect/square/og-default/favicon 생성.
헤더 로고는 텍스트 조판(`.logo-kr`/`.logo-en`) 유지 — 이미지 교체 금지.

### 텔레그램 발행

| 환경변수 | 목적지 | 용도 |
|---------|--------|------|
| `TELEGRAM_CHAT_ID` | 대표님 개인 | 운영 알림 (검수·실패) |
| `TELEGRAM_CHANNEL_ID` | @materialtimes | 독자용 다이제스트 (정적 페이지 링크) |

일일 3건은 1개 메시지로 묶는다. 관리자 알림을 없애지 말 것.

---

## 파일 구조

```
소재타임스/
├── 기사자동생성.py       ← RSS 수집 → Claude API → JSON 저장 → 채널 발행
├── 기사검수.py           ← 이미지·중복·사실성 검수 + Telegram 보고
├── 기사기획브리핑.py      ← 기사 기획 에이전트 (구독코인, 텔레그램 발송)
├── 정적페이지생성.py      ← archive/*.json → news/*.html + sitemap/rss/robots
├── 이미지필터.py          ← 키워드 한정어 + 태그 기반 오매칭 방지 (시그널코리아 동일)
├── 이미지소스.py          ← Unsplash·Pexels·Pixabay 통합 (시그널코리아 동일)
├── 이미지풀.py            ← 카테고리별 큐레이션 풀 (로컬+원격, LRU)
├── 이미지생성.py          ← AI 설명 도식 생성 + 스톡 사진 적합성 판정 (ChatGPT/Codex 구독, 로컬 맥 전용)
├── 뉴스레터생성.py        ← 주간 뉴스레터 (금 08:00, newsletter/*.html)
├── llm_backend.py        ← 구독/API 백엔드 스위치
├── articles.json         ← 최신 기사 데이터
├── index.html            ← 홈 (히어로 + 카테고리 + 최신 피드)
├── article.html          ← 기사 본문
├── category.html         ← 카테고리 목록
├── search.html           ← 검색 결과
├── about/advertising/privacy/terms.html
├── archive/              ← 날짜별 JSON. index.json은 매 발행 때 파일 목록에서 다시 만든다(상한 없음, 2026-10-26)
├── news/                 ← 정적 HTML (크롤러용)
├── images/               ← 기사 이미지 + 브랜드 자산
├── images/pool/          ← 자체 호스팅 풀 이미지
├── sojaetimes/           ← 뉴스 수집 파이프라인 (collect.py, briefing_*.json)
├── scripts/              ← make_logos.py, 풀수집.py
└── .github/workflows/    ← 자동기사생성.yml (06:00), 주간뉴스레터.yml (금 08:00)
```

> **이미지필터.py·이미지소스.py는 시그널코리아와 동일 파일** — 한쪽을 고치면 반대쪽에도 복사.

---

## 기사 생성 구조

1. RSS 수집 (전자신문, 한국경제, 연합뉴스, Google뉴스 4종) → 최대 30건
2. Claude API `save_articles` tool_use로 기사 **3건** 생성 (`ARTICLE_COUNT`)
3. 이미지: Unsplash → Pexels → Pixabay → **AI 도식(로컬만)** → 큐레이션 풀 → picsum(최종 폴백). 스톡 사진은 ChatGPT가 기사와 맞는지 보고, 안 맞으면 AI 도식으로 바꾼다
4. `기사검수.py` (이미지·중복·사실성 검수 + Telegram 보고)
5. `articles.json` + `archive/YYYY-MM-DD.json` 저장

- **body**: `array[string]` (보통 8~13단락, 본문 1,800~2,600자 목표 — 2026-11-24 대표님 지시로 1,100자 상한 폐지. 조각 단락은 `_mend_body`가 앞 단락에 붙임. 수집 0건이면 생성 중단)
- **review**: 검수 결과. 2026-10-26부터 `archive/{날짜}.json`에도 저장
- **max_tokens**: 32,000 / **effort**: `"low"` (생성), `medium` (검수)
- **카테고리**: `반도체소재` / `희귀금속` / `산업재` / `글로벌`
- **기사 필드**: `why_important`(120자, 산업 관점), `sources`(원천 매체 2~5개), `reference_date`(YYYY-MM-DD) — 전부 optional
- **편집국 브리핑**: `editorial_briefing`(문자열) + `editorial_briefing_v2`({headline, points}) — v2 우선

### 취재 내용 충실도 (2026-11-24 대표님 지시)
- 요약에서 멈추지 않고 원문 속 배경·이전 경과·세부 수치와 비교 기준·기술의 역할·추진 과정·적용 조건·후속 일정을 본문에 충분히 반영한다. 각 문단은 새 정보나 이해에 필요한 설명을 보탠다.
- `원문수집.PROMPT_CHARS=6000`으로 원문 후반까지 전달한다. `원문수집.py`는 시그널코리아와 동일하게 유지한다.
- 같은 사건의 원문은 교차 활용하되 독립적인 출처인지 구분한다. 자료가 부족하면 다른 사건을 먼저 검토하고, 그래도 부족하면 확인된 내용만 짧게 쓴다.
- 글자 수는 목표다. 원문 베낌·반복·근거 없는 전망·인용으로 늘리지 않는다. 기존 원문 대조·베낌 검사·검수 게이트를 유지한다.

### 건수·중복 관리
`ARTICLE_COUNT` 한 곳에서 정한다(환경변수로 override 가능). 프롬프트·스키마가 참조하므로 **숫자를 다른 곳에 쓰지 말 것.**

중복 판정 `check_duplicate_articles()`:
- **이벤트 쿨다운**: `is_event_key()`로 이벤트어가 든 조합 지문만 통과 (`콩고+붕괴` ✅ / `중국` ❌)
- **키워드 겹침**: 양쪽 지문 3개↑, 겹침 2개↑, 조합 포함 필수
- `_WORD_PATTERNS`에 단어 추가 시 **다른 뜻으로 쓰이는지** 확인 (부상/폭발/인도/사고 전례)

**같은 날 중복** `same_event_reason()`(2026-12-24): 출처 주소가 겹치거나 제목 2-gram 유사도 25% 이상이면 같은 사건으로 보고 뒤 기사를 뺀다. 보충 생성 때는 확정 기사가 쓴 자료를 후보에서 뺀다.

### 대표 사진 캡션
`DEFAULT_IMAGE_CAPTION` = "[자료사진] 기사와 무관한 이미지입니다."
출력 위치: `article.html` + `정적페이지생성.py` — 문구 변경 시 **두 곳 동시** 수정.
AI 도식을 쓴 기사는 `image_caption` = "[AI 생성 일러스트] 기사 내용을 설명하는 도식이며 실제 사진이 아닙니다."(`이미지생성.CAPTION`), `image_ai: true`. 두 화면 모두 `image_caption`을 우선 쓰므로 HTML은 그대로다. 실제 사진으로 바뀌면 `이미지생성.mark()`가 AI 캡션을 거둔다(수동 기사의 직접 쓴 캡션은 건드리지 않음).

---

## 이미지 관리

### 소스 우선순위 (`이미지소스.available_sources()` 한 곳에서 관리)
| 순위 | 소스 | 환경변수 |
|------|------|---------|
| 1 | Unsplash | `UNSPLASH_ACCESS_KEY` |
| 2 | Pexels | `PEXELS_API_KEY` |
| 3 | Pixabay | `PIXABAY_API_KEY` |
| 4 | 큐레이션 풀 | — |
| 5 | picsum | — (내용 무관, **여기까지 오면 실패**) |

### AI 설명 도식 (2026-11-22, `이미지생성.py`)
- 실제 사진이 기사와 맞으면 그대로 쓴다. ① 스톡 사진을 ChatGPT(이미지 입력, `FIT/MISMATCH`)가 보고 안 맞다고 하면 ② 검색이 실패해 풀·picsum으로 떨어질 자리에 **AI 도식**(플랫 벡터, 사이트 블루·레드, 가로 1200px JPEG)을 만든다. 기사 1건 약 40~50초, 코인은 ChatGPT 구독.
- 프롬프트 금지: 글자·숫자·로고·실존 인물·국기·실제 건물·기업 표시·사진처럼 보이는 연출. 시험에서 정부 건물·성조기가 멋대로 들어간 적이 있어 넣은 규칙이다 — 규칙을 풀지 말 것.
- **로컬 맥 전용.** `GITHUB_ACTIONS` 환경이나 codex가 없으면 아무것도 안 하고 기존 경로(스톡→풀)를 쓴다. 로그인 만료·한도 오류를 만나면 그 실행은 AI를 건너뛴다.
- 끄기: `AI_IMAGE=0`(전부) · `AI_IMAGE_VISION=0`(사진 적합성 판정만 끔 → 검색 실패 때만 AI).
- 호출부 두 곳(`기사자동생성.py _download_single_image`·`기사검수.py download_image`)의 소스 순서가 같아야 한다. 캡션은 호출부가 `이미지생성.mark(article, path in AI_IMAGE_PATHS)`로 붙인다.
- 시그널코리아 적용은 2주 시범 뒤 판단(`이미지생성.py`는 같은 파일을 복사한다).

### AI 실사 이미지 시범 (2026-11-25 ~ 12-09, 대표님 결정 — 소재타임스만)
- 스톡 사진이 안 맞거나 검색이 실패해 AI로 넘어갈 때, 기사의 중심이 **사물**(소재·금속·광물·부품·장비·공정)이면 사진처럼 보이는 정물 이미지, 정책·무역 흐름·시장이면 도식. Codex 한 번 호출에서 고르고 마지막 줄 `PHOTO`/`DIAGRAM`.
- **원문(보도) 사진을 바탕으로 만들지 않는다** — 2차 저작물·가짜 보도사진 위험(대표님과 합의). 사건이 아니라 사물만.
- 실사는 만든 뒤 금지 요소(사람·얼굴·손, 글자·숫자, 로고, 국기, 실존 건물, 사건 장면)를 이미지로 다시 판정(`_photo_clean`) → 걸리거나 판정 실패면 도식으로 다시 만든다.
- 캡션: 실사 `PHOTO_CAPTION` 「[AI 생성 이미지] 기사 내용을 바탕으로 만든 참고 이미지이며 실제 사진이 아닙니다.」, 도식 `CAPTION`. 기사 필드 `image_ai_type`(photo/diagram). 호출부·HTML은 그대로(`image_caption` 우선).
- 시험(11-25): 은 페이스트·갈륨 잉곳 → 실사(약 51~55초, 판정 포함), 수출규제 → 도식(44초).
- 끄기 `AI_IMAGE_PHOTO=0`(도식만). 시범 종료 12-09에 대표님이 이미지 모아 보고 시그널코리아 적용 여부 결정. 시그널코리아 `이미지생성.py`는 아직 예전 판(복사하지 않음).

### 핵심 규칙
- **오매칭 방지** (`이미지필터.py`): 검색 전 `refine_keyword()`로 한정어 부착, 검색 후 `is_offtopic()`으로 태그 거부. 차단어에 `wafer`/`plate`/`sheet`/`crystal` 넣지 말 것.
- **중복 방지 3중**: ① cross-category 중복 금지 ② run 내 재사용 금지 ③ MD5 바이너리 중복 금지
- **풀 MD5를 영구 해시에 넣지 말 것** — URL이 고정이라 한 번 넣으면 그 photo-ID가 영구 차단, 풀이 서서히 죽는다. 풀은 `_run_hashes`(이번 실행)만 대조.
- 풀: 로컬+원격 78장 (카테고리당 18~20). 추가: `scripts/풀수집.py` (수집→대지→확정 3단계)

---

## UI/UX 규칙

### 페이지·네비게이션
| 파일 | 역할 | URL |
|------|------|-----|
| `index.html` | 홈 | `/` |
| `article.html` | 기사 본문 | `?id=N` / `?date=YYYY-MM-DD&id=N` |
| `category.html` | 카테고리 목록 | `?cat=반도체소재` |
| `search.html` | 검색 결과 | `?q=검색어` |

- **3개 파일(index·article·category) 네비 항목 반드시 동일** — 하나 수정 시 나머지도 함께
- 네비: 전체 / 반도체·소재 / 희귀금속·광물 / 산업재·화학 / 글로벌공급망
- 검색어 하이라이트: `reTest`(i flag, 필터용) / `reHL`(gi flags, 하이라이트용) 분리 (g flag `lastIndex` 오염 방지)

### 중복 노출 차단 (핵심 원칙)
1. 히어로 기사 → 카테고리 섹션·최신 피드에 재노출 금지
2. 카테고리 섹션 기사 → 최신 피드에 재노출 금지
3. 동일 기사가 같은 카테고리 섹션에 2회 이상 노출 금지
4. 모바일에서 카테고리 섹션은 2열(`repeat(2, 1fr)`) 표시

### 쿠팡 파트너스 광고
- **trackingCode**: AF9787280 / **렌더링**: `<iframe>` — 동적 script 주입 금지 (동작 안 함)

| 위치 | iframe | id | CSS |
|------|--------|-----|-----|
| 본문 중간 | `coupang-ad.html` | 970645 | `.coupang-mid-ad` |
| 본문 하단 | `coupang-ad-leaderboard.html` | 1000915 | `.coupang-leader-ad` |
| 사이드바 | 정적 script 쌍 | 970543 | `.sb-coupang` |

---

## 재발 방지 규칙 (과거 버그에서 추출)

| 규칙 | 이유 |
|------|------|
| 헤드리스 cwd를 `~/Desktop` 아래로 돌리지 말 것 | macOS TCC가 launchd에서 무한 블록 |
| 생성 호출은 `effort="low"` 유지 | medium이면 사고 토큰이 32k 상한을 먹어 JSON 잘림 |
| 워크플로에 `permissions: contents: write` 필수 | 없으면 push 403 (주간뉴스레터에서 2주 누락) |
| 워크플로 `git add`에 `news/ sitemap.xml rss.xml robots.txt` 포함 | 빠지면 정적 페이지 전량 404 |
| 풀 이미지 MD5를 `_downloaded_hashes`에 넣지 말 것 | 풀 URL 고정 → 영구 차단 → picsum 폴백 |
| 로컬 python 3.9 — 3.10+ 문법 금지 | `from __future__ import annotations`로 어노테이션만 회피 |
| 프롬프트에 "건수 채우려고 비슷한 사건 늘려 쓰지 말 것" | 자리 비면 모델이 각도 바꿔 중복 생산 |

헤드리스 무응답 진단: 먼저 세션 로그 존재 확인(`~/.claude/projects/`). 없으면 API 전 단계에서 멈춘 것.

---

## 디자인 이력

**2.0 경제신문형 UI (2026-10-22)**: fetch 타임아웃+재시도, 히어로 리드 좌우배치, 카테고리 대표1+텍스트, 요약 박스, 모바일 사이드바 하단 표시.
**3차 메타 강화 (2026-10-25)**: `:root` 토큰 통일, 편집국 브리핑 구조화(v2), "왜 중요한가" 박스, 출처/기준일, 정적 페이지 390건 재생성.

---

## 미완료 배포 항목

- [x] **materialtimes.co.kr 커스텀 도메인 연결** — 2026-10-26 완료. 비아웹 DNS: A 185.199.108~111.153, CNAME www → tugman77.github.io. 저장소 `CNAME` = www.materialtimes.co.kr
- [ ] UNSPLASH_ACCESS_KEY Secret 등록 (선택)

---

## 로컬 실행

```bash
cd "소재타임스"
pip install anthropic feedparser requests
python3 기사자동생성.py      # 기사 생성
python3 기사검수.py          # 검수
python3 정적페이지생성.py     # 정적 페이지 재생성
python3 이미지필터.py        # 필터 자가 검증
python3 이미지풀.py          # 풀 장수·중복 점검
```

## 수집 최신성 (2026-10-26)
- `최신필터.py`(두 매체 공용, 한쪽을 고치면 복사): Google News 검색 RSS에 `when:7d`를 붙이고 발행일 7일 초과 항목은 버린다(날짜 없는 항목은 유지). 이전에는 기간 조건이 없어 수집의 절반 이상이 30일 넘은 기사였고, 몇 달 전 소식을 오늘 기사로 썼다.
- 수집 항목의 `published`는 KST `YYYY-MM-DD`. 프롬프트의 각 자료 옆에 날짜를 붙이고 "시점을 문장에 밝힌다" 규칙을 둔다.

## 소재별 모음 페이지 (2026-12-16)
- `materials/precious-metals.html`(진공증착용 금·은·백금) = `소재모음_틀_귀금속.html` + `소재모음.py`가 고른 기사. `generate_seo_files()`가 끝에서 불러 매일 갱신(AI 없음, 실패해도 발행 계속).
- 화면을 고칠 때는 결과 파일이 아니라 **틀**을 고친 뒤 `python3 소재모음.py`. 기사 고르는 기준은 `MATCH`(제목), 예외는 `PINNED`. '희귀금속'은 귀금속이 아니다.
- 랩소재 제품 표·견적 버튼은 **쇼핑몰 공개 뒤** 추가(시안 `~/My World/80_아이디어/소재모음_시안/귀금속.html`). 기사 본문에는 상품 링크를 넣지 않고, 같은 운영사임을 밝힌다.
