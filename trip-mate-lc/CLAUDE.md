# trip-mate-lc

여행 도우미 웹앱이다. 장소 · 찜 · 내 일정 · 의미 검색은 들어 있다. AI 기능은 LangChain으로 새로 만든다. 나는 결과를 읽고 설명할 수 있을 때 커밋한다.

## 스택 · 폴더 — insta와 같은 모양

- 서버 `backend/` — FastAPI · SQLAlchemy · Alembic · PostgreSQL(`psycopg`) · pgvector · Voyage(`voyageai`) · pytest. 패키지는 `uv`
  - 파일은 `backend/` 바로 아래에 둔다: `main.py` · `config.py` · `database.py` · `models.py` · `schemas.py` · `deps.py` · `routers/` · `scripts/`(데이터 넣기 · 모으기) · `tests/`. `app/` 같은 폴더를 만들지 않는다. `Base`는 `database.py`에(insta와 같다)
  - 설정은 `config.py`의 `Settings`(pydantic-settings)가 `backend/.env`에서 읽는다. `DB_URL`은 내가 만들어 둔다
  - 실행은 `uv run fastapi dev`
  - DB 세션은 `deps.py`의 `SessionDep`으로 받는다(`db: SessionDep`)
  - 서버 주소는 모두 `/api/`로 시작한다
  - CORS로 프론트 주소 `http://localhost:5173`을 허용한다
- 프론트 `frontend/` — React(Vite) · react-router · Bootstrap 5 · bootstrap-icons
  - 프론트는 insta와 같은 나눔: 경로는 `src/App.jsx` · 화면(페이지)은 `src/routes/` · 여러 화면이 같이 쓰는 조각은 `src/components/`(메뉴 `Navbar.jsx` 포함) · Context와 훅은 `src/hooks/`(Context · Provider · 훅을 한 파일에)
  - 서버 요청은 `src/api.js`의 `api(path, options)` 한 곳에서 한다 — insta와 같은 모양: `http://localhost:8000`을 앞에 붙여 `fetch`하고, 실패하면 `detail`을 오류로 던진다
  - 새로 쓰는 화면 코드는 JS 문자열을 작은따옴표 `'…'`로, 줄 끝 세미콜론 없이 쓴다. JSX 속성은 큰따옴표(`className="…"`). 이미 있는 파일을 고칠 때는 그 파일 모양을 따른다
- 로그인은 없다

## 데이터

- `data/places.json` — 경주 TourAPI 스냅숏. 시드는 이 파일과 `data/place_vectors.json`에서 넣는다(`uv run python scripts/seed.py`). 이 파일들은 고치지 않는다
- `documents` 테이블 — 장소 글(`data/clean/intro.json`)과 벡터(`data/document_vectors.json`). `uv run python scripts/load_documents.py`
- 서울 서대문구 장소 · 글은 `scripts/collect_area.py`가 TourAPI에서 받아 넣는다. 다시 돌려도 바뀐 장소만 받는다
- 컬럼 이름 · 값은 TourAPI가 준 그대로 쓴다: `contentid` · `contenttypeid` · `title` · `addr1` · `firstimage` · `cpyrhtDivCd` · `mapx` · `mapy` · `modifiedtime` · `overview`. TourAPI에 없는 컬럼은 벡터 `embedding` 하나뿐이다
- `contenttypeid` — 12 관광지 · 14 문화시설 · 15 축제 · 25 여행코스 · 28 레포츠 · 32 숙박 · 38 쇼핑 · 39 음식점
- 사진(`firstimage`)은 비어 있을 수 있다. 사진을 프론트에 보이면 `cpyrhtDivCd`(사진 저작권 유형)에 맞게 출처 "한국관광공사"를 함께 보인다

## 확인하는 법

- 주소 · 응답 모양 · 프론트 경로는 `spec/`의 파일을 따른다. 기능을 시작할 때마다 파일이 하나씩 더해진다
- `backend/tests/test_contract_*.py`(계약 테스트)는 강사가 준 약속을 확인한다 — 계약 테스트는 고치지 않는다
- 서버를 고치면 `backend/`에서 `uv run pytest -q` — 모두 통과해야 끝이다
- 테스트 하나만: `uv run pytest -q tests/test_seed.py`
- 테스트는 실제 DB(시드한 경주 장소 · 받아 넣은 장소)에 기댄다 — insta와 같다. 장소 수는 지역을 받으면 바뀌니 테스트에 숫자로 적지 않는다. 테스트가 새로 만든 데이터는 그 테스트가 끝날 때 지운다. `uv run python scripts/seed.py`는 내가 돌린다
- 프론트에는 테스트가 없다. 프론트를 바꾸면 브라우저에서 무엇을 보면 되는지 알려 준다

## 하지 말 것

- 위 스택 밖의 새 패키지가 필요하면(`uv add` · `npm install`) 먼저 묻는다
- 이 폴더(`trip-mate-lc/`) 밖의 파일은 읽지도 고치지도 않는다
- 서버 · 프론트를 띄워 확인했으면 끝내기 전에 끈다. 다른 프로그램까지 끄는 명령(`pkill` 등)은 쓰지 않는다
- 프론트에 보이는 글과 서버 에러 메시지(`detail`)는 한국어로 쓴다

## 나와 일하는 법

- 작게 나눠서 바꾼다. 끝나면 바꾼 파일과 이유를 짧게 적는다
- 커밋은 내가 한다
