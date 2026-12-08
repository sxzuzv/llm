"""AI 힌트. Claude에게 정답과 지금까지의 추측을 알려 주고 한두 문장 힌트를 받는다."""
import anthropic

from config import settings

MODEL = "claude-haiku-5-5"  # 힌트는 짧은 글이라 가장 가벼운 모델을 쓴다

SYSTEM_PROMPT = """\
너는 단어 맞히기 게임(Semantle 한국어판)의 힌트 도우미다.
플레이어는 숨겨진 단어를 맞히려고 단어를 넣고, 정답과 뜻이 얼마나 가까운지(유사도)와 순위를 본다. 순위는 1에 가까울수록 정답에 가깝다.

사용자 메시지에 정답과 지금까지의 추측(유사도·순위)이 들어 있다. 이를 읽고 플레이어가 다음에 어느 방향으로 생각하면 좋을지 힌트를 준다.

규칙:
- 반드시 한국어로, 한두 문장만 쓴다.
- 정답 단어를 절대 말하지 않는다. "정답은 ~이다"처럼 직접 알려 주는 말은 게임을 망치는 가장 큰 잘못이다. 정답을 글자 그대로 포함하는 말(조사가 붙은 형태, 띄어 쓴 형태 포함)도 쓰지 않는다.
- 정답에 가까운 단어를 넣었다면, 그 단어와 정답이 어떤 점에서 이어지는지 말해 주는 것은 좋다. 다만 정답 자체를 대신 말해서는 안 된다.
- 정답의 첫 글자를 말하지 않는다. 초성, 받침, 글자 모양에 대한 말도 하지 않는다.
- 정답의 글자 수를 말하지 않는다. "두 글자", "짧은 단어", "긴 단어"처럼 길이를 짐작하게 하는 말도 하지 않는다.
- 이미 가까운 단어(순위 숫자가 작은 단어)를 넣었다면 그 방향을 이어 가도록 돕는다.
- 추측 목록에 "(언급 금지)"가 붙은 단어는 정답과 전혀 다른 방향이다. 그 단어와 그 방향은 힌트에서 언급하지 않는다. "그쪽은 아니다", "~와는 거리가 멀다" 같은 말도 하지 않는다.
- 먼 단어만 있어도 그 단어를 탓하지 말고, 정답을 맞힐 수 있는 쪽으로 가는 길만 제안한다.
- 정답의 뜻, 쓰임, 분위기, 떠올릴 장면처럼 뜻에 관한 단서만 준다.
- 추측이 아직 없으면 정답이 속한 큰 갈래를 넌지시 알려 준다.
"""


def anthropic_client() -> anthropic.Anthropic:
    return anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)


FAR_RANK = 1000  # 이 순위보다 뒤(숫자가 큼)면 정답과 전혀 다른 방향으로 본다(전체 3,035개 중)


def _user_message(answer: str, guesses: list[dict]) -> str:
    lines = [f"정답: {answer}", "", "지금까지의 추측(정답에 가까운 순):"]
    if guesses:
        for g in sorted(guesses, key=lambda g: g["rank"]):
            far = " (언급 금지)" if g["rank"] > FAR_RANK else ""
            lines.append(f"- {g['word']}: 유사도 {g['similarity']:.2f}, 순위 {g['rank']}위{far}")
    else:
        lines.append("- 아직 없음")
    lines += ["", "플레이어에게 보여 줄 힌트를 써 줘."]
    return "\n".join(lines)


MAX_ATTEMPTS = 3  # 정답이 새면 이만큼까지 다시 만든다

RETRY_NOTE = (
    "\n\n(앞서 쓴 힌트에 정답 단어가 들어 있어서 버렸다. "
    "이번에는 정답 단어를 어떤 형태로도 쓰지 말고, 뜻에 관한 단서만 한두 문장으로 써 줘.)"
)


def leaks_answer(text: str, answer: str) -> bool:
    """힌트에 정답이 들어 있는지 본다. 조사가 붙어도, 띄어 써도 잡는다."""
    squeezed = "".join(text.split())
    return answer in squeezed


def make_hint(answer: str, guesses: list[dict]) -> str:
    """힌트 문장을 만든다.

    정답이 들어 있으면 버리고 다시 만든다(프롬프트로 금지해도 모델이 어길 수 있어서).
    계속 새면 예외를 올린다. Claude 호출이 실패해도 예외를 그대로 올린다(502로 바꾸는 건 라우터).
    """
    client = anthropic_client()
    content = _user_message(answer, guesses)

    for _ in range(MAX_ATTEMPTS):
        response = client.messages.create(
            model=MODEL,
            max_tokens=2048,  # 생각하는 데 쓰는 토큰도 포함된다
            output_config={"effort": "low"},  # 짧은 글이라 오래 생각할 필요가 없다
            system=SYSTEM_PROMPT,
            messages=[{"role": "user", "content": content}],
        )
        text = "".join(b.text for b in response.content if b.type == "text").strip()
        if text and not leaks_answer(text, answer):
            return text
        content = _user_message(answer, guesses) + RETRY_NOTE

    raise RuntimeError("힌트에 정답이 계속 들어 있거나 비어 있다")
