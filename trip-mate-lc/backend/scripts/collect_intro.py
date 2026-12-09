import json
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import httpx
from sqlalchemy.dialects.postgresql import insert

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 database · models를 찾게

from config import settings
from database import SessionLocal
from models import Document, Place

PLACES_JSON = Path(__file__).resolve().parent.parent.parent / 'data' / 'places.json'
BASE = 'https://apis.data.go.kr/B551011/KorService2'

LABELS = {
    'firstmenu': '대표 메뉴',
    'treatmenu': '메뉴',
    'opentimefood': '영업시간',
    'restdatefood': '쉬는 날',
    'parkingfood': '주차',
}

def call(path, **params):
    params['serviceKey'] = unquote(settings.DATA_GO_KR_KEY)
    params['MobileOS'] = 'ETC'
    params['MobileApp'] = 'trip-mate'
    params['_type'] = 'json'

    res = httpx.get(BASE + path, params=params, timeout=30)
    items = res.json()['response']['body']['items']
    if not items:  # 결과가 없으면 items가 빈 문자열로 온다
        return None

    return items['item'][0]


def clean_text(text):
    return text.replace('<br>', '\n').strip()


def to_document(place, intro):
    lines = [place.title, place.overview]
    for key, label in LABELS.items():
        value = clean_text(intro.get(key, ''))
        if value:
            lines.append(label + ': ' + value)
    return {'id': place.contentid, 'source': 'tourapi', 'title': place.title, 'text': '\n'.join(lines)}


def collect_restaurants():
    """places.json의 음식점(39)을 상세 정보와 합쳐 documents 테이블에 넣는다. 여러 번 돌려도 같은 결과(id 기준 덮어쓰기)."""
    places = [p for p in json.loads(PLACES_JSON.read_text(encoding='utf-8')) if p['contenttypeid'] == '39']
    saved, failed = 0, []

    with SessionLocal() as db:
        for place in places:
            try:
                intro = call('/detailIntro2', contentId=place['contentid'], contentTypeId=39)
                if intro is None:
                    raise ValueError('상세 정보 없음')
                # to_document는 place.title처럼 점으로 읽으므로 Place 객체로 바꿔서 넘긴다
                doc = to_document(Place(**{k: place[k] for k in ('contentid', 'title', 'overview')}), intro)
                doc['title'] = doc['title'][:100]  # title 컬럼은 100자까지

                stmt = insert(Document).values(**doc)
                stmt = stmt.on_conflict_do_update(
                    index_elements=['id'],
                    set_={c: stmt.excluded[c] for c in ('source', 'title', 'text')},
                )
                db.execute(stmt)
                db.commit()
                saved += 1
            except Exception as e:  # 한 곳이 실패해도 나머지는 계속한다
                db.rollback()
                failed.append(place['contentid'])
                print(f"실패 {place['contentid']} {place['title']}: {e}")
            time.sleep(0.1)  # 서버에 너무 빨리 요청하지 않도록 잠깐 쉰다

    print(f'저장 {saved}곳, 실패 {len(failed)}곳 {failed}')


if __name__ == '__main__':
    collect_restaurants()
