from sqlalchemy import String, Text
from sqlalchemy.orm import Mapped, mapped_column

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
