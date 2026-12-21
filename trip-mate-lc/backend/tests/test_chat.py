from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from database import SessionLocal
from main import app
from routers.chat import TripContext, change_place, get_trip, save_plan

# 채팅 도구 — 모델을 부르지 않고 도구 함수만 직접 불러 DB 동작을 확인한다
client = TestClient(app)


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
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
    return [p['contentid'] for p in res.json()[:4]]


def 일정_만들기(start='2030-01-01', end='2030-01-02'):
    res = client.post('/api/trips', json={'title': '채팅 테스트', 'start_date': start, 'end_date': end})
    return res.json()['id']


def runtime(trip_id):
    # 도구가 runtime.context.trip_id만 꺼내 쓰므로 그 모양만 흉내 낸다
    return SimpleNamespace(context=TripContext(trip_id=trip_id))


def 담긴_장소(trip_id):
    places = client.get(f'/api/trips/{trip_id}').json()['places']
    return [(p['day'], p['contentid']) for p in places]


def test_save_plan은_그_날을_새_장소로_채운다(장소들):
    trip_id = 일정_만들기()
    a, b, c, _ = 장소들

    assert '2곳' in save_plan.func(1, [a, b], runtime(trip_id))
    assert 담긴_장소(trip_id) == [(1, a), (1, b)]

    # 다시 저장하면 그 날 장소가 통째로 바뀐다
    save_plan.func(1, [c], runtime(trip_id))
    assert 담긴_장소(trip_id) == [(1, c)]


def test_save_plan은_잘못된_값이면_기존_일정을_지키고_이유를_돌려준다(장소들):
    trip_id = 일정_만들기()
    a, b, c, _ = 장소들
    save_plan.func(1, [a], runtime(trip_id))
    save_plan.func(2, [b], runtime(trip_id))

    # 기간(2일) 밖의 일차
    assert '이하' in save_plan.func(3, [c], runtime(trip_id))
    # 없는 장소
    assert '없는 장소' in save_plan.func(1, [c, 'nope'], runtime(trip_id))
    # 이미 다른 날에 있는 장소
    assert '다른 날' in save_plan.func(1, [b], runtime(trip_id))
    # 빈 목록
    assert '없습니다' in save_plan.func(1, [], runtime(trip_id))

    # 모두 실패했으므로 일정은 그대로
    assert 담긴_장소(trip_id) == [(1, a), (2, b)]


def test_save_plan은_같은_장소가_두_번_와도_한_번만_넣는다(장소들):
    trip_id = 일정_만들기()
    a = 장소들[0]
    save_plan.func(1, [a, a], runtime(trip_id))
    assert 담긴_장소(trip_id) == [(1, a)]


def test_change_place는_자리를_그대로_두고_장소만_바꾼다(장소들):
    trip_id = 일정_만들기()
    a, b, c, _ = 장소들
    save_plan.func(1, [a, b], runtime(trip_id))

    assert change_place.func(a, c, runtime(trip_id)) == '장소를 바꿨습니다.'
    assert sorted(담긴_장소(trip_id)) == sorted([(1, c), (1, b)])


def test_change_place는_바꿀_수_없으면_이유를_돌려준다(장소들):
    trip_id = 일정_만들기()
    a, b, c, _ = 장소들
    save_plan.func(1, [a, b], runtime(trip_id))

    assert '일정에 없는' in change_place.func(c, a, runtime(trip_id))
    assert '없는 장소' in change_place.func(a, 'nope', runtime(trip_id))
    assert '이미 일정에' in change_place.func(a, b, runtime(trip_id))
    assert 담긴_장소(trip_id) == [(1, a), (1, b)]


def test_get_trip은_일정과_담긴_장소를_돌려준다(장소들):
    trip_id = 일정_만들기()
    a = 장소들[0]
    save_plan.func(2, [a], runtime(trip_id))

    result = get_trip.func(runtime(trip_id))
    assert result['title'] == '채팅 테스트'
    assert result['days'] == 2
    assert result['places'][0]['day'] == 2
    assert result['places'][0]['contentid'] == a


def test_없는_일정의_채팅은_404():
    assert client.post('/api/trips/999999/chat', json={'message': '안녕'}).status_code == 404
    assert client.get('/api/trips/999999/chat').status_code == 404


def test_빈_메시지는_422():
    trip_id = 일정_만들기()
    assert client.post(f'/api/trips/{trip_id}/chat', json={'message': ''}).status_code == 422


def test_대화가_없는_일정의_기록은_빈_목록():
    trip_id = 일정_만들기()
    res = client.get(f'/api/trips/{trip_id}/chat')
    assert res.status_code == 200
    assert res.json() == []
