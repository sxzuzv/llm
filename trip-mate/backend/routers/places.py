from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from deps import get_db, VoyageDep
from models import Favorite, Place, Trip, TripPlace
from schemas import LikeResult, PlaceCard, PlaceDetail, PlaceList

router = APIRouter(prefix="/api/places", tags=["places"])

# contenttypeid 코드 ↔ 카테고리 이름 (CLAUDE.md 와 같다)
CATEGORIES = {
    "12": "관광지",
    "14": "문화시설",
    "15": "축제",
    "25": "여행코스",
    "28": "레포츠",
    "32": "숙박",
    "38": "쇼핑",
    "39": "음식점",
}


def like(column, keyword: str):
    """%, _ 를 와일드카드가 아니라 그냥 글자로 찾는다."""
    escaped = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return column.ilike(f"%{escaped}%", escape="\\")


def trip_names_of(db: Session, contentids: list[str]) -> dict[str, list[str]]:
    """장소마다 담긴 일정의 이름 목록. 일정을 먼저 만든 순서대로 준다."""
    names: dict[str, list[str]] = {}
    if not contentids:
        return names
    rows = db.execute(
        select(TripPlace.contentid, Trip.name)
        .join(Trip, Trip.id == TripPlace.trip_id)
        .where(TripPlace.contentid.in_(contentids))
        .order_by(Trip.created_at, Trip.id)
    ).all()
    for contentid, name in rows:
        names.setdefault(contentid, []).append(name)
    return names


def to_cards(db: Session, rows) -> list[PlaceCard]:
    """(장소, 찜 contentid) 쌍을 카드로 바꾼다. 찜 contentid 가 비어 있으면 찜 안 한 장소다."""
    trips = trip_names_of(db, [place.contentid for place, _ in rows])
    return [
        PlaceCard(
            contentid=place.contentid,
            contenttypeid=place.contenttypeid,
            title=place.title,
            addr1=place.addr1,
            firstimage=place.firstimage,
            cpyrhtDivCd=place.cpyrhtDivCd,
            liked=favorite_id is not None,
            like_count=0 if favorite_id is None else 1,  # 사용자가 한 명이라 0 또는 1
            trip_names=trips.get(place.contentid, []),
        )
        for place, favorite_id in rows
    ]


@router.get("", response_model=PlaceList)
def list_places(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=50),
    q: str | None = None,
    contenttypeid: str | None = None,
    db: Session = Depends(get_db),
):
    if contenttypeid is not None and contenttypeid not in CATEGORIES:
        raise HTTPException(422, "contenttypeid는 12, 14, 15, 25, 28, 32, 38, 39 중 하나여야 해요.")

    conditions = []
    if contenttypeid is not None:
        conditions.append(Place.contenttypeid == contenttypeid)

    # 띄어쓰기로 나눈 단어가 모두 맞아야 한다 (AND).
    # 단어 하나는 제목 · 주소에 들어 있거나, 카테고리 이름과 같으면 된다 (예: "음식점").
    for word in (q or "").split():
        codes = [code for code, name in CATEGORIES.items() if name == word]
        conditions.append(
            or_(
                like(Place.title, word),
                like(Place.addr1, word),
                Place.contenttypeid.in_(codes),
            )
        )

    total = db.scalar(select(func.count()).select_from(Place).where(*conditions))
    # 정렬을 고정해야 쪽을 넘길 때 같은 장소가 겹치거나 빠지지 않는다
    # favorites 에 행이 있으면 찜한 장소다 (없으면 Favorite.contentid 가 비어 있다)
    rows = db.execute(
        select(Place, Favorite.contentid)
        .outerjoin(Favorite, Favorite.contentid == Place.contentid)
        .where(*conditions)
        .order_by(Place.title, Place.contentid)
        .offset((page - 1) * size)
        .limit(size)
    ).all()
    items = to_cards(db, rows)
    return PlaceList(total=total, page=page, size=size, items=items)


@router.get('/similar', response_model=list[PlaceCard])
def similar_places(
    q: str,
    voyage: VoyageDep,
    db: Session = Depends(get_db),
):
    """검색어와 뜻이 비슷한 장소 5곳. 목록과 같은 카드 모양으로 준다."""
    # q : 한적하게 산책하기 좋은 곳, 오래된 건축물이 있는 장소
    # 한적하게 => [0.12367, 0.6527348, 0.142678124 ...]
    result = voyage.embed([q], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    rows = db.execute(
        select(Place, Favorite.contentid)
        .outerjoin(Favorite, Favorite.contentid == Place.contentid)
        .where(Place.embedding.is_not(None))
        .order_by(Place.embedding.cosine_distance(query_vector))
        .limit(5)
    ).all()
    return to_cards(db, rows)


@router.get("/{contentid}", response_model=PlaceDetail)
def get_place(contentid: str, db: Session = Depends(get_db)):
    """상세: 카드 값 + 설명(overview)."""
    place = db.get(Place, contentid)
    if place is None:
        raise HTTPException(404, "장소를 찾을 수 없어요.")

    liked = db.get(Favorite, contentid) is not None
    return PlaceDetail(
        contentid=place.contentid,
        contenttypeid=place.contenttypeid,
        title=place.title,
        addr1=place.addr1,
        firstimage=place.firstimage,
        cpyrhtDivCd=place.cpyrhtDivCd,
        liked=liked,
        like_count=1 if liked else 0,  # 사용자가 한 명이라 0 또는 1
        trip_names=trip_names_of(db, [contentid]).get(contentid, []),
        overview=place.overview,
    )


@router.post("/{contentid}/like", response_model=LikeResult)
def toggle_like(contentid: str, db: Session = Depends(get_db)):
    """찜(좋아요) 토글. 안 눌렀으면 누르고, 이미 눌렀으면 해제한다."""
    if db.get(Place, contentid) is None:
        raise HTTPException(404, "장소를 찾을 수 없어요.")

    favorite = db.get(Favorite, contentid)
    if favorite is None:
        db.add(Favorite(contentid=contentid))
        liked = True
    else:
        db.delete(favorite)
        liked = False
    db.commit()
    return LikeResult(liked=liked, like_count=1 if liked else 0)