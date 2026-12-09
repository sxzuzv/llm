from fastapi import APIRouter, HTTPException, Response
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from deps import SessionDep
from models import Place, Trip, TripPlace
from schemas import (
    PlaceListOut,
    TripDetailOut,
    TripIn,
    TripListOut,
    TripOut,
    TripPlaceIn,
    TripPlaceOut,
)

router = APIRouter(prefix='/api/trips', tags=['trips'])


def get_trip_or_404(db: Session, trip_id: int):
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise HTTPException(status_code=404, detail='일정을 찾을 수 없습니다.')
    return trip


def days_of(trip: Trip):
    return (trip.end_date - trip.start_date).days + 1


def place_rows(db: Session, trip_id: int, contentid: str | None = None):
    """장소 목록용 칸 + day. day 순, 같은 day는 넣은 순."""
    stmt = (
        select(Place, TripPlace.day)
        .join(TripPlace, TripPlace.contentid == Place.contentid)
        .where(TripPlace.trip_id == trip_id)
        .order_by(TripPlace.day, TripPlace.id)
    )
    if contentid is not None:
        stmt = stmt.where(Place.contentid == contentid)
    return [
        TripPlaceOut(**PlaceListOut.model_validate(place).model_dump(), day=day)
        for place, day in db.execute(stmt)
    ]


@router.get('', response_model=list[TripListOut])
def list_trips(db: SessionDep):
    stmt = (
        select(Trip, func.count(TripPlace.id))
        .outerjoin(TripPlace, TripPlace.trip_id == Trip.id)
        .group_by(Trip.id)
        .order_by(Trip.start_date, Trip.id)
    )
    return [
        TripListOut(**TripOut.model_validate(trip).model_dump(), place_count=count)
        for trip, count in db.execute(stmt)
    ]


@router.post('', response_model=TripOut, status_code=201)
def create_trip(body: TripIn, db: SessionDep):
    trip = Trip(**body.model_dump())
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip


@router.get('/{trip_id}', response_model=TripDetailOut)
def get_trip(trip_id: int, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)
    return TripDetailOut(
        **TripOut.model_validate(trip).model_dump(), places=place_rows(db, trip_id)
    )


@router.put('/{trip_id}', response_model=TripOut)
def update_trip(trip_id: int, body: TripIn, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)
    new_days = (body.end_date - body.start_date).days + 1
    max_day = db.scalar(select(func.max(TripPlace.day)).where(TripPlace.trip_id == trip_id))
    if max_day is not None and max_day > new_days:
        raise HTTPException(
            status_code=409,
            detail=f'{max_day}일차에 담긴 장소가 있어 기간을 {new_days}일로 줄일 수 없습니다.',
        )
    trip.title = body.title
    trip.start_date = body.start_date
    trip.end_date = body.end_date
    db.commit()
    db.refresh(trip)
    return trip


@router.delete('/{trip_id}', status_code=204)
def delete_trip(trip_id: int, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)
    db.delete(trip)  # trip_places는 DB의 ON DELETE CASCADE가 지운다
    db.commit()
    return Response(status_code=204)


@router.post('/{trip_id}/places', response_model=TripPlaceOut, status_code=201)
def add_place(trip_id: int, body: TripPlaceIn, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)
    if db.get(Place, body.contentid) is None:
        raise HTTPException(status_code=404, detail='장소를 찾을 수 없습니다.')
    if body.day > days_of(trip):
        raise HTTPException(
            status_code=422, detail=f'일차는 1 이상 {days_of(trip)} 이하여야 합니다.'
        )
    already = db.scalar(
        select(TripPlace.id).where(
            TripPlace.trip_id == trip_id, TripPlace.contentid == body.contentid
        )
    )
    if already is not None:
        raise HTTPException(status_code=409, detail='이미 일정에 담긴 장소입니다.')
    db.add(TripPlace(trip_id=trip_id, contentid=body.contentid, day=body.day))
    try:
        db.commit()
    except IntegrityError:  # 동시에 같은 장소를 넣은 경우의 마지막 방어선
        db.rollback()
        raise HTTPException(status_code=409, detail='이미 일정에 담긴 장소입니다.')
    return place_rows(db, trip_id, body.contentid)[0]


@router.delete('/{trip_id}/places/{contentid}', status_code=204)
def remove_place(trip_id: int, contentid: str, db: SessionDep):
    get_trip_or_404(db, trip_id)
    link = db.scalar(
        select(TripPlace).where(TripPlace.trip_id == trip_id, TripPlace.contentid == contentid)
    )
    if link is None:
        raise HTTPException(status_code=404, detail='일정에 담기지 않은 장소입니다.')
    db.delete(link)
    db.commit()
    return Response(status_code=204)
