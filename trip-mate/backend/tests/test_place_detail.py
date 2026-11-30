# 상세 API 계약 테스트 — spec/place-detail.md 기준
# GET /api/places/{contentid}: 목록 카드에 쓰는 값 + 설명(overview)
# 실제 DB를 쓴다. 테스트가 바꾼 찜은 테스트가 끝날 때 원래대로 돌린다.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from database import SessionLocal
from main import app
from models import Favorite

client = TestClient(app)

PLACE = '2744431'  # 오글오글오토캠핑장 (사진 있음)
MISSING = '0000000'

# 목록 카드의 키 + 설명
DETAIL_KEYS = {
    'contentid', 'contenttypeid', 'title', 'addr1', 'firstimage', 'cpyrhtDivCd',
    'liked', 'like_count', 'trip_names', 'overview',
}


def detail(contentid=PLACE):
    return client.get(f'/api/places/{contentid}')


def like(contentid=PLACE):
    return client.post(f'/api/places/{contentid}/like')


def favorite_rows(contentid):
    with SessionLocal() as db:
        return db.scalar(
            select(func.count()).select_from(Favorite).where(Favorite.contentid == contentid)
        )


def set_favorite(contentid, on):
    with SessionLocal() as db:
        db.execute(delete(Favorite).where(Favorite.contentid == contentid))
        if on:
            db.add(Favorite(contentid=contentid))
        db.commit()


@pytest.fixture
def place():
    # 시작할 때는 찜이 없는 상태로 맞추고, 끝나면 원래 상태로 돌린다
    was_on = favorite_rows(PLACE) > 0
    set_favorite(PLACE, False)
    yield PLACE
    set_favorite(PLACE, was_on)


# ---------- 내용 ----------


def test_상세는_200과_정해진_키만_돌려준다(place):
    res = detail()
    assert res.status_code == 200
    assert set(res.json()) == DETAIL_KEYS


def test_상세의_기본_값은_places_json과_같다(place):
    body = detail().json()
    assert body['contentid'] == PLACE
    assert body['contenttypeid'] == '28'
    assert body['title'] == '오글오글오토캠핑장'
    assert body['addr1'] == '경상북도 경주시 산내면 문복로 1637-32'
    assert body['firstimage'].startswith('https://')
    assert body['cpyrhtDivCd'] == 'Type3'


def test_상세에는_설명이_들어_있다(place):
    overview = detail().json()['overview']
    assert isinstance(overview, str)
    assert overview.startswith('오글오글 글램핑')


def test_목록과_상세의_카드_값이_같다(place):
    items = client.get('/api/places', params={'q': '오글오글'}).json()['items']
    card = next(item for item in items if item['contentid'] == PLACE)
    body = detail().json()
    body.pop('overview')
    assert body == card


def test_사진이_없는_장소도_상세를_볼_수_있다(place):
    # 사진이 비어 있는 장소 하나를 목록에서 찾는다
    for page in range(1, 14):
        items = client.get('/api/places', params={'page': page, 'size': 50}).json()['items']
        empty = next((item for item in items if item['firstimage'] == ''), None)
        if empty:
            break
    assert empty is not None
    res = detail(empty['contentid'])
    assert res.status_code == 200
    assert res.json()['firstimage'] == ''


# ---------- 없는 장소 ----------


def test_없는_장소는_404와_한국어_메시지():
    res = detail(MISSING)
    assert res.status_code == 404
    message = res.json()['detail']
    assert isinstance(message, str)
    assert any('가' <= ch <= '힣' for ch in message)


# ---------- 찜 ----------


def test_찜하지_않은_장소는_해제와_0개(place):
    body = detail().json()
    assert body['liked'] is False
    assert body['like_count'] == 0


def test_찜하면_상세에_바로_반영된다(place):
    like()
    body = detail().json()
    assert body['liked'] is True
    assert body['like_count'] == 1


def test_상세에서_해제하면_원래대로(place):
    like()
    like()
    body = detail().json()
    assert body['liked'] is False
    assert body['like_count'] == 0


def test_상세에서_누른_찜이_목록에도_보인다(place):
    like()
    items = client.get('/api/places', params={'q': '오글오글'}).json()['items']
    card = next(item for item in items if item['contentid'] == PLACE)
    assert card['liked'] is True


def test_다른_장소의_찜에는_영향이_없다(place):
    # 실제 DB 에 직접 눌러 둔 찜이 있을 수 있으니 "해제"가 아니라 "누르기 전과 같다"를 본다
    items = client.get('/api/places', params={'size': 50}).json()['items']
    other = next(item for item in items if item['contentid'] != PLACE)['contentid']
    before = detail(other).json()
    like()
    assert detail(other).json() == before


# ---------- 주소가 서로 겹치지 않는다 ----------


def test_like_주소는_그대로_동작한다(place):
    assert like().json() == {'liked': True, 'like_count': 1}
