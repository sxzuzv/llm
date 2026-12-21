# trip-mate-lc

여행 도우미 웹앱의 LangChain 저장소입니다. 장소 · 찜 · 내 일정 · 의미 검색은 들어 있고, AI 기능은 LangChain으로 새로 만듭니다. `backend/`는 FastAPI 서버, `frontend/`는 React 화면입니다.

## 기능

| 기능 | 화면 | 엔드포인트 |
| --- | --- | --- |
| 장소 목록 · 검색 | `/` · `/places` | 키워드 검색 `GET /api/places?q=` · 문장 검색 `GET /api/places/similar?q=` |
| 장소 상세 | `/places/:contentid` | `GET /api/places/{contentid}` |
| 찜 | `/favorites` | `GET /api/favorites` · `PUT` · `DELETE /api/favorites/{contentid}` |
| 내 일정 | `/trips` · `/trips/:id` | `/api/trips` · `/api/trips/{trip_id}/places` |
| 채팅 | `/chat` | `POST /api/chat` — 서버 코드 없음 |

- 채팅은 화면만 존재, 서버는 LangChain으로 새로 만든다.
- `documents` 테이블에 장소마다 글(소개 · 이용 정보)과 벡터가 들어간다.

## 폴더 구조

```
trip-mate-lc/
├── CLAUDE.md            # Claude Code에게 주는 약속
├── .claude/settings.json  # Claude Code 권한
├── compose.yaml         # DB(PostgreSQL + pgvector) 컨테이너
├── spec/               # 기능마다 스펙(주소 · 응답 · 화면 경로)
├── screenshots/        # 화면 스크린샷
├── data/
│   ├── places.json            # 경주 장소(TourAPI)
│   ├── place_vectors.json     # 장소 벡터
│   ├── clean/intro.json       # 장소 글(소개 · 이용 정보)
│   ├── document_vectors.json  # 장소 글 벡터
│   └── wiki_docs.json         # 위키 글(load_wiki.py가 쪼개 넣는다)
├── backend/
│   ├── main.py          # 앱 · 라우터 붙이는 곳
│   ├── config.py        # .env 읽기
│   ├── database.py      # engine · SessionLocal · Base
│   ├── models.py        # 테이블(places · trips · trip_places · favorites · documents · pdf_chunks · bookings)
│   ├── schemas.py       # 요청 · 응답 모양
│   ├── deps.py          # get_db · Voyage 클라이언트
│   ├── routers/         # places · trips · favorites · chat(일정별 채팅) · uploads(여행 서류)
│   ├── ai/              # AI 공통 코드
│   │   ├── llm.py             # 채팅 모델 · 임베딩 모델
│   │   ├── store.py           # 벡터 검색(places · documents · pdf_chunks) · 리랭커
│   │   └── upload_graph.py    # 여행 서류 처리 그래프(분류 → 안내 문서 저장 · 예약 추출)
│   ├── eval/            # 글 검색 점수 재기(doc_eval.json · score.py · hyde.py)
│   ├── tests/           # pytest(test_contract_*는 계약 테스트)
│   ├── alembic/         # 테이블 리비전(0001 ~ 0008)
│   └── scripts/         # 데이터 넣기 · 모으기
│       ├── seed.py            # places.json · 장소 벡터 → DB
│       ├── load_documents.py  # 장소 글 · 글 벡터 → documents
│       ├── load_wiki.py       # 위키 글 쪼개기 · 임베딩 → documents
│       ├── collect_area.py    # TourAPI 지역 장소 받기 → places · documents
│       ├── reembed.py         # 임베딩 모델을 바꿨을 때 places · documents 벡터 다시 만들기
│       └── collect_intro.py   # TourAPI 음식점 이용 정보를 받아 본 스크립트(결과는 data/clean/intro.json에 있어 돌리지 않는다)
└── frontend/
    ├── e2e/             # Playwright(브라우저) 테스트
    ├── playwright.config.js
    └── src/
        ├── main.jsx         # 시작 · Provider
        ├── App.jsx          # 메뉴 · 경로
        ├── api.js           # 서버 요청 · 스트리밍 받기 · 파일 올리기
        ├── chat.css         # 채팅 말풍선 · 인용 모양
        ├── routes/          # 화면(장소 목록 · 상세 · 일정 목록 · 일정 상세 · 찜)
        ├── components/      # 메뉴 · 장소 카드 · 사진 · 찜 버튼 · 일정에 담기 · 일정별 채팅(TripChat) · 여행 서류(TripUploads)
        └── hooks/           # useFavorites(찜 Context)
```

