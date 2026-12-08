from fastapi import APIRouter, HTTPException

import game
from schemas import GiveUpResponse

router = APIRouter(prefix="/api")


@router.post("/give-up", response_model=GiveUpResponse)
def give_up():
    """포기. 정답을 돌려주는 곳은 여기와 '맞힌 뒤의 correct: true'뿐이다. 화면이 확인을 받은 뒤에만 부른다."""
    current = game.current_game()
    if current.finished:
        # 끝난 게임에서는 정답을 다시 알려 주지 않는다
        raise HTTPException(409, "이미 끝난 게임이에요. 새 게임을 시작해 주세요.")

    current.finished = True
    return {"answer": current.answer}
