# 내 일정 계약 테스트 — spec/trips.md 기준
# 실제 DB를 쓴다. 테스트가 만든 일정은 테스트가 끝날 때 지운다.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from database import SessionLocal
from main import app
from models import Trip, TripPlace

client = TestClient(app)

START = '2026-05-01T09:00:00'
END = '2026-05-03T18:00:00'
PLACE = '2744431'  # 오글오글오토캠핑장
MISSING = '0000000'

TRIP_KEYS = {'id', 'name', 'start_at', 'end_at', 'created_at', 'place_count'}
PLACE_KEYS = {'contentid', 'title', 'addr1', 'firstimage', 'cpyrhtDivCd', 'overview', 'visit_date'}


@pytest.fixture
def made():
    """테스트가 만든 일정 id 를 모아 두었다가 끝날 때 지운다."""
    ids = []
    yield ids
    with SessionLocal() as db:
        for trip_id in ids:
            trip = db.get(Trip, trip_id)
            if trip:
                db.delete(trip)
        db.commit()


def create(made, name='테스트 일정', start_at=START, end_at=END):
    res = client.post('/api/trips', json={'name': name, 'start_at': start_at, 'end_at': end_at})
    if res.status_code == 201:
        made.append(res.json()['id'])
    return res


def make(made, **kw):
    res = create(made, **kw)
    assert res.status_code == 201
    return res.json()


def add_place(trip_id, contentid=PLACE):
    return client.post(f'/api/trips/{trip_id}/places', json={'contentid': contentid})


def get(trip_id):
    return client.get(f'/api/trips/{trip_id}')


def put(trip_id, **kw):
    body = {'name': '테스트 일정', 'start_at': START, 'end_at': END, 'places': []}
    body.update(kw)
    return client.put(f'/api/trips/{trip_id}', json=body)


def other_place():
    items = client.get('/api/places', params={'size': 5}).json()['items']
    return next(i['contentid'] for i in items if i['contentid'] != PLACE)


def assert_한국어_detail(res, status):
    assert res.status_code == status
    detail = res.json()['detail']
    assert isinstance(detail, str)  # api.js 가 문자열로 읽는다
    assert any('가' <= ch <= '힣' for ch in detail)


def count(model):
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model))


# ---------- 생성 ----------


def test_일정을_만든다(made):
    res = create(made)
    assert res.status_code == 201
    body = res.json()
    assert set(body) == TRIP_KEYS
    assert body['name'] == '테스트 일정'
    assert body['start_at'].startswith('2026-05-01T09:00')
    assert body['end_at'].startswith('2026-05-03T18:00')
    assert body['created_at']
    assert body['place_count'] == 0


@pytest.mark.parametrize('minute', ['00', '10', '20', '30', '40', '50'])
def test_분은_00분부터_50분까지_10분_단위로_저장한다(made, minute):
    body = make(made, start_at=f'2026-05-01T09:{minute}:00', end_at=f'2026-05-02T23:{minute}:00')
    assert body['start_at'].startswith(f'2026-05-01T09:{minute}')
    assert body['end_at'].startswith(f'2026-05-02T23:{minute}')


@pytest.mark.parametrize('bad', ['2026-05-01T09:05:00', '2026-05-01T09:15:00', '2026-05-01T09:37:00', '2026-05-01T09:59:00'])
def test_분이_10분_단위가_아니면_오류(made, bad):
    assert_한국어_detail(create(made, start_at=bad, end_at='2026-05-02T10:00:00'), 422)
    assert_한국어_detail(create(made, start_at=START, end_at=bad.replace('05-01', '05-03')), 422)


def test_수정에서도_10분_단위만_허용한다(made):
    trip = make(made)
    assert_한국어_detail(put(trip['id'], start_at='2026-05-01T09:15:00'), 422)
    assert put(trip['id'], start_at='2026-05-01T09:10:00').status_code == 200


def test_이름_앞뒤_공백은_지운다(made):
    assert make(made, name='  경주 여행  ')['name'] == '경주 여행'


