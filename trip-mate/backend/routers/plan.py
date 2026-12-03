import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from sqlalchemy import or_, select
from routers.chat import sse

from deps import ClientDep, SessionDep
from models import Place
from schemas import PlanIn, PlanOut


router = APIRouter(prefix="/api/plan", tags=["plan"])

SYSTEM = '경주 여행 일정을 세운다. 장소는 search_places로 찾은 곳만 사용하고, 찾은 contentid는 그대로 사용한다.'
TOOLS = [{
    'name': 'search_places',
    'description': '경주 장소 데이터에서 키워드가 이름이나 소개글에 들어간 곳을 최대 5개 찾는다. 장소마다 contentid, 이름, 주소, 소개를 돌려준다.',
    'input_schema': {
        'type': 'object',
        'properties': {
            'keyword': {'type': 'string', 'description': '찾을 단어 하나. 예시: 박물관'}
        },
        'required': ['keyword']
    }
}]


# haiku 5.5 단가 (입력 0.10, 출려기 0.50 / 100만토큰)
def won(usage):
  dollars = usage.input_tokens * 0.10 + usage.output_tokens * 0.50
  return dollars / 1000000 * 1400


# 데이터베이스에서 keyword 기반 검색
def search_places(db, keyword):
    condition = or_(
        Place.title.contains(keyword),
        Place.overview.contains(keyword)
    )
    places = db.scalars(select(Place).where(condition).limit(5))

    results = []
    for place in places:
        result = {
            'contentid': place.contentid,
            'title': place.title,
            'addr1': place.addr1,
            'overview': place.overview
        }
        results.append(result)

    return results
    

# 툴 사용 함수
def run_tools(db, response):
    results = []

    for block in response.content:
        if block.type == 'tool_use':
            output = search_places(db, block.input['keyword'])

            result = {
                'type': 'tool_result',
                'tool_use_id': block.id,
                'content': json.dumps(output, ensure_ascii=False)
            }

            results.append(result)

    return results


@router.post("")
def plan(body: PlanIn, db: SessionDep, client: ClientDep):
    def events():
        messages = [{'role': 'user', 'content': body.request}]
        total_won = 0

        for turn in range(10):
            response = client.messages.parse(
                model='claude-haiku-5-5',
                max_tokens=4000,
                system=SYSTEM,
                tools=TOOLS,
                messages=messages,
                output_format=PlanOut
            )

            usage = response.usage
            total_won += won(usage)
            print('plan', turn, '입력', usage.input_tokens, '출력', usage.output_tokens)

            if response.stop_reason != 'tool_use':
                break

            # 1. 찾는 키워드를 화면에 하나씩 보내기
            for block in response.content:
                if block.type == 'tool_use':
                    yield sse({'keyword': block.input['keyword']})

            messages.append({'role': 'assistant', 'content': response.content})
            messages.append({'role': 'user', 'content': run_tools(db, response)})

        # 2. 검색 이후 전체 일정 한 번에 보내기
        yield sse({'plan': response.parsed_output.model_dump()})

    return StreamingResponse(events(), media_type='text/event-stream')