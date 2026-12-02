from fastapi import APIRouter
from sqlalchemy import or_, select

from deps import SessionDep
from models import Place
from schemas import PlanIn, PlanOut


router = APIRouter(prefix="/api/plan", tags=["plan"])


# 데이터베이스에서 keyword 기반 검색
def search_places(db, keyword):
    condition = or_(
        Place.title.contains(keyword),
        Place.overview.contains(keyword)
    )
    places = db.scalars(select(Place).where(condition).limit(5))

    results = []
    for place in places:
        result = {
            'contentid': place.contentid,
            'title': place.title,
            'addr1': place.addr1
        }
        results.append(result)

    return results
    

@router.post("", response_model=PlanOut)
def plan(body: PlanIn, db: SessionDep):
    stops = []

    for place in search_places(db, body.request):
        stops.append({
            'time': '',
            'contentid': place['contentid'],
            'title': place['title'],
            'reason': '검색 결과'
        })

    return {'title': 'test', 'days': [{'day': 1, 'stops': stops}]}