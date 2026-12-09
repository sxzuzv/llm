# 장소 검색 — spec/search.md
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def titles(**params):
    res = client.get('/api/places', params=params)
    assert res.status_code == 200
    return [p['title'] for p in res.json()]


def test_이름에_낱말이_들어간_장소만():
    found = titles(q='첨성대')
    assert '경주 첨성대' in found
    assert all('첨성대' in t for t in found)


def test_분류와_함께():
    found = client.get('/api/places', params={'q': '카페', 'contenttypeid': '39'}).json()
    assert found
    assert all(p['contenttypeid'] == '39' and '카페' in p['title'] for p in found)


def test_검색어가_없거나_공백이면_전체():
    assert len(titles()) == len(titles(q='   ')) == 638


def test_없으면_빈_배열():
    assert titles(q='없는장소이름xyz') == []


def test_퍼센트는_글자_그대로():
    assert titles(q='%') == []
