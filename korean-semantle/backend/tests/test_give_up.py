"""POST /api/give-up — 포기

약속: 포기하면 서버가 정답을 알려 주고 게임이 끝난 상태가 된다. (화면이 "정말 포기할까요?"를 확인한 뒤에만 부른다)
정답을 응답에 내보내는 건 '맞힌 뒤의 correct: true'와 이 응답뿐이다.
"""
from conftest import guess
from test_hint import ask_hint, fake_hint  # noqa: F401  (fake_hint는 fixture라 가져와야 쓸 수 있다)


def give_up(client):
    return client.post("/api/give-up")


def test_포기하면_정답을_알려_준다(client):
    res = give_up(client)
    assert res.status_code == 200
    assert res.json() == {"answer": "바다"}


def test_추측을_하나도_안_해도_포기할_수_있다(client):
    assert give_up(client).status_code == 200


def test_추측을_한_뒤에도_포기할_수_있다(client):
    guess(client, "하늘")
    assert give_up(client).json() == {"answer": "바다"}


def test_포기하기_전에는_정답이_어디에도_나오지_않는다(client, fake_hint):
    # 추측 · 힌트 · 새 게임 응답에 정답이 없어야 한다(포기 응답만 예외)
    fake_hint.text = "물이 넓게 펼쳐진 곳을 떠올려 보세요."  # 기본 가짜 문장에는 정답이 들어 있어서 바꾼다
    for res in [guess(client, "하늘"), ask_hint(client), client.post("/api/game/new")]:
        assert "바다" not in res.text


def test_포기한_뒤의_추측은_409다(client, fake_embed):
    give_up(client)
    res = guess(client, "하늘")
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)
    assert "바다" not in res.json()["detail"]  # 에러 메시지로는 정답이 새지 않는다


def test_포기한_뒤의_힌트_요청은_409다(client, fake_hint):
    give_up(client)
    res = ask_hint(client)
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)
    assert fake_hint.calls == []  # Claude까지 가지 않는다


def test_포기를_두_번_누르면_409다(client):
    assert give_up(client).status_code == 200
    res = give_up(client)
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)
    assert "answer" not in res.json()


def test_정답을_맞힌_뒤의_포기는_409다(client):
    assert guess(client, "바다").json()["correct"] is True
    res = give_up(client)
    assert res.status_code == 409
    assert "answer" not in res.json()


def test_새_게임을_누르면_포기한_게임이_다시_열린다(client, fake_hint):
    give_up(client)
    client.post("/api/game/new")

    assert guess(client, "하늘").status_code == 200
    assert ask_hint(client).status_code == 200


def test_새_게임에서는_새_정답으로_포기할_수_있다(client):
    import game

    give_up(client)
    client.post("/api/game/new")
    assert give_up(client).json() == {"answer": game.current_answer()}
