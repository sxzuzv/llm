# trip-mate 계약 테스트 — 장소
# 스펙: spec/places.md. 이 파일은 고치지 않는다.
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

LIST_FIELDS = {
    'contentid', 'contenttypeid', 'title', 'addr1', 'firstimage',
    'cpyrhtDivCd', 'mapx', 'mapy', 'modifiedtime',
}


# 1. 목록 — 638곳 · 목록 칸 아홉 · 값은 문자열
def test_장소_목록은_638곳_칸은_TourAPI_이름():
    res = client.get('/api/places')
    assert res.status_code == 200
    places = res.json()
    assert len(places) == 638
    for p in places:
        assert LIST_FIELDS <= set(p), f'빠진 칸: {LIST_FIELDS - set(p)}'
        assert isinstance(p['contentid'], str)
        assert isinstance(p['contenttypeid'], str)


# 2. 분류 거르기 — 음식점(39)은 214곳
def test_분류로_거르기():
    res = client.get('/api/places', params={'contenttypeid': '39'})
    assert res.status_code == 200
    places = res.json()
    assert len(places) == 214
    assert all(p['contenttypeid'] == '39' for p in places)


# 3. 없는 분류는 빈 목록
def test_없는_분류는_빈_목록():
    res = client.get('/api/places', params={'contenttypeid': '99'})
    assert res.status_code == 200
    assert res.json() == []


# 4. 상세 — 목록 칸 + overview
def test_장소_상세():
    res = client.get('/api/places/2744431')
    assert res.status_code == 200
    place = res.json()
    assert place['contentid'] == '2744431'
    assert place['title'] == '오글오글오토캠핑장'
    assert LIST_FIELDS | {'overview'} <= set(place)


# 5. 없는 장소는 404 · detail은 문자열
def test_없는_장소는_404():
    res = client.get('/api/places/0')
    assert res.status_code == 404
    assert isinstance(res.json()['detail'], str)
