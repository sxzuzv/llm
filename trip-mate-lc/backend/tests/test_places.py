from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


# 1. 장소 목록 — 시드한 638곳
def test_장소_목록은_638개():
    res = client.get('/api/places')
    assert res.status_code == 200
    assert len(res.json()) == 638


# 2. 장소 상세 — contentid로 한 곳
def test_장소_상세():
    res = client.get('/api/places/2744431')
    assert res.status_code == 200
    assert res.json()['title'] == '오글오글오토캠핑장'


# 3. 없는 장소면 404
def test_없는_장소는_404():
    res = client.get('/api/places/0')
    assert res.status_code == 404


# 4. 분류 거르기 — 음식점(39)은 214곳
def test_분류로_거르기():
    res = client.get('/api/places', params={'contenttypeid': '39'})
    assert res.status_code == 200
    places = res.json()
    assert len(places) == 214
    assert all(p['contenttypeid'] == '39' for p in places)
