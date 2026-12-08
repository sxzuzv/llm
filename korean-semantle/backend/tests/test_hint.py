"""POST /api/hint — AI 힌트

약속(구현이 맞춰야 하는 이름):
- `hint.make_hint(answer, guesses) -> str`: 힌트 문장을 만든다. Claude 호출은 여기서 한다.
  - guesses는 지금까지의 추측(`Guess` 딕셔너리 목록, 넣은 순서). 단어 · 유사도 · 순위가 들어 있다.
  - 라우터는 이 함수를 `hint.make_hint(...)`로 불러야 테스트가 가짜로 바꿔 끼울 수 있다.
- `hint.anthropic_client()`: Anthropic 클라이언트를 돌려준다. `make_hint`는 이걸로 `client.messages.create(...)`를 부른다.
  테스트는 이 함수를 가짜로 바꿔 끼우므로, 진짜 Claude는 부르지 않는다.
"""
from types import SimpleNamespace

import pytest

import hint
from conftest import guess


# ── 가짜 준비물 ─────────────────────────────────────────────────────────

class FakeMakeHint:
    """`hint.make_hint` 대신 쓰는 가짜. 받은 값을 기록하고 정해 둔 문장을 돌려준다."""

    def __init__(self):
        self.calls: list[tuple[str, list[dict]]] = []
        self.text = "바다와 가까운 쪽으로 계속 가 보세요."
        self.fail = False

    def __call__(self, answer: str, guesses: list[dict]) -> str:
        self.calls.append((answer, list(guesses)))
        if self.fail:
            raise RuntimeError("claude down")
        return self.text


class FakeAnthropic:
    """`hint.anthropic_client()` 대신 쓰는 가짜 클라이언트. messages.create에 넘어온 값을 기록한다."""

    def __init__(self):
        self.requests: list[dict] = []
        self.text = "물과 관련된 단어를 떠올려 보세요."
        self.texts: list[str] = []  # 채워 두면 부를 때마다 앞에서부터 하나씩 돌려준다(다 쓰면 text)
        self.fail = False
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.requests.append(kwargs)
        if self.fail:
            raise RuntimeError("claude down")
        text = self.texts.pop(0) if self.texts else self.text
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=text)])

    def system_text(self) -> str:
        system = self.requests[-1]["system"]
        if isinstance(system, str):
            return system
        return " ".join(block["text"] for block in system)  # 블록 목록으로 넘겨도 읽을 수 있게

    def user_text(self) -> str:
        parts = []
        for message in self.requests[-1]["messages"]:
            content = message["content"]
            if isinstance(content, str):
                parts.append(content)
            else:
                parts.extend(block["text"] for block in content)
        return "\n".join(parts)


@pytest.fixture
def fake_hint(monkeypatch) -> FakeMakeHint:
    fake = FakeMakeHint()
    monkeypatch.setattr(hint, "make_hint", fake)
    return fake


@pytest.fixture
def fake_claude(monkeypatch) -> FakeAnthropic:
    fake = FakeAnthropic()
    monkeypatch.setattr(hint, "anthropic_client", lambda: fake)
    return fake


def ask_hint(client):
    return client.post("/api/hint")


# ── 라우터: 주소와 응답 ─────────────────────────────────────────────────

def test_힌트를_요청하면_hint_문장을_돌려준다(client, fake_hint):
    res = ask_hint(client)
    assert res.status_code == 200
    assert res.json() == {"hint": "바다와 가까운 쪽으로 계속 가 보세요."}


def test_힌트에_정답과_지금까지의_추측과_순위를_넘긴다(client, fake_hint):
    하늘 = guess(client, "하늘").json()
    물고기 = guess(client, "물고기").json()

    ask_hint(client)

    answer, guesses = fake_hint.calls[0]
    assert answer == "바다"
    assert [g["word"] for g in guesses] == ["하늘", "물고기"]  # 넣은 순서
    assert [g["rank"] for g in guesses] == [하늘["rank"], 물고기["rank"]]
    assert [g["similarity"] for g in guesses] == [하늘["similarity"], 물고기["similarity"]]


def test_힌트가_현재_추측을_반영한다(client, fake_hint):
    ask_hint(client)
    guess(client, "하늘")
    ask_hint(client)

    assert [g["word"] for g in fake_hint.calls[0][1]] == []
    assert [g["word"] for g in fake_hint.calls[1][1]] == ["하늘"]


