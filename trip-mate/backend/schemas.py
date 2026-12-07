from datetime import date, datetime

from pydantic import BaseModel, ConfigDict
from typing import Literal


class PlaceCard(BaseModel):
    """목록 카드에 필요한 값만. overview 는 상세 페이지에서 쓸 때 추가한다."""

    model_config = ConfigDict(from_attributes=True)

    contentid: str
    contenttypeid: str
    title: str
    addr1: str
    firstimage: str
    cpyrhtDivCd: str
    liked: bool  # 내가 찜했는가 (사용자는 한 명)
    like_count: int  # 찜 횟수. 사용자가 한 명이라 0 또는 1이다
    trip_names: list[str]  # 이 장소가 담긴 내 일정의 이름들 (이름만). 없으면 빈 목록


class PlaceDetail(PlaceCard):
    """상세 화면: 카드 값 + 설명."""

    overview: str


class LikeResult(BaseModel):
    liked: bool
    like_count: int


class PlaceList(BaseModel):
    total: int  # 검색 · 카테고리 조건을 적용한 뒤의 전체 개수
    page: int
    size: int
    items: list[PlaceCard]


# ---------- 내 일정 ----------


class TripIn(BaseModel):
    name: str
    start_at: datetime
    end_at: datetime


class TripPlaceIn(BaseModel):
    contentid: str
    visit_date: date | None = None  # 비어 있으면 날짜 미정


class TripUpdate(TripIn):
    # 수정 후에도 일정에 남길 장소. 여기 없는 장소는 일정에서 삭제된다
    places: list[TripPlaceIn]


class AddPlace(BaseModel):
    contentid: str


class TripOut(BaseModel):
    id: int
    name: str
    start_at: datetime
    end_at: datetime
    created_at: datetime
    place_count: int


class TripPlaceOut(BaseModel):
    contentid: str
    title: str
    addr1: str
    firstimage: str
    cpyrhtDivCd: str
    overview: str
    visit_date: date | None


class TripDetail(TripOut):
    places: list[TripPlaceOut]


class AskIn(BaseModel):
    contentid: str
    question: str


class AskOut(BaseModel):
    answer: str


class ChatMessage(BaseModel):
    role: Literal['user', 'assistant']
    content: str


class ChatIn(BaseModel):
    messages: list[ChatMessage]


class PlanIn(BaseModel):
    request: str


class PlanStop(BaseModel):
    time: str
    title: str
    reason: str
    contentid: str


class PlanDay(BaseModel):
    day: int
    stops: list[PlanStop]


class PlanOut(BaseModel):
    title: str
    days: list[PlanDay]


class PlaceListOut(BaseModel):
    """목록용 — 긴 overview는 뺀다."""

    model_config = ConfigDict(from_attributes=True)

    contentid: str
    contenttypeid: str
    title: str
    addr1: str
    firstimage: str
    cpyrhtDivCd: str
    mapx: str
    mapy: str
    modifiedtime: str


class PlaceOut(PlaceListOut):
    """상세용 — 목록 칸에 overview를 더한다."""

    overview: str