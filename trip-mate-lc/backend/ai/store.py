from langchain_postgres import PGEngine, PGVectorStore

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
