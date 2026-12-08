from fastapi import APIRouter, HTTPException

import game
from schemas import Guess, GuessRequest

router = APIRouter(prefix="/api")


@router.post("/guess", response_model=Guess)
def make_guess(body: GuessRequest):
    word = body.word.strip()
    if not word:
        raise HTTPException(400, "단어를 입력해 주세요.")
    if game.current_game().finished:
        raise HTTPException(409, "이미 정답을 맞힌 게임이에요. 새 게임을 시작해 주세요.")
    if game.already_guessed(word):
        raise HTTPException(409, "이미 넣은 단어예요.")

    try:
        result = game.evaluate(word)
    except Exception:
        # 기록에 넣기 전에 실패하므로 같은 단어를 다시 넣을 수 있다
        raise HTTPException(502, "단어를 분석하지 못했어요. 잠시 뒤 다시 시도해 주세요.")

    game.record(result)
    return result
