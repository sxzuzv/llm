import trafilatura
from langchain.agents import create_agent
from langchain.tools import tool
from langchain_anthropic import ChatAnthropic
from sqlalchemy import select

from config import settings
from database import SessionLocal
from models import Article


model = ChatAnthropic(model='claude-haiku-5-5', api_key=settings.ANTHROPIC_API_KEY)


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
                'published': article.published.isoformat(),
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
                'published': article.published.isoformat(),
                'summary': article.summary
            })

        return items


@tool
def read_article(link: str):
    """
    link의 원문을 읽어서 본문에 해당하는 글을 반환한다.
    """
    html = trafilatura.fetch_url(link)
    if html is None:
        return '원문을 받을 수 없습니다.'

    text = trafilatura.extract(html)
    if text is None:
        return '본문이 없습니다.'
    
    return text


READER_PROMPT = '''
너는 연예계 아티클 요약 담당이야.
받은 주소의 원문을 read_article로 읽고, 한국어로 요약해.

- 무엇인지, 왜 나왔는지, 핵심 내용을 다섯 줄 안으로 요약한다.
- 원문을 읽지 못한 경우, 못 읽었다고 답한다.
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
    result = reader.invoke({'messages': [{'role': 'user', 'content': link}]})
    return result['messages'][-1].text


SYSTEM_PROMPT = '''
너는 연예계 소식 비서야. 짧게 한국어로 답해줘.

- 소식을 물어보면 도구로 찾은 글만 답하고, 글마다 링크를 붙여줘.
- 찾은 글이 없으면 없다고 말해줘.
'''

agent = create_agent(
    model,
    tools=[recent_articles, search_articles, summarize_article],
    system_prompt=SYSTEM_PROMPT
)