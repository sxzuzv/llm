from sqlalchemy import ForeignKey, String, Text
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


class Favorite(Base):
    """찜(좋아요). 사용자는 한 명뿐이라 장소 하나에 행이 최대 하나다. 행이 있으면 찜한 것이다."""

    __tablename__ = "favorites"

    contentid: Mapped[str] = mapped_column(
        String(20), ForeignKey("places.contentid", ondelete="CASCADE"), primary_key=True
    )