def test_이름이_비면_오류(made):
    assert_한국어_detail(create(made, name='   '), 422)


def test_이름이_너무_길면_오류(made):
    assert_한국어_detail(create(made, name='가' * 101), 422)


def test_종료가_시작보다_빠르면_오류(made):
    res = create(made, start_at='2026-05-03T18:00:00', end_at='2026-05-01T09:00:00')
    assert_한국어_detail(res, 422)


def test_시작과_종료가_같은_시각은_허용(made):
    make(made, start_at=START, end_at=START)


def test_너무_긴_기간은_오류(made):
    assert_한국어_detail(create(made, start_at='2026-01-01T00:00:00', end_at='2030-01-01T00:00:00'), 422)


def test_필수_값이_없으면_한국어_오류():
    res = client.post('/api/trips', json={'name': '이름만'})
    assert_한국어_detail(res, 422)


# ---------- 목록 ----------


def test_목록에_만든_일정이_보인다(made):
    trip = make(made)
    res = client.get('/api/trips')
    assert res.status_code == 200
    mine = next(t for t in res.json() if t['id'] == trip['id'])
    assert set(mine) == TRIP_KEYS


def test_목록은_최근에_만든_일정이_먼저(made):
    first = make(made, name='먼저')
    second = make(made, name='나중')
    ids = [t['id'] for t in client.get('/api/trips').json()]
    assert ids.index(second['id']) < ids.index(first['id'])


def test_목록의_장소_개수(made):
    trip = make(made)
    add_place(trip['id'])
    mine = next(t for t in client.get('/api/trips').json() if t['id'] == trip['id'])
    assert mine['place_count'] == 1


# ---------- 상세 ----------


def test_일정_하나를_본다(made):
    trip = make(made)
    res = get(trip['id'])
    assert res.status_code == 200
    body = res.json()
    assert set(body) == TRIP_KEYS | {'places'}
    assert body['places'] == []


def test_없는_일정은_404와_한국어_메시지():
    assert_한국어_detail(get(999999999), 404)


# ---------- 장소 담기 ----------


def test_장소를_일정에_담는다(made):
    trip = make(made)
    res = add_place(trip['id'])
    assert res.status_code == 201
    places = get(trip['id']).json()['places']
    assert len(places) == 1
    assert set(places[0]) == PLACE_KEYS
    assert places[0]['contentid'] == PLACE
    assert places[0]['title'] == '오글오글오토캠핑장'
    assert places[0]['overview'].startswith('오글오글 글램핑')


def test_담은_장소는_날짜_미정이다(made):
    trip = make(made)
    add_place(trip['id'])
    assert get(trip['id']).json()['places'][0]['visit_date'] is None


def test_같은_장소를_두_번_담으면_409(made):
    trip = make(made)
    add_place(trip['id'])
    assert_한국어_detail(add_place(trip['id']), 409)
    assert len(get(trip['id']).json()['places']) == 1


def test_같은_장소를_다른_일정에는_담을_수_있다(made):
    a = make(made, name='가')
    b = make(made, name='나')
    assert add_place(a['id']).status_code == 201
    assert add_place(b['id']).status_code == 201


def test_없는_일정에_담으면_404():
    assert_한국어_detail(add_place(999999999), 404)


def test_없는_장소를_담으면_404(made):
    trip = make(made)
    assert_한국어_detail(add_place(trip['id'], MISSING), 404)


# ---------- 수정 ----------


def test_이름과_기간을_고친다(made):
    trip = make(made)
    res = put(trip['id'], name='새 이름', start_at='2026-06-01T10:00:00', end_at='2026-06-02T20:30:00')
    assert res.status_code == 200
    body = get(trip['id']).json()
    assert body['name'] == '새 이름'
    assert body['start_at'].startswith('2026-06-01T10:00')
    assert body['end_at'].startswith('2026-06-02T20:30')


