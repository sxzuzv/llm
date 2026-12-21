"""TourAPI에서 지역의 장소를 받아 places · documents 표에 넣는다.

실행: backend 폴더에서 `uv run python scripts/collect_area.py` (backend/.env에 DATA_GO_KR_KEY가 있어야 한다)
다시 돌려도 바뀐 장소(modifiedtime이 다른 장소)만 받는다. 중간에 멈춰도 이어서 받을 수 있다.
"""
import sys
import time
from pathlib import Path
from urllib.parse import unquote

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

sys.path.append(str(Path(__file__).resolve().parent.parent))  # backend 폴더에서 ai · config · database · models를 찾게

from ai.llm import embeddings
from config import settings
from database import SessionLocal
from models import Document, Place

BASE = 'https://apis.data.go.kr/B551011/KorService2/'

# 받을 지역 — 법정동 코드(서울 11 · 서대문구 410)
AREA = {'lDongRegnCd': '11', 'lDongSignguCd': '110'}
# 받을 분류 — 관광지 12 · 음식점 39
CONTENT_TYPES = ['12', '39']

# 분류 번호마다 응답의 영어 컬럼 이름 → 글에 붙일 한국어 이름표
LABELS = {
    '12': {'usetime': '이용 시간', 'restdate': '쉬는 날', 'parking': '주차'},
    '39': {'firstmenu': '대표 메뉴', 'treatmenu': '메뉴', 'opentimefood': '영업시간', 'restdatefood': '쉬는 날', 'parkingfood': '주차'},
}

PLACE_COLUMNS = ['contentid', 'contenttypeid', 'title', 'addr1', 'firstimage', 'cpyrhtDivCd', 'mapx', 'mapy', 'modifiedtime', 'overview']

PAGE_SIZE = 100
RETRIES = 3


def call(operation, **params):
    """TourAPI를 부르고 item 목록을 돌려준다. 실패하면 이유를 담아 RuntimeError."""
    params['serviceKey'] = unquote(settings.DATA_GO_KR_KEY)
    params['MobileOS'] = 'ETC'
    params['MobileApp'] = 'trip-mate'
    params['_type'] = 'json'

    for attempt in range(1, RETRIES + 1):
        try:
            response = httpx.get(BASE + operation, params=params, timeout=30)
            break
        except httpx.TransportError as error:
            # 에러 글에 주소가 들어가면 서비스 키가 그대로 보이므로, 종류만 알린다
            if attempt == RETRIES:
                raise RuntimeError(f'TourAPI에 연결하지 못했습니다({operation}): {type(error).__name__}') from None
            time.sleep(attempt)

    if response.status_code != 200:
        raise RuntimeError(f'TourAPI가 오류로 답했습니다({operation}): HTTP {response.status_code}')

    try:
        data = response.json()
    except ValueError:
        # 키가 틀리거나 호출 한도를 넘으면 JSON이 아닌 글이 온다
        raise RuntimeError(f'TourAPI가 JSON이 아닌 답을 줬습니다({operation}): {response.text[:100]}') from None

    body = data.get('response', {}).get('body')
    if body is None:
        raise RuntimeError(f'TourAPI 오류({operation}): {str(data)[:150]}')
    if not body['items']:
        return []

    items = body['items']['item']
    # 장소가 하나뿐이면 목록이 아니라 딕셔너리로 올 수 있다
    return items if isinstance(items, list) else [items]


def clean_text(text):
    return text.replace('<br>', '\n').replace('<br />', '\n').strip()


# 받기 — 지역의 장소 목록(100개씩 쪽을 넘기며)
def fetch_list():
    items = []
    for content_type in CONTENT_TYPES:
        page = 1
        while True:
            rows = call('areaBasedList2', **AREA, contentTypeId=content_type, numOfRows=PAGE_SIZE, pageNo=page)
            items.extend(rows)
            if len(rows) < PAGE_SIZE:
                break
            page += 1
    return items


# 받기 — 장소 하나의 공통 정보(소개 포함) · 이용 정보. 공통 정보가 없으면 None
def fetch_detail(item):
    commons = call('detailCommon2', contentId=item['contentid'])
    if not commons:
        return None
    intros = call('detailIntro2', contentId=item['contentid'], contentTypeId=item['contenttypeid'])
    intro = intros[0] if intros else {}
    return commons[0], intro


# 다듬기 — places 행 하나 · documents 행 하나
def to_place(common):
    place = {}
    for column in PLACE_COLUMNS:
        place[column] = common.get(column, '')
    place['overview'] = clean_text(place['overview'])
    return place


def to_document(common, intro):
    lines = [common['title'], clean_text(common.get('overview', ''))]
    for key, label in LABELS.get(common['contenttypeid'], {}).items():
        value = clean_text(intro.get(key, ''))
        if value:
            lines.append(label + ': ' + value)
    return {'id': common['contentid'], 'source': 'tourapi', 'title': common['title'][:100], 'text': '\n'.join(lines)}


# 넣기 — 이미 있는 장소는 덮어쓴다. 벡터는 비워 두면 embed()가 새로 만든다
def save(place, document):
    place['embedding'] = None
    document['embedding'] = None

    with SessionLocal() as db:
        stmt = insert(Place).values(place)
        stmt = stmt.on_conflict_do_update(index_elements=['contentid'], set_=place)
        db.execute(stmt)

        stmt = insert(Document).values(document)
        stmt = stmt.on_conflict_do_update(index_elements=['id'], set_=document)
        db.execute(stmt)
        db.commit()


# 임베딩 — 벡터가 비어 있는 장소 · 글만(이번에 받은 것)
def embed():
    with SessionLocal() as db:
        places = db.scalars(select(Place).where(Place.embedding.is_(None))).all()
        texts = []
        for place in places:
            texts.append(place.title + '\n' + place.overview)
        vectors = embeddings.embed_documents(texts) if texts else []
        for place, vector in zip(places, vectors):
            place.embedding = vector

        documents = db.scalars(select(Document).where(Document.embedding.is_(None))).all()
        texts = []
        for document in documents:
            texts.append(document.text)
        vectors = embeddings.embed_documents(texts) if texts else []
        for document, vector in zip(documents, vectors):
            document.embedding = vector

        db.commit()
    print('임베딩 장소', len(places), '· 글', len(documents))


def main():
    if not settings.DATA_GO_KR_KEY:
        sys.exit('backend/.env에 DATA_GO_KR_KEY를 넣어 주세요.')

    items = fetch_list()
    print('목록', len(items))

    # DB에 있는 장소의 마지막 수정시간
    with SessionLocal() as db:
        saved = {}
        for place in db.scalars(select(Place)).all():
            saved[place.contentid] = place.modifiedtime

    for item in items:
        # DB의 마지막 수정시간과 같으면 바뀐 게 없으니 건너뛴다
        if saved.get(item['contentid']) == item['modifiedtime']:
            continue

        detail = fetch_detail(item)
        if detail is None:
            print('건너뜀(공통 정보 없음)', item['contentid'], item['title'])
            continue
        common, intro = detail
        save(to_place(common), to_document(common, intro))
        print('넣음', item['contentid'], item['title'])

    embed()


if __name__ == '__main__':
    main()
