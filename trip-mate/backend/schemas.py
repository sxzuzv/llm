from pydantic import BaseModel, ConfigDict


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
