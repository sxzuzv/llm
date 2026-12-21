from langchain_anthropic import ChatAnthropic
from langchain_voyageai import VoyageAIEmbeddings

from config import settings

# 채팅 모델 — 질문을 읽고 답을 쓴다
model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)

# 임베딩 모델 — 글을 숫자(벡터)로 바꾼다. DB에 든 벡터도 이 모델로 만든 것이다
embeddings = VoyageAIEmbeddings(model='voyage-4-lite', voyage_api_key=settings.VOYAGE_API_KEY)

# 내 컴퓨터에서 도는 로컬 모델로 바꿀 때는 위 줄 대신 이것을 쓴다(Ollama를 먼저 켜 둔다).
# 임베딩 모델을 바꾸면 벡터가 달라지므로 scripts/reembed.py로 DB의 벡터를 다시 만든다.
# from langchain_ollama import OllamaEmbeddings
# embeddings = OllamaEmbeddings(model='bge-m3')