def test_장소의_날짜를_정한다(made):
    trip = make(made)
    add_place(trip['id'])
    res = put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-02'}])
    assert res.status_code == 200
    assert get(trip['id']).json()['places'][0]['visit_date'] == '2026-05-02'


def test_시작일과_종료일_당일도_허용한다(made):
    trip = make(made)  # 종료 시각이 18:00 이어도 종료일 당일 칸에는 둘 수 있다
    add_place(trip['id'])
    assert put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-01'}]).status_code == 200
    assert put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-03'}]).status_code == 200


def test_날짜를_다시_미정으로_돌린다(made):
    trip = make(made)
    add_place(trip['id'])
    put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-02'}])
    put(trip['id'], places=[{'contentid': PLACE, 'visit_date': None}])
    assert get(trip['id']).json()['places'][0]['visit_date'] is None


def test_기간_밖_날짜는_저장할_수_없다(made):
    trip = make(made)
    add_place(trip['id'])
    res = put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-04'}])
    assert_한국어_detail(res, 422)
    assert get(trip['id']).json()['places'][0]['visit_date'] is None


def test_기간을_줄여_밖이_된_장소가_있으면_저장할_수_없다(made):
    trip = make(made)
    add_place(trip['id'])
    put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-03'}])
    # 1~2일로 줄이면 3일에 둔 장소가 밖이 된다
    res = put(
        trip['id'],
        end_at='2026-05-02T18:00:00',
        places=[{'contentid': PLACE, 'visit_date': '2026-05-03'}],
    )
    assert_한국어_detail(res, 422)
    # 아무것도 바뀌지 않았다
    body = get(trip['id']).json()
    assert body['end_at'].startswith('2026-05-03T18:00')
    assert body['places'][0]['visit_date'] == '2026-05-03'


def test_날짜를_정리하면_기간을_줄일_수_있다(made):
    trip = make(made)
    add_place(trip['id'])
    put(trip['id'], places=[{'contentid': PLACE, 'visit_date': '2026-05-03'}])
    res = put(
        trip['id'],
        end_at='2026-05-02T18:00:00',
        places=[{'contentid': PLACE, 'visit_date': '2026-05-02'}],
    )
    assert res.status_code == 200


def test_수정에서_빠진_장소는_일정에서_삭제된다(made):
    trip = make(made)
    other = other_place()
    add_place(trip['id'])
    add_place(trip['id'], other)
    put(trip['id'], places=[{'contentid': other, 'visit_date': None}])
    ids = [p['contentid'] for p in get(trip['id']).json()['places']]
    assert ids == [other]


def test_일정에_없는_장소는_수정으로_추가할_수_없다(made):
    trip = make(made)
    res = put(trip['id'], places=[{'contentid': PLACE, 'visit_date': None}])
    assert_한국어_detail(res, 422)


def test_수정에서도_이름_기간_규칙을_지킨다(made):
    trip = make(made)
    assert_한국어_detail(put(trip['id'], name=' '), 422)
    assert_한국어_detail(put(trip['id'], start_at=END, end_at=START), 422)


def test_없는_일정을_수정하면_404():
    assert_한국어_detail(put(999999999), 404)


# ---------- 삭제 ----------


def test_일정을_삭제한다(made):
    trip = make(made)
    res = client.delete(f"/api/trips/{trip['id']}")
    assert res.status_code == 204
    assert get(trip['id']).status_code == 404


def test_일정을_지우면_담긴_장소_기록도_지워진다(made):
    trip = make(made)
    add_place(trip['id'])
    before = count(TripPlace)
    client.delete(f"/api/trips/{trip['id']}")
    assert count(TripPlace) == before - 1


def test_일정을_지워도_장소는_그대로(made):
    trip = make(made)
    add_place(trip['id'])
    client.delete(f"/api/trips/{trip['id']}")
    assert client.get(f'/api/places/{PLACE}').status_code == 200


def test_없는_일정을_삭제하면_404():
    assert_한국어_detail(client.delete('/api/trips/999999999'), 404)