## 패키지

| 어디 | 패키지 | 쓰는 곳 |
| --- | --- | --- |
| backend | `fastapi[standard]` | 서버 · `fastapi dev` |
| backend | `sqlalchemy` · `psycopg[binary]` · `alembic` | DB 연결 · 테이블 리비전 |
| backend | `pydantic-settings` | `.env` 읽기 |
| backend | `voyageai` · `pgvector` | 임베딩 · 벡터 컬럼 |
| backend (dev) | `pytest` | 테스트 |
| frontend | `react-router` | 화면 경로 |
| frontend | `bootstrap` · `bootstrap-icons` | 화면 꾸미기 · 아이콘 |

저장소 내려받은 후 `uv sync` · `npm install`, 새 프로젝트에서 처음부터 넣을 때는 아래와 같이 설치한다.

```bash
cd backend
uv add "fastapi[standard]" sqlalchemy "psycopg[binary]" alembic pydantic-settings voyageai pgvector
uv add --dev pytest
uv add langchain-voyageai langchain-postgres
uv add langchain-ollama pypdf
```

```bash
cd frontend
npm install react-router bootstrap bootstrap-icons
```

## 실행

```bash
cp backend/.env.example backend/.env     # POSTGRES_PASSWORD · DB_URL · ANTHROPIC_API_KEY · VOYAGE_API_KEY를 내 값으로
docker compose --env-file backend/.env up -d     # DB 비밀번호를 .env에서 가져온다
```

```bash
cd backend
uv sync
uv run alembic upgrade head
uv run python scripts/seed.py
uv run python scripts/load_documents.py
uv run fastapi dev
```

```bash
cd frontend
npm install
npm run dev
```

## 테스트

```bash
cd backend
uv run pytest -q
```

- 테스트는 실제 DB(시드한 경주 장소 · 받아 넣은 장소) 데이터를 기반으로 한다. 장소 수는 테스트에 숫자로 적지 않는다.

## 검색 평가

글 검색(`search_documents`)에 리랭커를 붙이기 전과 후를 `backend/eval/score.py`로 비교했다.

```bash
cd backend
uv run python eval/score.py
```

- 평가 세트: `eval/doc_eval.json`의 질문 20개. 질문마다 정답 글이 정해져 있다.
- 방법: 질문으로 후보 20개를 뽑은 뒤, 위에서 5개 안에 정답 글이 있는지 본다. 리랭커 전은 후보를 그냥 위에서 5개 자르고, 리랭커 후는 질문과 다시 비교해 5개를 고른다.

| 구분 | 상위 5개 안에서 정답을 찾은 질문 | 정확도 |
| --- | --- | --- |
| 리랭커 전 | 20개 중 17개 | 85% |
| 리랭커 후 (`rerank-2.5-lite`) | 20개 중 19개 | 95% |

- 정답이 1위가 아니었던 질문 4개(2위 3개 · 3위 1개)는 모두 1위가 됐다.
- 아직 못 찾는 질문: "경주 첨성대 이용 시간 쉬는 날 주차"
- 질문이 20개뿐이라 참고용 숫자다. DB 내용이 바뀌면 결과도 달라질 수 있다.

## Claude Code 설정

`.claude/settings.json`

- `deny` — `.env` 읽기 · 고치기, 계약 테스트 고치기, `git commit` · `git push`
- `ask` — `backend/tests/` 고치기
- Stop 훅 — Claude가 답을 끝낼 때 `pytest`를 실행한다. 실패하면 Claude가 이어서 고친다.

## 데이터

- `data/places.json` · `data/clean/intro.json`은 한국관광공사 TourAPI의 경주 장소 스냅숏
- 벡터 파일은 Voyage `voyage-4-lite`(1024차원)로 만든다.
- 사진(`firstimage`)은 출처 "한국관광공사"를 함께 보여준다.

## 현재 구조

채팅 ▸ claude haiku 5.5 ▸ 자연어를 주면 계산된 토큰을 반환 ▸
임베딩 ▸ voyage 4 lite ▸ 글을 숫자로 변경
벡터 DB ▸ postgres pgvector ▸ 벡터화된 정보를 저장
