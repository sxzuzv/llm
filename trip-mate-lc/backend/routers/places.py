from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from deps import SessionDep, VoyageDep
from models import Place
from schemas import PlaceListOut, PlaceOut

router = APIRouter(prefix='/api/places', tags=['places'])


@router.get('', response_model=list[PlaceListOut])
def list_places(
    db: SessionDep,
    contenttypeid: str | None = None,
    q: str | None = None,
):
    stmt = select(Place).order_by(Place.contentid)
    if contenttypeid is not None:
        stmt = stmt.where(Place.contenttypeid == contenttypeid)
    if q is not None and q.strip():
        # 검색 — 이름(title)에 낱말이 들어간 장소만. %와 _는 글자 그대로 찾는다
        stmt = stmt.where(Place.title.contains(q.strip(), autoescape=True))
    return db.scalars(stmt).all()


@router.get('/similar', response_model=list[PlaceListOut])
def similar_places(
    q: str,
    voyage: VoyageDep,
    db: SessionDep,
):
    # q : 한적하게 산책하기 좋은곳, 오래된 건축물이 있는 장소
    # 한적하게 => [0.12367, 0.6527348, 0.142678124 ...]
    result = voyage.embed([q], model='voyage-4-lite', input_type='query')
    query_vector = result.embeddings[0]

    stmt = select(Place).order_by(Place.embedding.cosine_distance(query_vector)).limit(5)
    return db.scalars(stmt).all()


@router.get('/{contentid}', response_model=PlaceOut)
def get_place(contentid: str, db: SessionDep):
    place = db.get(Place, contentid)
    if place is None:
        raise HTTPException(status_code=404, detail='장소를 찾을 수 없습니다.')
    return place
