"""
승인 대기 중에 받은 답이 승인인지, 거절인지, 애매한지 판단한다.

잘못 승인하면 되돌리기 어려우므로, 문장 전체가 승인 표현일 때만 승인한다.
"""
import re
import unicodedata

APPROVE = 'approve'
REJECT = 'reject'
UNCLEAR = 'unclear'

# 하나라도 들어 있으면 승인하지 않고 거절한다
REJECT_WORDS = (
    '하지마', '하지말', '지마', '말아', '취소', '아니', '아뇨', '거절', '거부', '반려',
    '안돼', '안됨', '안해', '안할', '않', '싫', '그만', '중단', '멈춰', '보류',
    '불승인', 'ㄴㄴ', 'cancel', 'reject', 'stop',
)
# 다른 단어의 일부일 수 있어서, 답 전체가 같을 때만 거절로 본다
REJECT_EXACT = ('no', 'nope', '노')

# 승인 표현 앞뒤에 붙어도 되는 말 (이 말만으로는 승인이 아니다)
FILLER = (
    '(?:네|넵|예|응|어|그래|좋아요|좋아|좋습니다|오케이|okay|ok|yes|그럼|바로|이제|'
    '이대로|그대로|이거|그거|이슈|댓글|작업)'
)

# 승인 표현
CORE = (
    '(?:'
    '승인(?:해도돼요|해도돼|해도됩니다|해주세요|해줘|해요|해|합니다|할게요|할게|함|'
    '이요|요|이야|입니다|완료)?'
    '|(?:진행|등록|생성)(?:해도돼요|해도돼|해도됨|해도됩니다|해도좋아요|해도좋아|'
    '해도괜찮아|해주세요|해줘요|해줘|해요|해라|해|하자|하세요|시켜줘|시켜|'
    '부탁해요|부탁해|부탁드려요|부탁드립니다)'
    '|(?:만들어|올려|달아)(?:도돼요|도돼|도좋아|주세요|줘요|줘|요|라)?'
    ')'
)

APPROVAL_PATTERN = re.compile(f'{FILLER}*{CORE}(?:{FILLER}|{CORE})*')

# 승인 답변은 짧다. 긴 문장은 조건이나 수정 요청일 수 있다
MAX_APPROVAL_LENGTH = 30


def normalize(text: str) -> str:
    """공백, 문장부호, 이모지를 없애고 소문자로 맞춘다."""
    text = unicodedata.normalize('NFC', text).lower()
    return ''.join(char for char in text if char.isalnum())


def judge(text: str) -> str:
    """답변을 보고 APPROVE, REJECT, UNCLEAR 중 하나를 반환한다."""
    normalized = normalize(text)

    if normalized in REJECT_EXACT or any(word in normalized for word in REJECT_WORDS):
        return REJECT

    # 물음표가 있으면 되묻는 말이다. 예) '승인해도 돼?'
    if '?' in text or '？' in text:
        return UNCLEAR

    if len(normalized) <= MAX_APPROVAL_LENGTH and APPROVAL_PATTERN.fullmatch(normalized):
        return APPROVE

    return UNCLEAR


def describe(request: dict) -> str:
    """승인받은 도구 호출이 무슨 작업인지 한 줄로 만든다."""
    name = request['name']
    args = request['args']

    if name == 'create_issue':
        line = f"이슈 생성: {args.get('title', '')}"
    elif name == 'comment_issue':
        line = f"{args.get('number', '?')}번 이슈에 댓글 달기: {args.get('body', '')}"
    else:
        line = f'{name} 실행'

    line = ' '.join(line.split())
    return line if len(line) <= 100 else line[:99] + '…'
