import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import SessionLocal
from main import app

client = TestClient(app)

PLACES = ['2744431', '126508', '126535']  # 시드한 장소 중 세 곳(아래 fixture에서 존재 확인)


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
    """테스트가 만든 일정은 끝나면 DB에서 직접 지운다(trip_places는 CASCADE)."""
    with SessionLocal() as db:
        before = set(db.scalars(text('SELECT id FROM trips')))
    yield
    with SessionLocal() as db:
        now = set(db.scalars(text('SELECT id FROM trips')))
        for trip_id in now - before:
            db.execute(text('DELETE FROM trips WHERE id = :i'), {'i': trip_id})
        db.commit()


@pytest.fixture(scope='module')
def 장소들():
    res = client.get('/api/places')
    ids = [p['contentid'] for p in res.json()]
    assert PLACES[0] in ids
    return ids[:4]


def 만들기(title='경주 1박 2일', start='2026-12-01', end='2026-12-03'):
    res = client.post('/api/trips', json={'title': title, 'start_date': start, 'end_date': end})
    assert res.status_code == 201, res.text
    return res.json()


def 담기(trip_id, contentid, day):
    return client.post(f'/api/trips/{trip_id}/places', json={'contentid': contentid, 'day': day})


def 한국어_한_줄(res):
    detail = res.json()['detail']
    assert isinstance(detail, str)
    assert re.search('[가-힣]', detail)
    assert '\n' not in detail


