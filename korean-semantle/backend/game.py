"""게임 상태(정답 · 기록)와 유사도 · 순위 계산. 상태는 서버 메모리에만 둔다."""
import json
import random
from dataclasses import dataclass, field

import numpy as np

from config import ROOT, settings

DATA = ROOT / "data" / "word_vectors.json"

# 서버를 켤 때 한 번 읽어 두는 단어 목록과 벡터
_words: list[str] = []
_index: dict[str, int] = {}
_matrix: np.ndarray | None = None  # (단어 수, 1024), 길이를 1로 맞춘 벡터


def _normalize(vec) -> np.ndarray:
    v = np.asarray(vec, dtype=np.float64)
    return v / np.linalg.norm(v)


def load_vectors() -> None:
    """word_vectors.json을 읽어 메모리에 둔다. 이미 읽었으면 다시 읽지 않는다."""
    global _words, _index, _matrix
    if _matrix is not None:
        return
    items = json.loads(DATA.read_text(encoding="utf-8"))
    _words = [item["word"] for item in items]
    _index = {w: i for i, w in enumerate(_words)}
    _matrix = np.vstack([_normalize(item["embedding"]) for item in items])


@dataclass
class Game:
    answer: str
    sims: np.ndarray  # 목록 단어 전부의 "정답과의 코사인 유사도"
    guesses: list[dict] = field(default_factory=list)
    hints_used: int = 0  # 성공한 힌트 횟수(Claude가 실패한 요청은 세지 않는다)
    finished: bool = False  # 정답을 맞혔거나 포기했다


MAX_HINTS = 5  # 한 게임에서 볼 수 있는 힌트 횟수

_game: Game | None = None


def total() -> int:
    load_vectors()
    return len(_words)


def start_new_game(answer: str | None = None) -> None:
    """새 게임. answer가 없으면 목록에서 무작위로 뽑는다."""
    global _game
    load_vectors()
    if answer is None:
        answer = random.choice(_words)
    sims = _matrix @ _matrix[_index[answer]]
    _game = Game(answer=answer, sims=sims)


def reset() -> None:
    """게임이 없는 상태로 되돌린다(서버를 켜기 전 상태)."""
    global _game
    _game = None


def current_game() -> Game:
    if _game is None:
        start_new_game()
    return _game


def current_answer() -> str:
    """테스트에서만 쓴다. API로는 절대 내보내지 않는다."""
    return current_game().answer


def embed_word(word: str) -> list[float]:
    """목록에 없는 단어를 Voyage로 임베딩한다. 목록과 똑같이 document로 만든다."""
    import voyageai

    client = voyageai.Client(api_key=settings.VOYAGE_API_KEY)
    result = client.embed([word], model="voyage-4-lite", input_type="document")
    return result.embeddings[0]


def already_guessed(word: str) -> bool:
    return any(g["word"] == word for g in current_game().guesses)


def evaluate(word: str) -> dict:
    """단어의 유사도와 순위를 계산한다(기록에는 넣지 않는다). Voyage가 실패하면 예외가 난다."""
    game = current_game()
    if word in _index:
        sim = float(game.sims[_index[word]])
        in_list = True
    else:
        # 목록에 없는 단어: 모듈 안의 embed_word를 이름으로 불러야 테스트가 가짜로 바꿔 끼울 수 있다
        sim = float(_normalize(embed_word(word)) @ _matrix[_index[game.answer]])
        in_list = False

    correct = word == game.answer
    # 순위: 목록 단어 중 나보다 정답에 더 가까운 단어 수 + 1 (같으면 더 가까운 게 아니다)
    rank = 1 if correct else int(np.sum(game.sims > sim)) + 1
    return {
        "word": word,
        "similarity": round(sim * 100, 2),
        "rank": rank,
        "in_list": in_list,
        "correct": correct,
    }


def record(guess: dict) -> None:
    game = current_game()
    game.guesses.append(guess)
    if guess["correct"]:
        game.finished = True
