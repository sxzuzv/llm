from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from deps import SessionDep
from models import Favorite, Place
from schemas import PlaceListOut

router = APIRouter(prefix='/api/favorites', tags=['favorites'])


def check_place(db: Session, contentid: str):
    if db.get(Place, contentid) is None:
        raise HTTPException(status_code=404, detail='장소를 찾을 수 없습니다.')


@router.get('', response_model=list[PlaceListOut])
def list_favorites(db: SessionDep):
    """찜한 장소. 최근에 찜한 것이 먼저."""
    stmt = (
        select(Place)
        .join(Favorite, Favorite.contentid == Place.contentid)
        .order_by(Favorite.id.desc())
    )
    return db.scalars(stmt).all()


@router.put('/{contentid}', status_code=204)
def add_favorite(contentid: str, db: SessionDep):
    """찜하기. 이미 찜했으면 그대로 둔다."""
    check_place(db, contentid)
    already = db.scalar(select(Favorite.id).where(Favorite.contentid == contentid))
    if already is None:
        db.add(Favorite(contentid=contentid))
        try:
            db.commit()
        except IntegrityError:  # 동시에 같은 장소를 찜한 경우 — 이미 찜한 것이므로 그대로 둔다
            db.rollback()
    return Response(status_code=204)


@router.delete('/{contentid}', status_code=204)
def remove_favorite(contentid: str, db: SessionDep):
    """찜 취소. 찜하지 않은 장소여도 오류가 아니다."""
    check_place(db, contentid)
    favorite = db.scalar(select(Favorite).where(Favorite.contentid == contentid))
    if favorite is not None:
        db.delete(favorite)
        db.commit()
    return Response(status_code=204)
