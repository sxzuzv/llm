# trip-mate 계약 테스트 — 찜
# 스펙: spec/favorites.md. 이 파일은 고치지 않는다.
import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

PLACE = '2744431'  # 오글오글오토캠핑장


def fav_ids():
    res = client.get('/api/favorites')
    assert res.status_code == 200
    return [p['contentid'] for p in res.json()]


@pytest.fixture
def keep_state():
    """테스트 전 찜 상태를 기억했다가 끝나면 되돌린다."""
    before = PLACE in fav_ids()
    yield
    if before:
        client.put(f'/api/favorites/{PLACE}')
    else:
        client.delete(f'/api/favorites/{PLACE}')


# 1. 목록은 장소 객체 배열
def test_찜_목록은_장소_객체_배열(keep_state):
    client.put(f'/api/favorites/{PLACE}')
    res = client.get('/api/favorites')
    assert res.status_code == 200
    item = next(p for p in res.json() if p['contentid'] == PLACE)
    assert item['title'] == '오글오글오토캠핑장'
    assert {'contenttypeid', 'firstimage', 'cpyrhtDivCd'} <= set(item)


# 2. 찜하면 204 · 목록에 나오고 · 취소하면 204 · 빠진다
def test_찜하고_취소하기(keep_state):
    client.delete(f'/api/favorites/{PLACE}')
    res = client.put(f'/api/favorites/{PLACE}')
    assert res.status_code == 204
    assert res.content == b''
    assert PLACE in fav_ids()

    res = client.delete(f'/api/favorites/{PLACE}')
    assert res.status_code == 204
    assert res.content == b''
    assert PLACE not in fav_ids()


# 3. 두 번 찜해도 204 · 찜은 하나
def test_두_번_찜해도_하나(keep_state):
    client.put(f'/api/favorites/{PLACE}')
    assert client.put(f'/api/favorites/{PLACE}').status_code == 204
    assert fav_ids().count(PLACE) == 1


# 4. 찜하지 않은 장소를 취소해도 204
def test_찜하지_않은_장소_취소도_204(keep_state):
    client.delete(f'/api/favorites/{PLACE}')
    assert client.delete(f'/api/favorites/{PLACE}').status_code == 204
    assert PLACE not in fav_ids()


# 5. 없는 장소를 찜하면 404
def test_없는_장소를_찜하면_404():
    res = client.put('/api/favorites/0')
    assert res.status_code == 404
    assert isinstance(res.json()['detail'], str)
    assert '0' not in fav_ids()
