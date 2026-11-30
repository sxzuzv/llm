# 장소 카드에 '내 일정' 타이틀 표시 — spec/places.md 기준
# 장소가 담긴 일정의 이름(trip_names)을 목록과 상세 응답에 함께 준다. 이름만 준다.
# 실제 DB를 쓴다. 테스트가 만든 일정은 테스트가 끝날 때 지운다.

import pytest
from fastapi.testclient import TestClient

from database import SessionLocal
from main import app
from models import Trip

client = TestClient(app)

START = '2026-05-01T09:00:00'
END = '2026-05-03T18:00:00'
PLACE = '2744431'  # 오글오글오토캠핑장


@pytest.fixture
def made():
    ids = []
    yield ids
    with SessionLocal() as db:
        for trip_id in ids:
            trip = db.get(Trip, trip_id)
            if trip:
                db.delete(trip)
        db.commit()


def make_trip(made, name):
    res = client.post('/api/trips', json={'name': name, 'start_at': START, 'end_at': END})
    assert res.status_code == 201
    made.append(res.json()['id'])
    return res.json()['id']


def add(trip_id, contentid=PLACE):
    assert client.post(f'/api/trips/{trip_id}/places', json={'contentid': contentid}).status_code == 201


def card(contentid=PLACE, q='오글오글'):
    items = client.get('/api/places', params={'q': q, 'size': 50}).json()['items']
    return next(item for item in items if item['contentid'] == contentid)


def detail(contentid=PLACE):
    return client.get(f'/api/places/{contentid}').json()


def test_일정에_담으면_카드에_일정_이름이_보인다(made):
    trip_id = make_trip(made, '경주 1박 2일(테스트)')
    add(trip_id)
    assert '경주 1박 2일(테스트)' in card()['trip_names']


def test_이름만_담긴다_일정의_다른_값은_없다(made):
    trip_id = make_trip(made, '이름만(테스트)')
    add(trip_id)
    names = card()['trip_names']
    assert all(isinstance(name, str) for name in names)
    assert '이름만(테스트)' in names


def test_여러_일정에_담기면_모두_보인다(made):
    a = make_trip(made, '일정 가(테스트)')
    b = make_trip(made, '일정 나(테스트)')
    add(a)
    add(b)
    names = card()['trip_names']
    assert '일정 가(테스트)' in names
    assert '일정 나(테스트)' in names


def test_먼저_만든_일정이_앞에_온다(made):
    a = make_trip(made, '먼저(테스트)')
    b = make_trip(made, '나중(테스트)')
    add(b)  # 담은 순서가 아니라 일정을 만든 순서를 따른다
    add(a)
    names = card()['trip_names']
    assert names.index('먼저(테스트)') < names.index('나중(테스트)')


def test_같은_이름의_일정이_둘이면_이름이_둘_나온다(made):
    a = make_trip(made, '같은 이름(테스트)')
    b = make_trip(made, '같은 이름(테스트)')
    add(a)
    add(b)
    assert card()['trip_names'].count('같은 이름(테스트)') == 2


def test_일정을_지우면_카드에서_사라진다(made):
    trip_id = make_trip(made, '곧 지움(테스트)')
    add(trip_id)
    client.delete(f'/api/trips/{trip_id}')
    assert '곧 지움(테스트)' not in card()['trip_names']


def test_이름을_고치면_카드도_바뀐다(made):
    trip_id = make_trip(made, '고치기 전(테스트)')
    add(trip_id)
    client.put(
        f'/api/trips/{trip_id}',
        json={
            'name': '고친 뒤(테스트)',
            'start_at': START,
            'end_at': END,
            'places': [{'contentid': PLACE, 'visit_date': None}],
        },
    )
    names = card()['trip_names']
    assert '고친 뒤(테스트)' in names
    assert '고치기 전(테스트)' not in names


def test_수정에서_장소를_빼면_카드에서_사라진다(made):
    trip_id = make_trip(made, '장소 뺌(테스트)')
    add(trip_id)
    client.put(
        f'/api/trips/{trip_id}',
        json={'name': '장소 뺌(테스트)', 'start_at': START, 'end_at': END, 'places': []},
    )
    assert '장소 뺌(테스트)' not in card()['trip_names']


def test_다른_장소의_카드에는_영향이_없다(made):
    items = client.get('/api/places', params={'size': 50}).json()['items']
    other = next(i['contentid'] for i in items if i['contentid'] != PLACE)
    before = detail(other)['trip_names']
    trip_id = make_trip(made, '다른 장소 확인(테스트)')
    add(trip_id)
    assert detail(other)['trip_names'] == before


def test_어느_일정에도_없는_장소는_빈_목록이다(made):
    # 방금 만든 일정에는 아무 장소도 담지 않았으므로, 이 일정 이름은 어떤 카드에도 없다
    make_trip(made, '비어 있는 일정(테스트)')
    items = client.get('/api/places', params={'size': 50}).json()['items']
    assert all('비어 있는 일정(테스트)' not in item['trip_names'] for item in items)
    assert all(isinstance(item['trip_names'], list) for item in items)


def test_상세에도_같은_이름이_들어_있다(made):
    trip_id = make_trip(made, '상세 확인(테스트)')
    add(trip_id)
    assert detail()['trip_names'] == card()['trip_names']
    assert '상세 확인(테스트)' in detail()['trip_names']
