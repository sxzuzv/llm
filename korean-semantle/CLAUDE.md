# korean-semantle

숨겨 둔 단어를 맞히는 게임(Semantle 한국어판)이다. 단어를 넣으면 정답과의 유사도와 순위를 보여 주고, 막히면 Claude가 힌트를 준다.

## 스택 · 폴더

- 서버 `backend/` — FastAPI · pydantic-settings · voyageai · anthropic · pytest. 패키지는 `uv`
  - 파일은 `backend/` 바로 아래에 둔다: `main.py` · `config.py` · `game.py`(정답 뽑기 · 유사도 · 순위) · `schemas.py` · `routers/` · `tests/`. `app/` 같은 폴더를 만들지 않는다
  - 설정은 `config.py`의 `Settings`(pydantic-settings)가 `.env`에서 읽는다. 키는 `ANTHROPIC_API_KEY` · `VOYAGE_API_KEY`
  - 실행은 `uv run fastapi dev`(그래서 `fastapi[standard]`)
  - 서버 주소는 모두 `/api/`로 시작한다. 실패는 `{"detail": "한국어 메시지"}`
  - CORS로 프론트 주소 `http://localhost:5173`을 허용한다
  - DB는 없다. 게임 상태(정답 · 기록)는 서버 메모리에만 둔다
- 프론트 `frontend/` — React(Vite) · Bootstrap 5. 한 페이지
  - 서버 요청은 `src/api.js`의 `api(path, options)` 한 곳에서 한다: `http://localhost:8000`을 앞에 붙여 `fetch`하고, 실패하면 `detail`을 오류로 던진다
- 로그인은 없다

## 데이터

- `data/word_vectors.json` — 단어 3,035개와 벡터(`[{"word", "embedding"}]`). 서버를 켤 때 한 번 읽어 메모리에 둔다. 이 파일은 고치지 않는다
- `data/words.txt` — 같은 단어 목록
- 벡터는 `voyage-4-lite`(1024차원, `input_type='document'`)로 만들었다. **목록에 없는 단어도 똑같이 `document`로 임베딩한다.** 다르면 유사도가 틀어진다
- 목록 단어끼리는 파일만 쓴다. Voyage는 목록에 없는 단어에만 부른다

## 확인하는 법

- 주소, 응답 형태, 화면 동작은 `spec/semantle.md`를 따른다. 스펙에 없는 것을 정하지 말고 먼저 묻는다
- 서버를 고치면 `backend/`에서 `uv run pytest -q` — 모두 통과해야 끝이다
- 테스트 하나만: `uv run pytest -q tests/test_guess.py`
- **테스트는 Voyage와 Claude를 진짜로 부르지 않는다.** 가짜(fake)로 바꿔 끼운다. 목록 단어는 진짜 `data/word_vectors.json`을 쓴다
- 프론트에는 테스트가 없다. 프론트를 바꾸면 브라우저에서 무엇을 보면 되는지 알려 준다

## 하지 말 것

- 테스트를 고쳐서 통과시키지 않는다. 테스트가 틀렸다고 생각되면 먼저 말한다
- 위 스택 밖의 새 패키지가 필요하면(`uv add` · `npm install`) 먼저 묻는다
- 이 폴더(`korean-semantle/`) 밖의 파일은 읽지도 고치지도 않는다
- `.env`를 읽어 출력하거나 키를 코드 · 로그 · 커밋에 넣지 않는다
- 서버 · 프론트를 띄워 확인했으면 끝내기 전에 끈다. 다른 프로그램까지 끄는 명령(`pkill` 등)은 쓰지 않는다
- 정답을 API 응답이나 로그에 내보내지 않는다 (게임이 끝난 뒤의 `correct: true` 응답과, 사용자가 포기를 확인한 뒤의 `POST /api/give-up` 응답은 제외)
- 프론트에 보이는 글과 서버 에러 메시지(`detail`)는 한국어로 쓴다

## 나와 일하는 법

- 순서는 추측(서버) → 화면 → 힌트. 기능마다 테스트를 먼저 쓰고, 내가 읽은 뒤에 구현한다
- 작게 나눠서 바꾼다. 끝나면 바꾼 파일과 이유를 짧게 적는다
- 같은 것을 두 번 고쳐도 안 되면 멈추고 무엇이 막혔는지 말한다
- 커밋은 내가 시킬 때만 한다. scope는 `korean-semantle`
