from sqlalchemy import func, select

from database import SessionLocal
from models import Place


def test_시드한_장소는_638곳이다():
    # 실제 DB를 읽기만 한다. 먼저 `uv run python seed.py` 를 돌려 두어야 한다.
    with SessionLocal() as db:
        count = db.scalar(select(func.count()).select_from(Place))
    assert count == 638
