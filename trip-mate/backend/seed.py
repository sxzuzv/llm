"""data/places.json 을 places 테이블에 넣는다.

실행: backend/ 에서 `uv run python seed.py`
여러 번 돌려도 된다 (같은 contentid 는 덮어쓴다).
"""

import json
from pathlib import Path

from database import SessionLocal
from models import Place

PLACES_JSON = Path(__file__).resolve().parent.parent / "data" / "places.json"


def seed() -> int:
    places = json.loads(PLACES_JSON.read_text(encoding="utf-8"))
    with SessionLocal() as db:
        for item in places:
            db.merge(Place(**item))
        db.commit()
    return len(places)


if __name__ == "__main__":
    print(f"{seed()}곳을 넣었습니다.")
