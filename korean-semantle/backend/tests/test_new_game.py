"""POST /api/game/new — 새 게임"""
import game
from fastapi.testclient import TestClient

from conftest import guess
from main import app


def test_새_게임은_전체_단어_수를_돌려주고_정답은_숨긴다(client):
    res = client.post("/api/game/new")
    assert res.status_code == 200
    assert res.json() == {"total": 3035}  # 정답이 들어 있으면 이 비교가 깨진다


def test_새_게임을_누르면_기록이_비워진다(client):
    assert guess(client, "하늘").status_code == 200
    client.post("/api/game/new")
    # 같은 단어를 다시 넣어도 '이미 넣은 단어'가 아니다
    assert guess(client, "하늘").status_code == 200


def test_새_게임을_누르면_끝난_게임이_다시_열린다(client):
    game.start_new_game("바다")
    assert guess(client, "바다").json()["correct"] is True
    assert guess(client, "하늘").status_code == 409  # 끝난 게임
    client.post("/api/game/new")
    assert guess(client, "하늘").status_code == 200


def test_정답은_목록의_단어_중_하나다(client, vectors):
    answers = set()
    for _ in range(5):
        client.post("/api/game/new")
        game_answer = game.current_answer()
        assert game_answer in vectors
        answers.add(game_answer)
    assert len(answers) > 1  # 매번 같은 단어만 나오면 무작위가 아니다


def test_서버를_켜면_게임_하나가_이미_시작되어_있다(fake_embed, vectors):
    game.reset()  # 아직 게임이 없는 상태로 되돌린다
    with TestClient(app):  # with로 열면 서버 켜기(lifespan)가 실행된다
        assert game.current_answer() in vectors
