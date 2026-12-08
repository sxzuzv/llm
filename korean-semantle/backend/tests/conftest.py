"""테스트 공통 준비물.

약속(구현이 맞춰야 하는 이름):
- `main.app`: FastAPI 앱
- `game.start_new_game(answer=None)`: 새 게임을 시작한다. answer를 주면 그 단어가 정답, 없으면 무작위
- `game.current_answer()`: 지금 게임의 정답 단어. 테스트에서만 쓴다(API로는 절대 내보내지 않는다)
- `game.reset()`: 게임이 없는 상태로 되돌린다(서버를 켜기 전 상태). 서버를 켤 때(lifespan) 게임 하나가 시작돼야 한다
- `game.embed_word(word)`: 목록에 없는 단어를 Voyage로 임베딩해 벡터(list[float])를 돌려준다.
  라우터는 이 함수를 `game.embed_word(...)`로 불러야 테스트가 가짜로 바꿔 끼울 수 있다.
"""
import json
import math
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import game
from main import app

DATA = Path(__file__).resolve().parents[2] / "data" / "word_vectors.json"


@pytest.fixture(scope="session")
def vectors() -> dict[str, list[float]]:
    """진짜 단어 벡터 파일. 테스트에서 기대값을 따로 계산할 때 쓴다."""
    items = json.loads(DATA.read_text(encoding="utf-8"))
    return {item["word"]: item["embedding"] for item in items}


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    return dot / (math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b)))


class FakeEmbed:
    """Voyage 대신 쓰는 가짜. 부른 단어를 기록하고, 정해 둔 벡터를 돌려준다."""

    def __init__(self):
        self.calls: list[str] = []
        self.vector: list[float] | None = None
        self.fail = False

    def __call__(self, word: str) -> list[float]:
        self.calls.append(word)
        if self.fail:
            raise RuntimeError("voyage down")
        assert self.vector is not None, "이 테스트는 vector를 정해 줘야 한다"
        return self.vector


@pytest.fixture
def fake_embed(monkeypatch) -> FakeEmbed:
    fake = FakeEmbed()
    monkeypatch.setattr(game, "embed_word", fake)
    return fake


@pytest.fixture
def client(fake_embed) -> TestClient:
    """정답이 `바다`인 새 게임이 시작된 상태의 클라이언트."""
    game.start_new_game("바다")
    return TestClient(app)


def guess(client: TestClient, word: str):
    return client.post("/api/guess", json={"word": word})
