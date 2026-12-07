from datetime import date, datetime

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import VECTOR

from database import Base


class Place(Base):
    """경주 TourAPI 장소. 컬럼 이름 · 값은 places.json(TourAPI)이 준 그대로다."""

    __tablename__ = "places"

    contentid: Mapped[str] = mapped_column(String(20), primary_key=True)
    contenttypeid: Mapped[str] = mapped_column(String(5))
    title: Mapped[str] = mapped_column(String(200))
    addr1: Mapped[str] = mapped_column(String(200))  # 비어 있을 수 있다
    firstimage: Mapped[str] = mapped_column(String(300))  # 비어 있을 수 있다
    cpyrhtDivCd: Mapped[str] = mapped_column(String(20))  # 사진 저작권 유형. 비어 있을 수 있다
    mapx: Mapped[str] = mapped_column(String(30))
    mapy: Mapped[str] = mapped_column(String(30))
    modifiedtime: Mapped[str] = mapped_column(String(20))
    overview: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(1024))


class Favorite(Base):
    """찜(좋아요). 사용자는 한 명뿐이라 장소 하나에 행이 최대 하나다. 행이 있으면 찜한 것이다."""

    __tablename__ = "favorites"

    contentid: Mapped[str] = mapped_column(
        String(20), ForeignKey("places.contentid", ondelete="CASCADE"), primary_key=True
    )


class Trip(Base):
    """내 일정. 사용자는 한 명이라 사용자 구분이 없다."""

    __tablename__ = "trips"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    start_at: Mapped[datetime]  # 시작 일시 (분 단위까지)
    end_at: Mapped[datetime]
    created_at: Mapped[datetime] = mapped_column(default=datetime.now)

    places: Mapped[list["TripPlace"]] = relationship(
        back_populates="trip", cascade="all, delete-orphan", order_by="TripPlace.id"
    )


class TripPlace(Base):
    """일정에 담긴 장소. visit_date 가 비어 있으면 '날짜 미정'이다."""

    __tablename__ = "trip_places"
    __table_args__ = (UniqueConstraint("trip_id", "contentid"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id", ondelete="CASCADE"))
    contentid: Mapped[str] = mapped_column(
        String(20), ForeignKey("places.contentid", ondelete="CASCADE")
    )
    visit_date: Mapped[date | None]

    trip: Mapped[Trip] = relationship(back_populates="places")
    place: Mapped[Place] = relationship()
