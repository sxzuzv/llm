from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from deps import get_db
from models import Place
from schemas import PlaceList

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

    stmt = select(Place)
    if contenttypeid is not None:
        stmt = stmt.where(Place.contenttypeid == contenttypeid)

    keyword = (q or "").strip()
    if keyword:
        # 키워드가 카테고리 이름과 같으면 그 카테고리 장소도 찾는다 (예: "음식점")
        codes = [code for code, name in CATEGORIES.items() if name == keyword]
        stmt = stmt.where(
            or_(
                like(Place.title, keyword),
                like(Place.addr1, keyword),
                Place.contenttypeid.in_(codes),
            )
        )

    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    # 정렬을 고정해야 쪽을 넘길 때 같은 장소가 겹치거나 빠지지 않는다
    items = db.scalars(
        stmt.order_by(Place.title, Place.contentid).offset((page - 1) * size).limit(size)
    ).all()
    return PlaceList(total=total, page=page, size=size, items=items)
