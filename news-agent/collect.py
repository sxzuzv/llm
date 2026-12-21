from email.utils import parsedate_to_datetime

import feedparser
from sqlalchemy import select

from database import SessionLocal
from models import Article


def collect_yna_entertainment():
    feed = feedparser.parse('https://www.yna.co.kr/rss/entertainment.xml')

    with SessionLocal() as db:
        new_count = 0

        for entry in feed.entries:
            found = db.scalar(select(Article).where(Article.link == entry.link))
            if found:
                continue

            article = Article(
                source='yna',
                title=entry.title,
                link=entry.link,
                published=parsedate_to_datetime(entry.published),
                summary=entry.summary
            )
            db.add(article)

            new_count += 1

        db.commit()
    print('[연합뉴스 연예] 저장 완료', new_count, '/', len(feed.entries))


def collect_sportschosun_entertainment():
    feed = feedparser.parse('https://www.sportschosun.com/rss/index_enter.htm')

    with SessionLocal() as db:
        new_count = 0

        for entry in feed.entries:
            found = db.scalar(select(Article).where(Article.link == entry.link))
            if found:
                continue

            article = Article(
                source='sportschosun',
                title=entry.title,
                link=entry.link,
                published=parsedate_to_datetime(entry.published),
                summary=entry.summary
            )
            db.add(article)

            new_count += 1

        db.commit()
    print('[스포츠조선 연예] 저장 완료', new_count, '/' , len(feed.entries))


collect_yna_entertainment()
collect_sportschosun_entertainment()