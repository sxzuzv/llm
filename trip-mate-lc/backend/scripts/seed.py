import json
import sys
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 database · models를 찾게

from database import SessionLocal
from models import Place

DATA_DIR = Path(__file__).resolve().parent.parent.parent / 'data'
PLACES_JSON = DATA_DIR / 'places.json'
VECTORS_JSON = DATA_DIR / 'place_vectors.json'
# embedding은 places.json에 없고 place_vectors.json에서 따로 가져온다
COLUMNS = [c.name for c in Place.__table__.columns]
PLACE_COLUMNS = [c for c in COLUMNS if c != 'embedding']


def seed():
    """places.json(+ place_vectors.json의 embedding)을 places 테이블에 넣는다. 여러 번 돌려도 같은 결과(contentid 기준 덮어쓰기)."""
    vectors = {
        v['contentid']: v['embedding']
        for v in json.loads(VECTORS_JSON.read_text(encoding='utf-8'))
    }
    rows = [
        {**{c: p[c] for c in PLACE_COLUMNS}, 'embedding': vectors[p['contentid']]}
        for p in json.loads(PLACES_JSON.read_text(encoding='utf-8'))
    ]
    stmt = insert(Place)
    stmt = stmt.on_conflict_do_update(
        index_elements=['contentid'],
        set_={c: stmt.excluded[c] for c in COLUMNS if c != 'contentid'},
    )
    with SessionLocal() as db:
        db.execute(stmt, rows)
        db.commit()
    return len(rows)


if __name__ == '__main__':
    print(f'장소 {seed()}곳을 넣었습니다.')
