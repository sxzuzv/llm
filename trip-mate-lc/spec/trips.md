# trip-mate 스펙 — 일정

공통(원칙 · 상태 코드 · 테스트 돌리기)은 `spec/places.md`의 '공통'을 따른다.

## 일정

| 메서드 · 주소 | 요청 본문 | 성공 | 실패 |
| --- | --- | --- | --- |
| `GET /api/trips` | | 200 · 일정 배열 | |
| `POST /api/trips` | `{title, start_date, end_date}` | 201 · 일정 | 422 |
| `GET /api/trips/{id}` | | 200 · 일정 + `places` | 404 |
| `PUT /api/trips/{id}` | `{title, start_date, end_date}` — 세 칸 모두 | 200 · 일정 | 404 · 422 · 409 |
| `DELETE /api/trips/{id}` | | 204 | 404 |
| `POST /api/trips/{id}/places` | `{contentid, day}` | 201 | 404(일정 · 장소) · 422 · 409 |
| `DELETE /api/trips/{id}/places/{contentid}` | | 204 | 404(일정 · 담기지 않은 장소) |

- 일정: `id`(정수) · `title` · `start_date` · `end_date`
- 목록의 일정: 위 네 칸 + `place_count`(담긴 장소 수, 정수)
- 상세의 `places`: 담긴 장소마다 `contentid` · `title` · `day`(정수). 다른 장소 칸은 더해도 된다
- `POST /api/trips/{id}/places`의 201 본문 모양은 정하지 않는다
- 일정을 지우면 담긴 장소 연결도 같이 사라진다. `places`의 장소는 그대로
- 내 `SPEC.md`가 정한다: 제목 · 날짜 검사(종료일이 앞서면?) · `day` 범위 · 같은 장소 두 번 · 기간을 줄일 때 · 목록 순서 · 상세의 장소 순서 — 막을 때의 코드는 위 '상태 코드' 표대로

## 공통 — 더하는 줄

| 무엇 | 정한 것 |
| --- | --- |
| 날짜 | `"2026-12-01"` 모양(JSON 문자열) |

## 화면 경로

| 경로 | 화면 |
| --- | --- |
| `/trips` | 일정 목록 |
| `/trips/:id` | 일정 상세 |

화면은 계약 테스트가 없다. 브라우저에서 확인한다.

계약 테스트: `backend/tests/test_contract_trips.py`
