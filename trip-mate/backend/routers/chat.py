import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse

from deps import ClientDep
from schemas import ChatIn


router = APIRouter(prefix="/api/chat")


def sse(data, event=None):
    text = json.dumps(data, ensure_ascii=False)

    if event:
        return f"event: {event}\ndata: {text}\n\n"

    return f"data: {text}\n\n"


@router.post("")
def chat(body: ChatIn, client: ClientDep):
    system = "너는 경주 여행 도우미야. 다섯 문장 이내로 답하고, 모르는 건 모른다고 말해."
    messages = body.model_dump()['messages']

    def events():
        with client.messages.stream(
            model='claude-haiku-5-5',
            max_tokens=4000,
            system=system,
            messages=messages
        ) as stream:
            for text in stream.text_stream:
                yield sse({'text': text}) # 예시) data: {'text': 실제단어}
            yield sse({}, event="done") # 응답 종료를 알림

    return StreamingResponse(events(), media_type="text/event-stream")