from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from deps import get_db
from models import Place, Trip, TripPlace
from schemas import AddPlace, TripDetail, TripIn, TripOut, TripPlaceOut, TripUpdate

router = APIRouter(prefix="/api/trips", tags=["trips"])

MAX_DAYS = 366  # 캘린더가 너무 길어지지 않게
MINUTES = (0, 10, 20, 30, 40, 50)  # 시각의 분은 10분 단위로만 정한다


def not_found() -> HTTPException:
    return HTTPException(404, "일정을 찾을 수 없어요.")


def clean(body: TripIn) -> tuple[str, datetime, datetime]:
    """이름 · 기간 규칙을 확인하고 정리한 값을 돌려준다."""
    name = body.name.strip()
    if not name:
        raise HTTPException(422, "일정 이름을 입력해 주세요.")
    if len(name) > 100:
        raise HTTPException(422, "일정 이름은 100자 이하로 입력해 주세요.")
    # 시간대 정보가 붙어 와도 그냥 입력한 시각으로 다룬다
    start = body.start_at.replace(tzinfo=None)
    end = body.end_at.replace(tzinfo=None)
    if start.minute not in MINUTES or end.minute not in MINUTES:
        raise HTTPException(422, "시간은 10분 단위(00분~50분)로 정해 주세요.")
    if end < start:
        raise HTTPException(422, "종료 일시는 시작 일시보다 빠를 수 없어요.")
    if (end.date() - start.date()).days >= MAX_DAYS:
        raise HTTPException(422, "일정 기간은 최대 1년까지 정할 수 있어요.")
    return name, start, end


def trip_out(trip: Trip) -> TripOut:
    return TripOut(
        id=trip.id,
        name=trip.name,
        start_at=trip.start_at,
        end_at=trip.end_at,
        created_at=trip.created_at,
        place_count=len(trip.places),
    )


def place_out(tp: TripPlace) -> TripPlaceOut:
    place = tp.place
    return TripPlaceOut(
        contentid=place.contentid,
        title=place.title,
        addr1=place.addr1,
        firstimage=place.firstimage,
        cpyrhtDivCd=place.cpyrhtDivCd,
        overview=place.overview,
        visit_date=tp.visit_date,
    )


def trip_detail(trip: Trip) -> TripDetail:
    return TripDetail(**trip_out(trip).model_dump(), places=[place_out(tp) for tp in trip.places])


@router.get("", response_model=list[TripOut])
def list_trips(db: Session = Depends(get_db)):
    trips = db.scalars(select(Trip).order_by(Trip.created_at.desc(), Trip.id.desc())).all()
    return [trip_out(t) for t in trips]


@router.post("", response_model=TripOut, status_code=201)
def create_trip(body: TripIn, db: Session = Depends(get_db)):
    name, start, end = clean(body)
    trip = Trip(name=name, start_at=start, end_at=end)
    db.add(trip)
    db.commit()
    db.refresh(trip)
    return trip_out(trip)


@router.get("/{trip_id}", response_model=TripDetail)
def get_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise not_found()
    return trip_detail(trip)


@router.put("/{trip_id}", response_model=TripDetail)
def update_trip(trip_id: int, body: TripUpdate, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise not_found()
    name, start, end = clean(body)

    current = {tp.contentid: tp for tp in trip.places}
    wanted = {}
    for item in body.places:
        if item.contentid not in current or item.contentid in wanted:
            raise HTTPException(422, "이 일정에 담기지 않은 장소가 들어 있어요.")
        wanted[item.contentid] = item.visit_date

    # 날짜가 정해진 장소는 새 기간 안에 있어야 한다 (시각이 아니라 '날짜'로 본다)
    outside = [
        current[cid].place.title
        for cid, day in wanted.items()
        if day is not None and not (start.date() <= day <= end.date())
    ]
    if outside:
        raise HTTPException(
            422, f"기간 밖 날짜가 정해진 장소가 있어요: {', '.join(outside)}. 날짜를 먼저 정리해 주세요."
        )

    trip.name, trip.start_at, trip.end_at = name, start, end
    for cid, tp in current.items():
        if cid in wanted:
            tp.visit_date = wanted[cid]
        else:
            trip.places.remove(tp)  # 수정에서 빠진 장소는 일정에서 삭제
    db.commit()
    db.refresh(trip)
    return trip_detail(trip)


@router.delete("/{trip_id}", status_code=204)
def delete_trip(trip_id: int, db: Session = Depends(get_db)):
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise not_found()
    db.delete(trip)
    db.commit()
    return Response(status_code=204)


@router.post("/{trip_id}/places", response_model=TripPlaceOut, status_code=201)
def add_place(trip_id: int, body: AddPlace, db: Session = Depends(get_db)):
    """장소를 일정에 담는다. 날짜는 정하지 않는다(날짜 미정). 날짜는 일정 수정에서 정한다."""
    trip = db.get(Trip, trip_id)
    if trip is None:
        raise not_found()
    if db.get(Place, body.contentid) is None:
        raise HTTPException(404, "장소를 찾을 수 없어요.")
    if any(tp.contentid == body.contentid for tp in trip.places):
        raise HTTPException(409, "이미 이 일정에 담긴 장소예요.")

    tp = TripPlace(trip_id=trip.id, contentid=body.contentid)
    db.add(tp)
    db.commit()
    db.refresh(tp)
    return place_out(tp)
