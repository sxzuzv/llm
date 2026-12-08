from fastapi import APIRouter

import game
from schemas import NewGameResponse

router = APIRouter(prefix="/api/game")


@router.post("/new", response_model=NewGameResponse)
def new_game():
    game.start_new_game()
    return {"total": game.total()}  # 정답은 돌려주지 않는다
