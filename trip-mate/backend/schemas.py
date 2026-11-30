from pydantic import BaseModel, ConfigDict


class PlaceCard(BaseModel):
    """목록 카드에 필요한 컬럼만. overview 는 상세 페이지에서 쓸 때 추가한다."""

    model_config = ConfigDict(from_attributes=True)

    contentid: str
    contenttypeid: str
    title: str
    addr1: str
    firstimage: str
    cpyrhtDivCd: str


class PlaceList(BaseModel):
    total: int  # 검색 · 카테고리 조건을 적용한 뒤의 전체 개수
    page: int
    size: int
    items: list[PlaceCard]