# 1. 만들기 정상
def test_일정_만들기():
    res = client.post('/api/trips', json={'title': '경주', 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 201
    body = res.json()
    assert body['id'] > 0
    assert body['title'] == '경주'
    assert body['start_date'] == '2026-12-01'
    assert body['end_date'] == '2026-12-02'


# 2. 제목이 비면 422
def test_제목이_비면_422():
    res = client.post('/api/trips', json={'title': '', 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 422
    한국어_한_줄(res)


# 3. 제목이 공백만이면 422
def test_제목이_공백만이면_422():
    res = client.post('/api/trips', json={'title': '   ', 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 422
    한국어_한_줄(res)


# 4. 제목이 100자를 넘으면 422
def test_제목이_100자를_넘으면_422():
    res = client.post('/api/trips', json={'title': '가' * 101, 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 422
    한국어_한_줄(res)


# 4-1. 제목이 정확히 100자면 허용
def test_제목이_정확히_100자면_허용():
    title = '가' * 100
    res = client.post('/api/trips', json={'title': title, 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 201
    assert res.json()['title'] == title


# 5. 종료일이 시작일보다 앞이면 422
def test_종료일이_시작일보다_앞이면_422():
    res = client.post('/api/trips', json={'title': '경주', 'start_date': '2026-12-02', 'end_date': '2026-12-01'})
    assert res.status_code == 422
    한국어_한_줄(res)


# 6. 시작일 = 종료일은 허용
def test_시작일과_종료일이_같으면_허용():
    res = client.post('/api/trips', json={'title': '당일치기', 'start_date': '2026-12-01', 'end_date': '2026-12-01'})
    assert res.status_code == 201


# 8. 목록은 시작일 · id 순
def test_목록은_시작일_id_순():
    b = 만들기('나중', '2090-02-01', '2090-02-02')
    a1 = 만들기('먼저1', '2090-01-01', '2090-01-02')
    a2 = 만들기('먼저2', '2090-01-01', '2090-01-02')
    ids = [t['id'] for t in client.get('/api/trips').json()]
    assert ids.index(a1['id']) < ids.index(a2['id']) < ids.index(b['id'])


# 9. 목록의 place_count
def test_목록의_place_count(장소들):
    trip = 만들기()
    empty = 만들기('빈 일정')
    assert 담기(trip['id'], 장소들[0], 1).status_code == 201
    assert 담기(trip['id'], 장소들[1], 2).status_code == 201
    by_id = {t['id']: t for t in client.get('/api/trips').json()}
    assert by_id[trip['id']]['place_count'] == 2
    assert by_id[empty['id']]['place_count'] == 0
    assert by_id[trip['id']]['title'] == '경주 1박 2일'


# 10. 상세에 담긴 장소
def test_상세에_장소가_담긴다(장소들):
    trip = 만들기()
    담기(trip['id'], 장소들[0], 1)
    res = client.get(f"/api/trips/{trip['id']}")
    assert res.status_code == 200
    body = res.json()
    assert body['title'] == '경주 1박 2일'
    assert len(body['places']) == 1
    place = body['places'][0]
    assert place['contentid'] == 장소들[0]
    assert place['day'] == 1
    assert 'title' in place and 'firstimage' in place and 'cpyrhtDivCd' in place
    assert 'overview' not in place


# 11. 장소 순서 — day 순, 같은 day는 넣은 순
def test_상세_장소_순서(장소들):
    trip = 만들기()
    담기(trip['id'], 장소들[0], 2)
    담기(trip['id'], 장소들[1], 1)
    담기(trip['id'], 장소들[2], 1)
    places = client.get(f"/api/trips/{trip['id']}").json()['places']
    assert [(p['contentid'], p['day']) for p in places] == [
        (장소들[1], 1),
        (장소들[2], 1),
        (장소들[0], 2),
    ]


# 12. 없는 일정은 404 (상세 · 고치기 · 지우기)
def test_없는_일정은_404():
    body = {'title': '경주', 'start_date': '2026-12-01', 'end_date': '2026-12-02'}
    assert client.get('/api/trips/0').status_code == 404
    assert client.put('/api/trips/0', json=body).status_code == 404
    assert client.delete('/api/trips/0').status_code == 404
    한국어_한_줄(client.get('/api/trips/0'))


# 13. 고치기 정상
def test_일정_고치기():
    trip = 만들기()
    body = {'title': '바뀐 제목', 'start_date': '2026-12-10', 'end_date': '2026-12-15'}
    res = client.put(f"/api/trips/{trip['id']}", json=body)
    assert res.status_code == 200
    assert res.json()['title'] == '바뀐 제목'
    assert res.json()['end_date'] == '2026-12-15'
    assert client.get(f"/api/trips/{trip['id']}").json()['start_date'] == '2026-12-10'


# 14. 고치기도 검증한다
def test_고치기도_검증한다():
    trip = 만들기()
    url = f"/api/trips/{trip['id']}"
    res = client.put(url, json={'title': ' ', 'start_date': '2026-12-01', 'end_date': '2026-12-03'})
    assert res.status_code == 422
    한국어_한_줄(res)
    res = client.put(url, json={'title': '경주', 'start_date': '2026-12-03', 'end_date': '2026-12-01'})
    assert res.status_code == 422
    한국어_한_줄(res)


# 15 · 16. 기간이 줄어 일차가 넘으면 409, 일정은 그대로
def test_기간을_줄여_일차가_넘으면_409(장소들):
    trip = 만들기(start='2026-12-01', end='2026-12-03')
    assert 담기(trip['id'], 장소들[0], 3).status_code == 201
    url = f"/api/trips/{trip['id']}"
    res = client.put(url, json={'title': '줄임', 'start_date': '2026-12-01', 'end_date': '2026-12-02'})
    assert res.status_code == 409
    한국어_한_줄(res)
    now = client.get(url).json()
    assert now['title'] == '경주 1박 2일'
    assert now['end_date'] == '2026-12-03'
    # 일수가 딱 맞으면 고쳐진다
    ok = client.put(url, json={'title': '유지', 'start_date': '2026-12-05', 'end_date': '2026-12-07'})
    assert ok.status_code == 200


# 17 · 18. 지우기 — 연결도 사라지고 places는 그대로
def test_일정을_지우면_연결도_사라진다(장소들):
    trip = 만들기()
    담기(trip['id'], 장소들[0], 1)
    담기(trip['id'], 장소들[1], 2)
    before = len(client.get('/api/places').json())
    res = client.delete(f"/api/trips/{trip['id']}")
    assert res.status_code == 204
    assert client.get(f"/api/trips/{trip['id']}").status_code == 404
    with SessionLocal() as db:
        n = db.scalar(text('SELECT count(*) FROM trip_places WHERE trip_id = :i'), {'i': trip['id']})
    assert n == 0
    assert len(client.get('/api/places').json()) == before


# 19. 장소 넣기 정상
def test_장소_넣기(장소들):
    trip = 만들기()
    res = 담기(trip['id'], 장소들[0], 2)
    assert res.status_code == 201
    body = res.json()
    assert body['contentid'] == 장소들[0]
    assert body['day'] == 2
    assert 'title' in body


# 20. 같은 장소 두 번은 409
def test_같은_장소를_두_번_넣으면_409(장소들):
    trip = 만들기()
    assert 담기(trip['id'], 장소들[0], 1).status_code == 201
    res = 담기(trip['id'], 장소들[0], 2)
    assert res.status_code == 409
    한국어_한_줄(res)
    assert len(client.get(f"/api/trips/{trip['id']}").json()['places']) == 1


# 21. 다른 일정에는 같은 장소를 넣을 수 있다
def test_다른_일정에는_같은_장소를_넣을_수_있다(장소들):
    a = 만들기('가')
    b = 만들기('나')
    assert 담기(a['id'], 장소들[0], 1).status_code == 201
    assert 담기(b['id'], 장소들[0], 1).status_code == 201


# 22. 없는 장소 · 없는 일정은 404
def test_없는_장소는_404():
    trip = 만들기()
    res = 담기(trip['id'], '0', 1)
    assert res.status_code == 404
    한국어_한_줄(res)


def test_없는_일정에_넣으면_404(장소들):
    res = 담기(0, 장소들[0], 1)
    assert res.status_code == 404
    한국어_한_줄(res)


# 23. day 0은 422
def test_day_0은_422(장소들):
    trip = 만들기()
    res = 담기(trip['id'], 장소들[0], 0)
    assert res.status_code == 422
    한국어_한_줄(res)


# 24. day가 일수를 넘으면 422 (일수 그대로는 허용)
def test_day가_일수를_넘으면_422(장소들):
    trip = 만들기(start='2026-12-01', end='2026-12-03')  # 3일
    res = 담기(trip['id'], 장소들[0], 4)
    assert res.status_code == 422
    한국어_한_줄(res)
    assert 담기(trip['id'], 장소들[0], 3).status_code == 201


# 25. 장소 빼기 정상
def test_장소_빼기(장소들):
    trip = 만들기()
    담기(trip['id'], 장소들[0], 1)
    담기(trip['id'], 장소들[1], 1)
    before = len(client.get('/api/places').json())
    res = client.delete(f"/api/trips/{trip['id']}/places/{장소들[0]}")
    assert res.status_code == 204
    places = client.get(f"/api/trips/{trip['id']}").json()['places']
    assert [p['contentid'] for p in places] == [장소들[1]]
    assert len(client.get('/api/places').json()) == before


# 26. 담기지 않은 장소 · 없는 일정은 404
def test_담기지_않은_장소_빼기는_404(장소들):
    trip = 만들기()
    res = client.delete(f"/api/trips/{trip['id']}/places/{장소들[0]}")
    assert res.status_code == 404
    한국어_한_줄(res)


def test_없는_일정에서_빼면_404(장소들):
    res = client.delete(f'/api/trips/0/places/{장소들[0]}')
    assert res.status_code == 404
    한국어_한_줄(res)