def test_새_게임을_하면_힌트는_새_정답과_빈_기록을_쓴다(client, fake_hint):
    import game

    guess(client, "하늘")
    client.post("/api/game/new")
    game.start_new_game("하늘")  # 정답을 알아야 확인할 수 있으니 정해 둔다

    ask_hint(client)

    answer, guesses = fake_hint.calls[0]
    assert answer == "하늘"
    assert guesses == []


def test_힌트를_여러_번_눌러도_그때마다_새로_만든다(client, fake_hint):
    ask_hint(client)
    ask_hint(client)
    assert len(fake_hint.calls) == 2  # 횟수 제한은 처음엔 없다


def test_힌트를_받아도_추측_기록은_늘지_않는다(client, fake_hint):
    ask_hint(client)
    assert guess(client, "하늘").status_code == 200
    assert guess(client, "하늘").status_code == 409  # 하늘은 한 번만 기록됐다
    assert len(fake_hint.calls[0][1]) == 0


# ── 라우터: 막을 것 ─────────────────────────────────────────────────────

def test_정답을_맞힌_뒤의_힌트_요청은_409다(client, fake_hint):
    assert guess(client, "바다").json()["correct"] is True
    res = ask_hint(client)
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)
    assert fake_hint.calls == []  # Claude까지 가지 않는다


def test_Claude가_실패하면_502다(client, fake_hint):
    fake_hint.fail = True
    res = ask_hint(client)
    assert res.status_code == 502
    assert isinstance(res.json()["detail"], str)


def test_Claude가_실패해도_정답이_응답에_새지_않는다(client, fake_hint):
    fake_hint.fail = True
    assert "바다" not in ask_hint(client).text


# ── make_hint: Claude에게 보내는 내용 ────────────────────────────────────

def test_make_hint는_Claude가_돌려준_문장을_그대로_돌려준다(fake_claude):
    text = hint.make_hint("바다", [])
    assert text == "물과 관련된 단어를 떠올려 보세요."
    assert len(fake_claude.requests) == 1


def test_Claude에게_정답과_추측과_순위를_알려_준다(fake_claude):
    guesses = [
        {"word": "하늘", "similarity": 42.31, "rank": 12, "in_list": True, "correct": False},
        {"word": "컴퓨터", "similarity": 11.5, "rank": 2400, "in_list": True, "correct": False},
    ]
    hint.make_hint("바다", guesses)

    sent = fake_claude.user_text()
    assert "바다" in sent  # 정답은 힌트를 만들 Claude만 안다
    for word, rank in [("하늘", "12"), ("컴퓨터", "2400")]:
        assert word in sent
        assert rank in sent


def test_시스템_프롬프트가_정답_첫_글자_글자_수를_말하지_말라고_한다(fake_claude):
    hint.make_hint("바다", [])

    system = fake_claude.system_text()
    assert "정답" in system
    assert "첫 글자" in system
    assert "글자 수" in system
    # 정답 자체를 시스템 프롬프트에 박아 두지 않는다(정답은 사용자 메시지로만 보낸다)
    assert "바다" not in system


def test_시스템_프롬프트가_한두_문장의_한국어_힌트를_요구한다(fake_claude):
    hint.make_hint("바다", [])

    system = fake_claude.system_text()
    assert "한국어" in system
    assert "한두 문장" in system


def test_Claude_호출이_실패하면_예외를_그대로_올린다(fake_claude):
    # 502로 바꾸는 건 라우터의 일이다
    fake_claude.fail = True
    with pytest.raises(RuntimeError):
        hint.make_hint("바다", [])


# ── make_hint: 정답이 힌트에 새면 걸러 낸다 ───────────────────────────────

def test_힌트에_정답이_들어_있으면_버리고_다시_만든다(fake_claude):
    fake_claude.texts = ["정답은 바다예요.", "물이 넓게 펼쳐진 곳을 떠올려 보세요."]

    text = hint.make_hint("바다", [])

    assert text == "물이 넓게 펼쳐진 곳을 떠올려 보세요."
    assert len(fake_claude.requests) == 2


def test_정답이_조사와_붙어_있어도_걸러_낸다(fake_claude):
    fake_claude.texts = ["바다를 떠올려 보세요.", "푸른 물결을 떠올려 보세요."]
    assert hint.make_hint("바다", []) == "푸른 물결을 떠올려 보세요."


