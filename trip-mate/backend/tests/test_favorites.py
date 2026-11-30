# 찜(좋아요) 계약 테스트 — spec/favorites.md 기준
# 사용자는 한 명뿐이다 (로그인 · 사용자 구분 없음).
# 실제 DB를 쓴다. 테스트가 바꾼 찜은 테스트가 끝날 때 원래대로 돌린다.

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select

from database import SessionLocal
from main import app
from models import Favorite

client = TestClient(app)

PLACE = '2744431'  # 오글오글오토캠핑장


def like(contentid=PLACE):
    return client.post(f'/api/places/{contentid}/like')


def in_list(contentid=PLACE, q='오글오글'):
    items = client.get('/api/places', params={'q': q, 'size': 50}).json()['items']
    return next(item for item in items if item['contentid'] == contentid)


def favorite_rows(contentid):
    with SessionLocal() as db:
        return db.scalar(
            select(func.count()).select_from(Favorite).where(Favorite.contentid == contentid)
        )


def set_favorite(contentid, on):
    """테스트 준비 · 정리용으로 DB 를 직접 바꾼다."""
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


def test_처음_누르면_좋아요가_된다(place):
    res = like()
    assert res.status_code == 200
    assert res.json() == {'liked': True, 'like_count': 1}


def test_이미_누른_장소를_또_누르면_해제된다(place):
    like()
    res = like()
    assert res.status_code == 200
    assert res.json() == {'liked': False, 'like_count': 0}


def test_해제한_뒤_다시_누르면_또_좋아요가_된다(place):
    like()
    like()
    assert like().json() == {'liked': True, 'like_count': 1}


def test_응답_모양(place):
    assert set(like().json()) == {'liked', 'like_count'}


def test_좋아요는_데이터베이스에_저장된다(place):
    assert favorite_rows(PLACE) == 0
    like()
    assert favorite_rows(PLACE) == 1


def test_해제하면_데이터베이스에서_지워진다(place):
    like()
    like()
    assert favorite_rows(PLACE) == 0


def test_한_장소에_좋아요_기록은_하나뿐이다(place):
    for _ in range(5):
        like()
    assert favorite_rows(PLACE) <= 1


def test_없는_장소는_404와_한국어_메시지(place):
    res = like('0000000')
    assert res.status_code == 404
    detail = res.json()['detail']
    assert isinstance(detail, str)
    assert any('가' <= ch <= '힣' for ch in detail)


def test_없는_장소를_눌러도_기록이_생기지_않는다(place):
    with SessionLocal() as db:
        before = db.scalar(select(func.count()).select_from(Favorite))
    like('0000000')
    with SessionLocal() as db:
        after = db.scalar(select(func.count()).select_from(Favorite))
    assert before == after


# ---------- 목록에 반영 ----------


def test_목록의_좋아요_기본값은_해제와_0개(place):
    item = in_list()
    assert item['liked'] is False
    assert item['like_count'] == 0


def test_누르면_목록에_바로_반영된다(place):
    like()
    item = in_list()
    assert item['liked'] is True
    assert item['like_count'] == 1


def test_해제하면_목록도_원래대로(place):
    like()
    like()
    item = in_list()
    assert item['liked'] is False
    assert item['like_count'] == 0


def test_다른_장소에는_영향이_없다(place):
    # 실제 DB 에 직접 눌러 둔 찜이 있을 수 있으니 "전부 해제"가 아니라 "누르기 전과 같다"를 본다
    def others():
        items = client.get('/api/places', params={'size': 50}).json()['items']
        return {
            item['contentid']: (item['liked'], item['like_count'])
            for item in items
            if item['contentid'] != PLACE
        }

    before = others()
    assert before  # 비교할 장소가 있어야 한다
    like()
    assert others() == before


def test_찜한_장소가_검색과_쪽_나누기에서도_보인다(place):
    like()
    res = client.get('/api/places', params={'q': '오글오글 캠핑장'})
    item = next(i for i in res.json()['items'] if i['contentid'] == PLACE)
    assert item['liked'] is True


def test_찜을_눌러도_전체_개수는_그대로(place):
    before = client.get('/api/places').json()['total']
    like()
    assert client.get('/api/places').json()['total'] == before


def test_찜해도_순서는_바뀌지_않는다(place):
    before = [i['contentid'] for i in client.get('/api/places', params={'size': 50}).json()['items']]
    like()
    after = [i['contentid'] for i in client.get('/api/places', params={'size': 50}).json()['items']]
    assert before == after
