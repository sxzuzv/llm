import operator
from dataclasses import dataclass
from typing import Annotated, TypedDict

import trafilatura
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langchain.tools import tool, ToolRuntime
from langchain_anthropic import ChatAnthropic
from langgraph.graph import START, END, StateGraph
from langgraph.types import Send
from pydantic import BaseModel, Field
from sqlalchemy import select

import httpx

from config import settings
from database import SessionLocal
from models import Article


model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)


@dataclass
class UserContext:
    user_id: str = 'me'


# ---------------------------------------------------------------
# 기사 조회 도구
# ---------------------------------------------------------------

@tool
def recent_articles(count: int = 10, source: str = ''):
    """
    최근 글을 count개 가져온다.
    제목, 링크, 날짜, 요약 정보를 반환한다.
    source는 yna(연합뉴스), sportschosun(스포츠조선), 비우면 모두
    """
    with SessionLocal() as db:
        stmt = select(Article)
        if source:
            stmt = stmt.where(Article.source == source)

        stmt = stmt.order_by(Article.published.desc()).limit(count)
        articles = db.scalars(stmt).all()

        items = []
        for article in articles:
            items.append({
                'title': article.title,
                'link': article.link,
                'published': str(article.published),
                'summary': article.summary
            })

        return items


@tool
def search_articles(keyword: str):
    """
    제목, 요약에서 keyword가 들어간 글을 찾는다.
    제목, 링크, 날짜, 요약 정보를 반환한다.
    """
    with SessionLocal() as db:
        stmt = select(Article).where(
            Article.title.icontains(keyword) | Article.summary.icontains(keyword)
        )
        articles = db.scalars(stmt).all()

        items = []
        for article in articles:
            items.append({
                'title': article.title,
                'link': article.link,
                'published': str(article.published),
                'summary': article.summary
            })

        return items


# ---------------------------------------------------------------
# 요약 담당 에이전트
# ---------------------------------------------------------------

@tool
def read_article(link: str):
    """
    link의 원문을 읽어서 본문에 해당하는 글을 반환한다.
    """
    print('원문 읽기 : ', link)
    html = trafilatura.fetch_url(link)
    if html is None:
        return '원문을 받을 수 없습니다.'

    text = trafilatura.extract(html)
    if text is None:
        return '본문이 없습니다.'

    return text


READER_PROMPT = '''
너는 연예계 기사 요약 담당이야.
받은 주소의 원문을 read_article로 읽고, 한국어로 요약해.

- 누구의 어떤 소식인지, 왜 나왔는지, 핵심 내용을 다섯 줄 안으로 요약해.
- 원문을 읽지 못한 경우, 못 읽었다고만 답해.
'''

reader = create_agent(
    model,
    tools=[read_article],
    system_prompt=READER_PROMPT
)


@tool
def summarize_article(link: str):
    """
    link의 원문을 요약 담당이 읽고, 한국어로 요약해준다.
    """
    print('요약 담당 : ', link)
    result = reader.invoke({'messages': [{'role': 'user', 'content': link}]})
    return result['messages'][-1].text


# ---------------------------------------------------------------
# 관심사 저장 / 조회 도구
# ---------------------------------------------------------------

@tool
def save_interests(interests: list[str], runtime: ToolRuntime[UserContext]):
    """
    내 연예계 관심사 목록을 저장한다. 예) ['아이유', '드라마', 'K-POP', ...]
    """
    runtime.store.put(('users',), runtime.context.user_id, {'interests': interests})
    return f'관심사를 저장했습니다: {", ".join(interests)}'


@tool
def get_interests(runtime: ToolRuntime[UserContext]):
    """
    저장해둔 연예계 관심사 목록을 가져온다.
    """
    item = runtime.store.get(('users',), runtime.context.user_id)
    if item is None:
        return '저장된 관심사가 없습니다.'
    return item.value['interests']


# ---------------------------------------------------------------
# 브리핑 그래프: pick -> summarize_one(기사별 병렬) -> write_briefing
# ---------------------------------------------------------------

class Picked(BaseModel):
    links: list[str] = Field(description='관심사에 맞는 글의 link 목록')


picker = model.with_structured_output(Picked)


class BriefingState(TypedDict):
    interests: list[str]
    articles: list[dict]
    # 병렬로 실행된 summarize_one의 결과를 이어 붙인다
    summaries: Annotated[list[str], operator.add]
    briefing: str


class ArticleState(TypedDict):
    article: dict


def pick(state: BriefingState):
    with SessionLocal() as db:
        stmt = select(Article).order_by(Article.published.desc()).limit(50)
        articles = db.scalars(stmt).all()

    article_list = ''
    for article in articles:
        article_list += f'{article.source} | {article.link} | {article.title}\n'

    prompt = f'''
    관심사 : {state['interests']}

    글 목록 (출처 | link | 제목):
    {article_list}
    사용자의 관심사에 맞는 글을 yna와 sportschosun에서 각각 세 개까지 골라줘.
    관심사에 적힌 인물이나 그룹, 분야와 직접 관련된 글만 골라줘(한글, 일본어, 영어 표기 포함).
    같은 K-POP이나 연예 소식이라는 이유만으로는 고르지 마.
    세 개를 채우지 않아도 되고, 적합한 글이 없다면 빈 목록을 반환해.
    '''

    result = picker.invoke(prompt)

    picked = []
    for article in articles:
        if article.link in result.links:
            picked.append({
                'source': article.source,
                'title': article.title,
                'link': article.link,
                'summary': article.summary
            })

    return {'articles': picked}


