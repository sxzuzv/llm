from fastapi import APIRouter, HTTPException

import game
import hint
from schemas import HintResponse

router = APIRouter(prefix="/api")


@router.post("/hint", response_model=HintResponse)
def get_hint():
    current = game.current_game()
    if current.finished:
        raise HTTPException(409, "이미 끝난 게임이에요. 새 게임을 시작해 주세요.")
    if current.hints_used >= game.MAX_HINTS:
        raise HTTPException(409, f"힌트는 {game.MAX_HINTS}번까지만 볼 수 있어요.")

    try:
        # hint.make_hint를 모듈 속성으로 불러야 테스트가 가짜로 바꿔 끼울 수 있다
        text = hint.make_hint(current.answer, current.guesses)
    except Exception:
        # 에러 메시지에 정답이 섞이지 않도록 고정된 문장만 돌려준다
        raise HTTPException(502, "힌트를 만들지 못했어요. 잠시 뒤 다시 시도해 주세요.")

    current.hints_used += 1  # 힌트를 실제로 받은 뒤에만 센다
    return {"hint": text}
