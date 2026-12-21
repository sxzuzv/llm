from datetime import date

from sqlalchemy import CheckConstraint, Date, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import VECTOR

from database import Base


class Place(Base):
    """경주 TourAPI 장소. 컬럼 이름 · 값은 places.json 그대로(모두 문자열)."""

    __tablename__ = 'places'

    contentid: Mapped[str] = mapped_column(String(20), primary_key=True)
    contenttypeid: Mapped[str] = mapped_column(String(4), index=True)
    title: Mapped[str] = mapped_column(String(200))
    addr1: Mapped[str] = mapped_column(String(300))
    firstimage: Mapped[str] = mapped_column(String(500))
    cpyrhtDivCd: Mapped[str] = mapped_column(String(20))
    mapx: Mapped[str] = mapped_column(String(30))
    mapy: Mapped[str] = mapped_column(String(30))
    modifiedtime: Mapped[str] = mapped_column(String(14))
    overview: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(1024))


class Trip(Base):
    """여행 일정. 로그인이 없으므로 모든 방문자에게 같은 일정이 보인다."""

    __tablename__ = 'trips'
    __table_args__ = (CheckConstraint('end_date >= start_date', name='ck_trips_end_after_start'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(100))
    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date)


class TripPlace(Base):
    """일정에 담긴 장소. id가 넣은 순서다."""

    __tablename__ = 'trip_places'
    __table_args__ = (
        UniqueConstraint('trip_id', 'contentid', name='uq_trip_places_trip_contentid'),
        CheckConstraint('day >= 1', name='ck_trip_places_day_positive'),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey('trips.id', ondelete='CASCADE'))
    contentid: Mapped[str] = mapped_column(ForeignKey('places.contentid'))
    day: Mapped[int]


class Favorite(Base):
    """찜한 장소. 로그인이 없으므로 모든 방문자에게 같은 찜이 보인다. id가 클수록 최근에 찜한 것이다."""

    __tablename__ = 'favorites'

    id: Mapped[int] = mapped_column(primary_key=True)
    contentid: Mapped[str] = mapped_column(ForeignKey('places.contentid'), unique=True)


class Document(Base):
    """검색할 때 근거로 쓸 글"""

    __tablename__ = 'documents'

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    source: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(100))
    text: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(1024))


class PdfChunk(Base):
    """일정에 올린 안내 문서(PDF)를 쪼갠 조각. 일정이 지워지면 함께 지워진다."""

    __tablename__ = 'pdf_chunks'

    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey('trips.id', ondelete='CASCADE'))
    file_name: Mapped[str]
    page: Mapped[int]
    text: Mapped[str]
    embedding: Mapped[list[float] | None] = mapped_column(VECTOR(1024))


class Booking(Base):
    """일정에 올린 예약 확인서에서 뽑은 예약(기차 · 숙소 · 입장권). start · end는 'YYYY-MM-DD HH:MM' 글자."""

    __tablename__ = 'bookings'

    id: Mapped[int] = mapped_column(primary_key=True)
    trip_id: Mapped[int] = mapped_column(ForeignKey('trips.id', ondelete='CASCADE'))
    kind: Mapped[str]
    title: Mapped[str]
    start: Mapped[str]
    end: Mapped[str]
    location: Mapped[str]