def test_정답을_띄어_써도_걸러_낸다(fake_claude):
    fake_claude.texts = ["정답은 바 다예요.", "물이 넓게 펼쳐진 곳이에요."]
    assert hint.make_hint("바다", []) == "물이 넓게 펼쳐진 곳이에요."


def test_다시_만들_때는_정답을_쓰지_말라고_알려_준다(fake_claude):
    fake_claude.texts = ["정답은 바다예요.", "물이 넓게 펼쳐진 곳이에요."]
    hint.make_hint("바다", [])
    assert fake_claude.requests[0]["messages"] != fake_claude.requests[1]["messages"]


def test_계속_정답이_새면_예외를_올린다(fake_claude):
    fake_claude.text = "정답은 바다예요."  # 몇 번을 물어도 정답을 말한다
    with pytest.raises(RuntimeError):
        hint.make_hint("바다", [])
    assert len(fake_claude.requests) <= 3  # 무한히 다시 묻지 않는다


def test_정답이_계속_새면_힌트_요청은_502이고_정답은_응답에_없다(client, fake_claude):
    fake_claude.text = "정답은 바다예요."
    res = ask_hint(client)
    assert res.status_code == 502
    assert "바다" not in res.text


# ── make_hint: 정답과 먼 추측은 힌트에서 언급하지 않는다 ─────────────────────

def _guess(word, rank, similarity):
    return {"word": word, "similarity": similarity, "rank": rank, "in_list": True, "correct": False}


def test_정답과_먼_추측에는_언급하지_말라는_표시가_붙는다(fake_claude):
    hint.make_hint("바다", [_guess("하늘", 12, 42.31), _guess("컴퓨터", 2400, 11.5)])

    lines = fake_claude.user_text().splitlines()
    far = next(line for line in lines if "컴퓨터" in line)
    near = next(line for line in lines if "하늘" in line)
    assert "언급 금지" in far
    assert "언급 금지" not in near


def test_1000위까지는_먼_추측으로_보지_않는다(fake_claude):
    hint.make_hint("바다", [_guess("경계", 1000, 30.0), _guess("경계밖", 1001, 29.9)])

    lines = fake_claude.user_text().splitlines()
    assert "언급 금지" not in next(line for line in lines if "경계:" in line)
    assert "언급 금지" in next(line for line in lines if "경계밖" in line)


def test_시스템_프롬프트가_먼_추측을_말하지_말고_갈_방향만_알려_주라고_한다(fake_claude):
    hint.make_hint("바다", [])

    system = fake_claude.system_text()
    assert "언급 금지" in system  # 표시의 뜻을 알려 준다
    assert "언급하지" in system
    assert "방향을 바꾸" not in system  # 예전의 "멀리 벗어났다면 방향을 바꾸도록" 규칙은 없앤다


# ── 힌트는 한 게임에 5번까지 ─────────────────────────────────────────────

def test_힌트는_5번까지_볼_수_있다(client, fake_hint):
    for _ in range(5):
        assert ask_hint(client).status_code == 200
    assert len(fake_hint.calls) == 5


def test_힌트_6번째는_409이고_Claude를_부르지_않는다(client, fake_hint):
    for _ in range(5):
        ask_hint(client)

    res = ask_hint(client)
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)
    assert "바다" not in res.text  # 에러 메시지로는 정답이 새지 않는다
    assert len(fake_hint.calls) == 5  # 6번째는 Claude까지 가지 않는다


def test_힌트가_막힌_뒤에도_추측은_할_수_있다(client, fake_hint):
    for _ in range(6):
        ask_hint(client)
    assert guess(client, "하늘").status_code == 200


def test_Claude가_실패한_요청은_횟수에_세지_않는다(client, fake_hint):
    fake_hint.fail = True
    for _ in range(5):
        assert ask_hint(client).status_code == 502
    fake_hint.fail = False

    for _ in range(5):
        assert ask_hint(client).status_code == 200  # 실패는 안 셌으니 아직 5번이 남아 있다
    assert ask_hint(client).status_code == 409


def test_새_게임을_하면_힌트_횟수가_다시_5번이다(client, fake_hint):
    for _ in range(5):
        ask_hint(client)
    assert ask_hint(client).status_code == 409

    client.post("/api/game/new")
    for _ in range(5):
        assert ask_hint(client).status_code == 200