# 순차 처리 버전 (현재는 병렬 버전인 summarize_one을 사용)
def summarize_all(state: BriefingState):
    summaries = []

    for article in state['articles']:
        summary = summarize_article.invoke({'link': article['link']})
        summaries.append(f"{article['title']}\n{article['link']}\n{summary}")

    return {'summaries': summaries}


def summarize_one(state: ArticleState):
    article = state['article']
    summary = summarize_article.invoke({'link': article['link']})
    return {'summaries': [f"{article['title']}\n{article['link']}\n{summary}"]}


def to_each_article(state: BriefingState):
    sends = []

    if not state['articles']:
        return 'no_article'

    for article in state['articles']:
        sends.append(Send('summarize_one', {'article': article}))

    return sends


def no_article(state: BriefingState):
    return {'briefing': '관심사에 맞는 기사가 없습니다.'}


def write_briefing(state: BriefingState):
    summaries = '\n\n'.join(state['summaries'])

    prompt = f'''
    아래의 글 요약된 내용을 바탕으로 오늘의 연예계 소식 브리핑을 쓴다.
    글마다 제목 한 줄, 요약 두 줄, 링크

    {summaries}
    '''
    answer = model.invoke(prompt)
    return {'briefing': answer.text}


builder = StateGraph(BriefingState)
builder.add_node('pick', pick)
# builder.add_node('summarize_all', summarize_all)
builder.add_node('summarize_one', summarize_one)
builder.add_node('write_briefing', write_briefing)
builder.add_node('no_article', no_article)

builder.add_edge(START, 'pick')
# builder.add_edge('pick', 'summarize_all')
# builder.add_edge('summarize_all', 'write_briefing')
builder.add_conditional_edges('pick', to_each_article, ['summarize_one', 'no_article'])
builder.add_edge('summarize_one', 'write_briefing')
builder.add_edge('write_briefing', END)
builder.add_edge('no_article', END)
briefing_graph = builder.compile()


@tool
def make_briefing(runtime: ToolRuntime[UserContext]):
    """
    내 관심사에 맞는 최근 글을 골라 요약한 오늘의 연예계 브리핑을 만드는 기능
    """
    item = runtime.store.get(('users',), runtime.context.user_id)
    if item is None:
        return '저장된 관심사가 없다. 관심 있는 연예인이나 분야를 알려달라고 물어봐'

    result = briefing_graph.invoke({'interests': item.value['interests']})
    # 고른 글이 하나도 없으면 write_briefing이 실행되지 않아 briefing 값이 없다
    return result.get('briefing', '관심사에 맞는 최근 글이 없습니다.')


ISSUES_URL=f'https://api.github.com/repos/{settings.GITHUB_REPO}/issues'
GITHUB_HEADERS = {'Authorization': f'Bearer {settings.GITHUB_TOKEN}'}

@tool
def create_issue(title: str, body: str):
    """
    프로젝트 저장소에 새로운 github 이슈를 생성한다.
    """
    response = httpx.post(
        ISSUES_URL,
        headers=GITHUB_HEADERS,
        json={'title': title, 'body': body}
    )

    if response.status_code != 201:
        return f'이슈 생성 실패 {response.status_code} / {response.text}'

    return response.json()['html_url']


@tool
def list_issues():
    """
    프로젝트 저장소의 열린 이슈 목록을 가져온다. 번호, 제목, 본문을 반환한다.
    """
    response = httpx.get(ISSUES_URL, headers=GITHUB_HEADERS)
    if response.status_code != 200:
        return f'이슈를 읽지 못했습니다. {response.status_code}'

    items = []
    for issue in response.json():
        items.append({
            'number': issue['number'],
            'title': issue['title'],
            'body': issue['body']
        })
    return items


@tool
def comment_issue(number: int, body: str):
    """
    등록된 이슈 number에 댓글을 단다.
    """
    # https://api.github.com/repos/OWNER/REPO/issues/ISSUE_NUMBER/comments
    response = httpx.post(
        f'{ISSUES_URL}/{number}/comments',
        headers=GITHUB_HEADERS,
        json={'body': body}
    )

    if response.status_code != 201:
        return f'댓글 생성에 실패했습니다. {response.status_code}'

    return response.json()['html_url']


# ---------------------------------------------------------------
# 메인 에이전트
# ---------------------------------------------------------------

SYSTEM_PROMPT = '''
너는 연예계 소식 비서야. 짧게 한국어로 답해줘.

- 소식을 물어보면 도구로 찾은 글만 답하고, 글마다 링크를 붙여줘.
- 찾은 글이 없으면 없다고 말해줘.
- 사용자가 관심 있는 연예인이나 분야를 말하면 save_interests로 저장하고, 관심사를 물어보면 get_interests로 확인해.
- 브리핑을 부탁받으면 make_briefing을 사용해서 받은 브리핑을 그대로 전달해.
- 사용자가 프로젝트의 버그나 할일을 말하면 create_issue로 이슈를 생성해.
'''

agent = create_agent(
    model,
    tools=[
        recent_articles,
        search_articles,
        summarize_article,
        save_interests,
        get_interests,
        make_briefing,
        create_issue,
        list_issues,
        comment_issue
    ],
    system_prompt=SYSTEM_PROMPT,
    context_schema=UserContext,
    # 이슈 생성, 댓글은 실행 전에 사용자의 승인을 받는다
    middleware=[
        HumanInTheLoopMiddleware(
            interrupt_on={
                'create_issue': {'allowed_decisions': ['approve', 'reject']},
                'comment_issue': {'allowed_decisions': ['approve', 'reject']}
            }
        )
    ]
)