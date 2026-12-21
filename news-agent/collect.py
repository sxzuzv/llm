"""
신문사별 연예 뉴스 수집 그래프

START > yna(연합뉴스) 데이터 수집
      > sportschosun(스포츠조선) 데이터 수집 > 새로운 글 체크 > 번역 > 저장 > END
"""
import operator
from email.utils import parsedate_to_datetime
from typing import Annotated, TypedDict

import feedparser
from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from database import SessionLocal
from models import Article


class CollectState(TypedDict):
    fetched: Annotated[list[dict], operator.add]
    new_articles: list[dict]
    saved_count: int


def read_feed(url, source):
    feed = feedparser.parse(url)
    articles = []

    for entry in feed.entries:
        articles.append({
            'source': source,
            'title': entry.title,
            'link': entry.link,
            'published': parsedate_to_datetime(entry.published),
            'summary': entry.summary
        })

    return articles

def fetch_yna(state: CollectState):
    return {'fetched': read_feed('https://www.yna.co.kr/rss/entertainment.xml', 'yna')}


def fetch_sportschosun(state: CollectState):
    return {'fetched': read_feed('https://www.sportschosun.com/rss/index_enter.htm', 'sportschosun')}


def filter_new(state: CollectState):
    new_articles = []

    with SessionLocal() as db:
        for article in state['fetched']:
            found = db.scalar(select(Article).where(Article.link == article['link']))
            if not found:
                new_articles.append(article)

    return {'new_articles': new_articles}


def save(state: CollectState):
    with SessionLocal() as db:
        for article in state['new_articles']:
            db.add(Article(**article))
        db.commit()

    return {'saved_count': len(state['new_articles'])}


builder = StateGraph(CollectState)
builder.add_node('fetch_yna', fetch_yna)
builder.add_node('fetch_sportschosun', fetch_sportschosun)
builder.add_node('filter_new', filter_new)
builder.add_node('save', save)
builder.add_edge(START, 'fetch_yna')
builder.add_edge(START, 'fetch_sportschosun')
builder.add_edge('fetch_yna', 'filter_new')
builder.add_edge('fetch_sportschosun', 'filter_new')
builder.add_edge('filter_new', 'save')
builder.add_edge('save', END)
graph = builder.compile()

if __name__ == '__main__':
    result = graph.invoke({})
    print('저장', result['saved_count'], '건')