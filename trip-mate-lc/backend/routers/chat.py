import json

import psycopg
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_anthropic import ChatAnthropic
# from langgraph.checkpoint.memory import InMemorySaver
from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy import select

from config import settings
from database import SessionLocal
from deps import vo
from models import Document, Place, TripPlace
from routers import trips
from schemas import ChatIn, TripIn, TripPlaceIn

router = APIRouter(prefix='/api/chat', tags=['chat'])
model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)

def sse(data, event=None):
    text = json.dumps(data, ensure_ascii=False)

    # 스트리밍 종료
    if event:
        return f'event: {event}\ndata: {text}\n\n'

    # 스트리밍 진행 중
    return f'data: {text}\n\n'


@router.post('')
def chat(body: ChatIn):
    # messages = body.model_dump()['messages']
    question = {'role': 'user', 'content': body.message}
    thread_config = {'configurable': {'thread_id': body.thread_id}}

    # model.stream ver.
    # def events():
    #     for chunk in model.stream(messages):
    #         if chunk.text:
    #             yield sse({'text': chunk.text})
    #.    yield sse({}, event='done')

    def events():
        sources = []
        for token, metadata in agent.stream({'messages': [question]}, thread_config, stream_mode='messages'):
            if metadata['langgraph_node'] == 'model':
                if token.text:
                    yield sse({'text': token.text})

                # 인용 데이터만 있는 경우
                for block in token.content:
                    if 'citations' in block:
                        for citation in block['citations']:
                            if citation['title'] not in sources:
                                sources.append(citation['title'])

        yield sse({'sources': sources})
        yield sse({}, event='done')

    return StreamingResponse(events(), media_type='text/event-stream')


@tool
def search_places(query: str):
    """
    경주 장소 638곳에서 질문과 뜻이 가까운 곳 5개를 찾아주는 기능. 장소마다 contentid, 이름, 주소, 소개를 준다.
    """
    print('검색:', query)
    result = vo.embed([query], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    with SessionLocal() as db:
        stmt = select(Place).order_by(Place.embedding.cosine_distance(query_vector)).limit(5)
        places = db.scalars(stmt).all()

        results = []
        for place in places:
            results.append({
                'contentid': place.contentid,
                'title': place.title,
                'addr1': place.addr1,
                'overview': place.overview
            })
    return results


@tool
def search_documents(query: str):
    """
    경주 장소 638곳의 글에서 질문과 뜻이 가까운 글을 5개 찾는다. 글에는 소개, 휴무일, 영업시간, 주차 등의 이용 정보가 있다.
    """
    print('글 검색:', query)
    result = vo.embed([query], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    with SessionLocal() as db:
        stmt = select(Document).order_by(Document.embedding.cosine_distance(query_vector)).limit(5)
        documents = db.scalars(stmt).all()

        results = []
        for document in documents:
            results.append({
                'type': 'search_result',
                'source': document.id,
                'title': document.title,
                'content': [{'type': 'text', 'text': document.text}],
                'citations': {'enabled': True}
            })
    return results


@tool
def save_plan(title: str, date: str, contentids: list[str]):
    """
    하루 일정을 '내 일정'에 저장한다.

    Args:
        title: 일정명
        date: 일자(시작일=종료일), YYYY-MM-DD 형식
        contentids: search_places로 찾은 장소의 contentid를 방문 순서로 저장한 리스트
    """
    with SessionLocal() as db:
        # 일정 생성
        trip = trips.create_trip(TripIn(title=title, start_date=date, end_date=date), db)
        trip_id = trip.id

        # 일정에 추천 장소 추가
        for contentid in contentids:
            trips.add_place(trip_id, TripPlaceIn(contentid=contentid, day=1), db)

        return '일정 저장 완료!'


conn = psycopg.connect(settings.DB_URL.replace('+psycopg', ''), autocommit=True)
checkpointer = PostgresSaver(conn)
checkpointer.setup()

agent = create_agent(
    model,
    tools=[search_places, search_documents, save_plan],
    system_prompt='''
    너는 경주 여행 도우미야. 장소는 search_places로 찾은 곳을 기반으로 하고, 
    휴무일, 영업시간, 메뉴, 주차와 같은 이용 정보는 search_documents로 찾아.
    일정 계획을 요청하면 save_plan으로 저장해.
    다섯 문장 이내로 대답해. 모르는 건 모른다고 해.
    ''',
    # checkpointer=InMemorySaver()
    checkpointer=checkpointer
)