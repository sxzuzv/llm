from langchain_postgres import PGEngine, PGVectorStore
from langchain_voyageai import VoyageAIRerank

from ai.llm import embeddings
from config import settings

# 벡터DB 접속 — FastAPI(SQLAlchemy)와 별개로 LangChain이 같은 DB에 붙는다
pg_engine = PGEngine.from_connection_string(url=settings.DB_URL)

# 장소 — places 테이블을 그대로 검색 창구로 쓴다
place_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='places',
    embedding_service=embeddings,
    id_column='contentid',
    content_column='overview',
    embedding_column='embedding',
    metadata_columns=['title', 'addr1'],
)

# 글 — documents 테이블을 그대로 검색 창구로 쓴다
document_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='documents',
    embedding_service=embeddings,
    id_column='id',
    content_column='text',
    embedding_column='embedding',
    metadata_columns=['title', 'id'],
)

# 안내 문서 조각 — pdf_chunks 표를 그대로 검색 창구로 쓴다. 검색할 때 일정별로 거르려고 trip_id를 함께 둔다
pdf_store = PGVectorStore.create_sync(
    engine=pg_engine,
    table_name='pdf_chunks',
    embedding_service=embeddings,
    id_column='id',
    content_column='text',
    embedding_column='embedding',
    metadata_columns=['trip_id', 'file_name', 'page'],
)

# 리랭커 — 1차로 뽑은 후보를 질문과 더 맞는 순서로 다시 줄 세워 위에서 5개만 남긴다
reranker = VoyageAIRerank(
    model='rerank-2.5-lite',
    voyage_api_key=settings.VOYAGE_API_KEY,
    top_k=5,
)
