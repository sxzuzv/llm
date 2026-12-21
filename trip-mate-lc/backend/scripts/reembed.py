import sys
from pathlib import Path

from sqlalchemy import select

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 ai · database · models를 찾게

from ai.llm import embeddings
from database import SessionLocal
from models import Document, Place


def embed_again():
    """places · documents 테이블의 벡터를 지금 ai/llm.py의 embeddings로 다시 만들어 넣는다."""
    with SessionLocal() as db:
        # 장소 — 이름 + 줄바꿈 + 소개
        places = db.scalars(select(Place)).all()
        texts = []
        for place in places:
            texts.append(place.title + '\n' + place.overview)
        vectors = embeddings.embed_documents(texts)
        for place, vector in zip(places, vectors):
            place.embedding = vector

        # 글 — text 그대로
        documents = db.scalars(select(Document)).all()
        texts = []
        for document in documents:
            texts.append(document.text)
        vectors = embeddings.embed_documents(texts)
        for document, vector in zip(documents, vectors):
            document.embedding = vector

        db.commit()
    return len(places), len(documents)


if __name__ == '__main__':
    place_count, document_count = embed_again()
    print(f'장소 {place_count}곳 · 글 {document_count}개의 벡터를 다시 넣었습니다.')
