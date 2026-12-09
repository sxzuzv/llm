# trip-mate 계약 테스트 — 일정
# 스펙: spec/trips.md. 이 파일은 고치지 않는다.
# 제목 · 날짜 검사 · day 범위 · 같은 장소 두 번 · 순서는 내 SPEC.md 몫이라 여기서 보지 않는다.
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

PLACE = '2744431'  # 오글오글오토캠핑장
OTHER = '126207'   # 첨성대
TRIP = {'title': '계약 테스트 일정', 'start_date': '2026-12-01', 'end_date': '2026-12-02'}
NO_TRIP = 999999999


@pytest.fixture
def made():
    """이 테스트가 만든 일정 id를 모아 두고, 끝나면 지운다."""
    ids = []
    yield ids
    for trip_id in ids:
        client.delete(f'/api/trips/{trip_id}')


def make_trip(made, **changes):
    res = client.post('/api/trips', json={**TRIP, **changes})
    assert res.status_code == 201
    trip = res.json()
    made.append(trip['id'])
    return trip


def trip_in_list(trip_id):
    return next(t for t in client.get('/api/trips').json() if t['id'] == trip_id)


# 1. 만들기 — 201 · 일정 네 칸
def test_일정_만들기는_201(made):
    trip = make_trip(made)
    assert isinstance(trip['id'], int)
    assert trip['title'] == TRIP['title']
    assert trip['start_date'] == '2026-12-01'
    assert trip['end_date'] == '2026-12-02'


# 2. 필수 칸이 빠지면 422
def test_제목이_빠지면_422(made):
    res = client.post('/api/trips', json={'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    if res.status_code == 201:  # 잘못 만들어졌으면 지운다
        made.append(res.json()['id'])
    assert res.status_code == 422


# 3. 목록 — 만든 일정이 보이고 place_count가 있다
def test_목록에_나오고_place_count가_있다(made):
    trip = make_trip(made)
    res = client.get('/api/trips')
    assert res.status_code == 200
    item = trip_in_list(trip['id'])
    assert item['title'] == TRIP['title']
    assert item['start_date'] == '2026-12-01'
    assert item['place_count'] == 0


# 4. 장소 담기 — 201 · 상세 places에 contentid · title · day · 목록 place_count 1
def test_장소를_담으면_상세와_목록에_보인다(made):
    trip = make_trip(made)
    res = client.post(f"/api/trips/{trip['id']}/places", json={'contentid': PLACE, 'day': 2})
    assert res.status_code == 201

    detail = client.get(f"/api/trips/{trip['id']}")
    assert detail.status_code == 200
    body = detail.json()
    assert body['id'] == trip['id']
    assert body['title'] == TRIP['title']
    assert [(p['contentid'], p['title'], p['day']) for p in body['places']] == [
        (PLACE, '오글오글오토캠핑장', 2)
    ]
    assert trip_in_list(trip['id'])['place_count'] == 1


# 5. 장소 빼기 — 204 · 상세에서 사라진다
def test_장소를_빼면_204(made):
    trip = make_trip(made)
    client.post(f"/api/trips/{trip['id']}/places", json={'contentid': PLACE, 'day': 1})
    client.post(f"/api/trips/{trip['id']}/places", json={'contentid': OTHER, 'day': 1})

    res = client.delete(f"/api/trips/{trip['id']}/places/{PLACE}")
    assert res.status_code == 204
    assert res.content == b''
    places = client.get(f"/api/trips/{trip['id']}").json()['places']
    assert [p['contentid'] for p in places] == [OTHER]


# 6. 고치기 — PUT 세 칸 · 200 · 다시 읽어도 바뀌어 있다
def test_PUT으로_고치기(made):
    trip = make_trip(made)
    new = {'title': '고친 일정', 'start_date': '2026-12-05', 'end_date': '2026-12-07'}
    res = client.put(f"/api/trips/{trip['id']}", json=new)
    assert res.status_code == 200
    assert res.json()['title'] == '고친 일정'
    again = client.get(f"/api/trips/{trip['id']}").json()
    assert (again['title'], again['start_date'], again['end_date']) == (
        '고친 일정', '2026-12-05', '2026-12-07'
    )


# 7. 지우기 — 204 · 다시 읽으면 404 · 담긴 장소 연결도 사라지고 places는 638곳 그대로
def test_일정을_지우면_204_장소는_그대로(made):
    trip = make_trip(made)
    client.post(f"/api/trips/{trip['id']}/places", json={'contentid': PLACE, 'day': 1})

    res = client.delete(f"/api/trips/{trip['id']}")
    assert res.status_code == 204
    assert res.content == b''
    assert client.get(f"/api/trips/{trip['id']}").status_code == 404
    assert client.get(f'/api/places/{PLACE}').status_code == 200
    assert len(client.get('/api/places').json()) == 638


# 8. 없는 일정은 404 — 상세 · 고치기 · 지우기 · 장소 담기 · 장소 빼기
def test_없는_일정은_404():
    results = [
        client.get(f'/api/trips/{NO_TRIP}'),
        client.put(f'/api/trips/{NO_TRIP}', json=TRIP),
        client.delete(f'/api/trips/{NO_TRIP}'),
        client.post(f'/api/trips/{NO_TRIP}/places', json={'contentid': PLACE, 'day': 1}),
        client.delete(f'/api/trips/{NO_TRIP}/places/{PLACE}'),
    ]
    assert [r.status_code for r in results] == [404] * 5
    assert all(isinstance(r.json()['detail'], str) for r in results)


# 9. 없는 장소를 담으면 404
def test_없는_장소를_담으면_404(made):
    trip = make_trip(made)
    res = client.post(f"/api/trips/{trip['id']}/places", json={'contentid': '0', 'day': 1})
    assert res.status_code == 404
    assert isinstance(res.json()['detail'], str)


# 10. 담기지 않은 장소를 빼면 404
def test_담기지_않은_장소를_빼면_404(made):
    trip = make_trip(made)
    res = client.delete(f"/api/trips/{trip['id']}/places/{PLACE}")
    assert res.status_code == 404
    assert isinstance(res.json()['detail'], str)
