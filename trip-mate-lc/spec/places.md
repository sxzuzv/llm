# trip-mate 스펙 — 장소

trip-mate 서버가 지켜야 할 주소 · 응답 모양 · 상태 코드 · 화면 경로다. 기능을 하나 시작할 때마다 `spec/`에 그 기능의 파일이 하나씩 더해진다. 같은 내용을 `backend/tests/test_contract_*.py`(계약 테스트)가 HTTP로 확인한다.

- 속 구조(파일 나누기 · 함수 이름 · 화면 모양)는 각자 다르게 만들어도 된다. `spec/`에 적힌 것만 맞춘다
- `spec/`에 없는 규칙(입력 길이 · 정렬 · 겹칠 때 막을지 등)은 내가 정한다
- 새 기능을 시작하기 전: 지금까지의 계약 테스트가 모두 통과
- 계약 테스트는 고치지 않는다(`backend/tests/`는 자물쇠가 걸려 있다)

## 공통 — 모든 기능

### 상태 코드

| 경우 | 코드 |
| --- | --- |
| 조회 · 고치기 성공 | 200 + JSON |
| 만들기 성공 | 201 + JSON |
| 지우기 성공 | 204, 본문 없음 |
| 없는 것(주소의 id · 요청의 `contentid`) | 404 |
| 입력이 틀렸다(빠진 칸 · 형식 · 내 SPEC의 입력 규칙) | 422 |
| 이미 있는 것과 부딪힌다(내 SPEC에서 막기로 한 경우) | 409 |

- 404 · 409 응답은 `{"detail": "한국어 문장"}` — `detail`은 문자열
- 422의 `detail` 모양은 정하지 않는다

### 계약 테스트 돌리기

```bash
# backend/에서
uv run pytest -q tests/test_contract_places.py      # 하나만
uv run pytest -q -k contract                           # 계약 테스트 모두
uv run pytest -q                                       # 내 테스트까지 모두
```

- 실제 DB(시드한 경주 장소 · 받아 넣은 장소)를 쓴다. 장소 수는 지역을 받으면 바뀌니 숫자로 적지 않는다. 테스트가 새로 만든 데이터는 그 테스트가 끝날 때 지운다

## 장소

| 메서드 · 주소 | 요청 | 성공 | 실패 |
| --- | --- | --- | --- |
| `GET /api/places` | 쿼리 `contenttypeid`(선택) | 200 · 장소 배열 | |
| `GET /api/places/{contentid}` | | 200 · 장소 하나 | 404 |

- 목록의 장소: `contentid` · `contenttypeid` · `title` · `addr1` · `firstimage` · `cpyrhtDivCd` · `mapx` · `mapy` · `modifiedtime`(`overview`는 넣어도 빼도 된다)
- 상세의 장소: 위 아홉 칸 + `overview`
- `?contenttypeid=39` → 음식점만. 없는 분류 → `[]` 200
- 목록 순서는 정하지 않는다
- 장소 표 이름은 `places`. 컬럼은 TourAPI 이름 · 값 그대로, 모두 문자열

## 화면 경로

| 경로 | 화면 |
| --- | --- |
| `/` | 시작 화면. 장소 목록으로 가는 길이 있다(`/places`로 보내기도 된다) |
| `/places` | 장소 목록 · 분류 고르기(`?contenttypeid=39`) |
| `/places/:contentid` | 장소 상세 |

화면은 계약 테스트가 없다. 브라우저에서 확인한다.

계약 테스트: `backend/tests/test_contract_places.py`
