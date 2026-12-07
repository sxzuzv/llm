"""data/places.json 과 data/place_vectors.json 을 places 테이블에 넣는다.

- embedding 을 뺀 컬럼: places.json
- embedding 컬럼: place_vectors.json (contentid 로 장소와 짝을 맞춘다)

실행: backend/ 에서 `uv run python seed.py`
여러 번 돌려도 된다 (같은 contentid 는 덮어쓴다).
"""

import json
from pathlib import Path

from database import SessionLocal
from models import Place

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PLACES_JSON = DATA_DIR / "places.json"
VECTORS_JSON = DATA_DIR / "place_vectors.json"


def seed() -> int:
    places = json.loads(PLACES_JSON.read_text(encoding="utf-8"))
    vectors = json.loads(VECTORS_JSON.read_text(encoding="utf-8"))
    # contentid -> 벡터 (숫자 1024개 목록)
    embeddings = {v["contentid"]: v["embedding"] for v in vectors}

    # 짝이 안 맞으면 벡터 없이 들어가는 장소가 생기므로, 넣기 전에 멈춘다
    missing = [p["contentid"] for p in places if p["contentid"] not in embeddings]
    if missing:
        raise ValueError(f"place_vectors.json 에 벡터가 없는 장소가 있습니다: {missing[:5]}")

    with SessionLocal() as db:
        for item in places:
            db.merge(Place(**item, embedding=embeddings[item["contentid"]]))
        db.commit()
    return len(places)


if __name__ == "__main__":
    print(f"{seed()}곳을 넣었습니다.")
