from sqlalchemy import func, select

from database import SessionLocal
from models import Place


def test_시드_뒤_장소는_638개():
    with SessionLocal() as db:
        assert db.scalar(select(func.count()).select_from(Place)) == 638
