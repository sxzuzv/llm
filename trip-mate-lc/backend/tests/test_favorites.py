from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

PLACE = '2744431'  # 오글오글오토캠핑장


def fav_ids():
    return [p['contentid'] for p in client.get('/api/favorites').json()]


# 1. 찜하면 목록에 나오고 취소하면 빠진다
def test_찜하면_목록에_나오고_취소하면_빠진다():
    before = PLACE in fav_ids()
    try:
        assert client.put(f'/api/favorites/{PLACE}').status_code == 204
        assert PLACE in fav_ids()
        assert client.delete(f'/api/favorites/{PLACE}').status_code == 204
        assert PLACE not in fav_ids()
    finally:
        if before:
            client.put(f'/api/favorites/{PLACE}')


# 2. 두 번 찜해도 하나만
def test_두_번_찜해도_하나만():
    before = PLACE in fav_ids()
    try:
        client.put(f'/api/favorites/{PLACE}')
        assert client.put(f'/api/favorites/{PLACE}').status_code == 204
        assert fav_ids().count(PLACE) == 1
    finally:
        if not before:
            client.delete(f'/api/favorites/{PLACE}')


# 3. 없는 장소면 404
def test_없는_장소는_404():
    res = client.put('/api/favorites/0')
    assert res.status_code == 404
