"""POST /api/guess — 추측"""
from conftest import cosine, guess


# ── 확인할 것 1: 목록에 있는 단어의 유사도와 순위 ──────────────────────────

def test_정답에_가까운_단어가_앞쪽_순위다(client, fake_embed):
    하늘 = guess(client, "하늘").json()
    물고기 = guess(client, "물고기").json()
    컴퓨터 = guess(client, "컴퓨터").json()

    assert 하늘["rank"] <= 50
    assert 물고기["rank"] <= 50
    assert 컴퓨터["rank"] > 1000
    assert 하늘["similarity"] > 컴퓨터["similarity"]
    assert 물고기["similarity"] > 컴퓨터["similarity"]
    assert fake_embed.calls == []  # 목록 단어는 Voyage를 부르지 않는다


def test_응답_모양과_유사도_표시(client, vectors):
    res = guess(client, "하늘")
    assert res.status_code == 200
    body = res.json()
    assert set(body) == {"word", "similarity", "rank", "in_list", "correct"}
    assert body["word"] == "하늘"
    assert body["in_list"] is True
    assert body["correct"] is False
    # 코사인 유사도 × 100, 소수 둘째 자리까지
    assert body["similarity"] == round(cosine(vectors["바다"], vectors["하늘"]) * 100, 2)


def test_순위는_정답과의_유사도가_더_높은_목록_단어_수_더하기_1이다(client, vectors):
    body = guess(client, "하늘").json()
    sim = cosine(vectors["바다"], vectors["하늘"])
    higher = sum(1 for w, v in vectors.items() if cosine(vectors["바다"], v) > sim)
    assert body["rank"] == higher + 1


def test_정답을_맞히면_1위이고_correct가_true다(client):
    body = guess(client, "바다").json()
    assert body["rank"] == 1
    assert body["correct"] is True
    assert body["similarity"] == 100.0
    assert body["in_list"] is True


# ── 확인할 것 2: 목록에 없는 단어 ────────────────────────────────────────

def test_목록에_없는_단어는_Voyage로_임베딩해서_순위를_낸다(client, fake_embed, vectors):
    fake_embed.vector = vectors["하늘"]  # 사막의 벡터가 하늘과 같다고 가정
    body = guess(client, "사막").json()

    assert fake_embed.calls == ["사막"]
    assert body["in_list"] is False
    assert body["correct"] is False
    assert body["similarity"] == round(cosine(vectors["바다"], vectors["하늘"]) * 100, 2)
    assert body["rank"] == guess(client, "하늘").json()["rank"]


def test_정답과_정반대인_단어는_맨_뒤_순위다(client, fake_embed, vectors):
    fake_embed.vector = [-x for x in vectors["바다"]]
    body = guess(client, "레일바이크").json()
    assert body["similarity"] == -100.0
    assert body["rank"] == 3035 + 1  # 목록 단어 전부가 더 가깝다


def test_목록에_없는_단어가_정답보다_가까울_수는_없다(client, fake_embed, vectors):
    # 정답과 똑같은 벡터여도 정답 자신(1위)을 밀어내지 못한다. 유사도가 같으면 '더 높은' 게 아니다.
    fake_embed.vector = vectors["바다"]
    body = guess(client, "큰바다").json()
    assert body["rank"] == 1
    assert body["correct"] is False  # 정답은 단어가 같을 때만


# ── 막을 것 ─────────────────────────────────────────────────────────────

def test_빈_입력은_400이다(client):
    for word in ["", "   ", "\t\n"]:
        res = guess(client, word)
        assert res.status_code == 400
        assert isinstance(res.json()["detail"], str)


def test_앞뒤_공백은_지우고_처리한다(client):
    body = guess(client, "  하늘  ").json()
    assert body["word"] == "하늘"
    assert body["in_list"] is True


def test_같은_단어를_두_번_넣으면_409다(client):
    assert guess(client, "하늘").status_code == 200
    res = guess(client, "하늘")
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)


def test_공백만_다른_같은_단어도_409다(client):
    assert guess(client, "하늘").status_code == 200
    assert guess(client, " 하늘 ").status_code == 409


def test_목록에_없는_단어도_두_번_넣으면_409다(client, fake_embed, vectors):
    fake_embed.vector = vectors["하늘"]
    assert guess(client, "사막").status_code == 200
    assert guess(client, "사막").status_code == 409
    assert fake_embed.calls == ["사막"]  # 두 번째는 Voyage까지 가지 않는다


def test_정답을_맞힌_뒤의_추측은_409다(client):
    assert guess(client, "바다").json()["correct"] is True
    res = guess(client, "하늘")
    assert res.status_code == 409
    assert isinstance(res.json()["detail"], str)


def test_Voyage가_실패하면_502다(client, fake_embed):
    fake_embed.fail = True
    res = guess(client, "사막")
    assert res.status_code == 502
    assert isinstance(res.json()["detail"], str)


def test_Voyage가_실패한_단어는_기록에_남지_않는다(client, fake_embed, vectors):
    fake_embed.fail = True
    assert guess(client, "사막").status_code == 502
    fake_embed.fail = False
    fake_embed.vector = vectors["하늘"]
    assert guess(client, "사막").status_code == 200  # 다시 넣을 수 있다


def test_빈_입력은_Voyage를_부르지_않는다(client, fake_embed):
    guess(client, "   ")
    assert fake_embed.calls == []


def test_단어_없이_보내면_422다(client):
    # FastAPI가 요청 모양이 틀린 것을 막아 주는 기본 응답
    assert client.post("/api/guess", json={}).status_code == 422
