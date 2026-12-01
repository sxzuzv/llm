from fastapi import APIRouter, HTTPException

from deps import ClientDep, SessionDep
from models import Place
from schemas import AskIn, AskOut

router = APIRouter(prefix="/api/ask", tags=["ask"])


def text_of(response):
    texts = []

    for block in response.content:
        if block.type == "text":
            texts.append(block.text)

    return "".join(texts)


@router.post("", response_model=AskOut)
def ask(body: AskIn, db: SessionDep, client: ClientDep):
    place = db.get(Place, body.contentid)

    if place is None:
        raise HTTPException(status_code=404, detail="존재하지 않는 장소입니다.")

    system = f"""
    너는 경주 여행 도우미야. 아래 장소 자료를 근거로 답하고, 자료에 없는 것은 모른다고 답해.
    이름: {place.title}
    주소: {place.addr1}
    소개: {place.overview}
    """

    response = client.messages.create(
        model='claude-haiku-5-5',
        max_tokens=1000,
        system=system,
        messages=[{'role': 'user', 'content': body.question}]
    )

    result = text_of(response)

    return {"answer": result}