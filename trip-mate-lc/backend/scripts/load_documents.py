import json
import sys
from pathlib import Path

from sqlalchemy.dialects.postgresql import insert

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 database · models를 찾게

from database import SessionLocal
from models import Document

DATA_DIR = Path(__file__).resolve().parent.parent.parent / 'data'
INTRO_JSON = DATA_DIR / 'clean' / 'intro.json'
VECTORS_JSON = DATA_DIR / 'document_vectors.json'


def load():
    """intro.json의 글과 document_vectors.json의 벡터를 documents 테이블에 넣는다. 같은 id는 덮어쓴다."""
    vectors = {}
    for row in json.loads(VECTORS_JSON.read_text(encoding='utf-8')):
        vectors[row['id']] = row['embedding']

    rows = []
    for document in json.loads(INTRO_JSON.read_text(encoding='utf-8')):
        document['embedding'] = vectors[document['id']]
        rows.append(document)

    stmt = insert(Document)
    stmt = stmt.on_conflict_do_update(
        index_elements=['id'],
        set_={
            'source': stmt.excluded.source,
            'title': stmt.excluded.title,
            'text': stmt.excluded.text,
            'embedding': stmt.excluded.embedding,
        },
    )
    with SessionLocal() as db:
        db.execute(stmt, rows)
        db.commit()
    return len(rows)


if __name__ == '__main__':
    print(f'글 {load()}개를 벡터와 함께 넣었습니다.')
