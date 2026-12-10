import json
import sys
from pathlib import Path

from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy.dialects.postgresql import insert

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 database · models를 찾게

from database import SessionLocal
from deps import vo
from models import Document

DATA_DIR = Path(__file__).resolve().parent.parent.parent / 'data'
WIKI_JSON = DATA_DIR / 'wiki_docs.json'


def load():
    """위키 글을 분할기로 잘라 임베딩하고 documents 테이블에 넣는다. 같은 id는 덮어쓴다."""
    wiki = json.loads(WIKI_JSON.read_text(encoding='utf-8'))
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50)

    # 위키 조각 · 앞에 글 이름
    rows = []
    number = 0
    for doc in wiki:
        for text in text_splitter.split_text(doc['text']):
            number += 1
            rows.append({
                'id': 'wiki-' + str(number),
                'source': 'wiki',
                'title': '[위키] ' + doc['title'],
                'text': doc['title'] + '\n' + text,
            })

    # 조각 임베딩
    texts = []
    for row in rows:
        texts.append(row['text'])
    result = vo.embed(texts, model='voyage-4-lite', input_type='document')
    for row, vector in zip(rows, result.embeddings):
        row['embedding'] = vector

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
    print(f'위키 조각 {load()}개를 벡터와 함께 넣었습니다.')