# 유사도 검색 — spec/similar.md 기준
# 결과는 목록과 같은 카드 모양(liked · like_count · trip_names 포함)이다.
# Voyage(외부 API)는 가짜로 바꾼다. 질문 벡터는 실제 DB 장소의 것을 빌려 와서,
# 그 장소가 1등으로 나오는지 본다. 실제 DB를 읽기만 한다.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from database import SessionLocal
from deps import get_voyage
from main import app
from models import Place

client = TestClient(app)


class FakeResult:
    def __init__(self, vector):
        self.embeddings = [vector]


class FakeVoyage:
    def __init__(self, vector):
        self.vector = vector

    def embed(self, texts, model, input_type):
        return FakeResult(self.vector)


@pytest.fixture
def similar():
    with SessionLocal() as db:
        place = db.scalars(select(Place).where(Place.embedding.is_not(None))).first()
        vector = list(place.embedding)
        contentid = place.contentid
    app.dependency_overrides[get_voyage] = lambda: FakeVoyage(vector)
    yield contentid
    app.dependency_overrides.pop(get_voyage, None)


def test_similar_returns_cards(similar):
    res = client.get("/api/places/similar", params={"q": "한적한 산책길"})
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 5
    assert items[0]["contentid"] == similar  # 같은 벡터면 가장 가깝다
    for item in items:
        assert set(item) == {
            "contentid", "contenttypeid", "title", "addr1", "firstimage",
            "cpyrhtDivCd", "liked", "like_count", "trip_names",
        }
        assert isinstance(item["liked"], bool)
        assert isinstance(item["trip_names"], list)
