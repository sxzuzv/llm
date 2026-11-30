# /api/places 계약 테스트 — spec/placelist.md 기준
# 실제 DB(시드한 638곳)를 읽기만 한다. 데이터를 만들지 않으므로 지울 것도 없다.
# 아직 /api/places 를 만들기 전이라면 이 파일은 실패하는 게 맞다.

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

FRONT = 'http://localhost:5173'
URL = '/api/places'

# 카드에 필요한 값만 내려준다 (overview · rating 은 없다). 찜은 liked · like_count, 담긴 일정 이름은 trip_names
ITEM_KEYS = {
    'contentid', 'contenttypeid', 'title', 'addr1', 'firstimage', 'cpyrhtDivCd',
    'liked', 'like_count', 'trip_names',
}

# places.json 을 센 값. 시드 파일이 바뀌면 같이 고친다
TOTAL = 638
TOTAL_음식점 = 214  # contenttypeid 39
NO_RESULT = 'zzzzqqqq'


def get(**params):
    return client.get(URL, params=params)


def ids(res):
    return [item['contentid'] for item in res.json()['items']]


# ---------- 목록 · 쪽 나누기 ----------


def test_기본_목록은_첫_쪽_10개():
    res = get()
    assert res.status_code == 200
    body = res.json()
    assert body['total'] == TOTAL
    assert body['page'] == 1
    assert body['size'] == 10
    assert len(body['items']) == 10


def test_쪽을_넘기면_겹치는_장소가_없다():
    first = ids(get(page=1, size=5))
    second = ids(get(page=2, size=5))
    assert len(first) == 5
    assert len(second) == 5
    assert set(first).isdisjoint(second)


def test_마지막_쪽은_나머지_8개():
    # 638 = 63 x 10 + 8
    res = get(page=64, size=10)
    assert res.status_code == 200
    assert len(res.json()['items']) == 8


def test_범위_밖_쪽은_빈_목록과_올바른_total():
    res = get(page=9999)
    assert res.status_code == 200
    body = res.json()
    assert body['items'] == []
    assert body['total'] == TOTAL


def test_같은_요청은_같은_순서로_답한다():
    assert ids(get(page=3, size=20)) == ids(get(page=3, size=20))


def test_모든_쪽을_이으면_638곳이_한_번씩_나온다():
    # 정렬이 고정되어 있어야 쪽을 넘길 때 빠지거나 겹치지 않는다
    seen = []
    for page in range(1, 14):  # size=50 -> 13쪽
        seen += ids(get(page=page, size=50))
    assert len(seen) == TOTAL
    assert len(set(seen)) == TOTAL


# ---------- 잘못된 값 ----------


def assert_한국어_detail(res):
    assert res.status_code == 422
    detail = res.json()['detail']
    assert isinstance(detail, str)  # api.js 가 문자열로 읽는다
    assert any('가' <= ch <= '힣' for ch in detail)  # 한국어 글자가 들어 있다


def test_page가_0이면_오류():
    assert_한국어_detail(get(page=0))


def test_size가_0이면_오류():
    assert_한국어_detail(get(size=0))


def test_size가_너무_크면_오류():
    assert_한국어_detail(get(size=1000))


def test_없는_카테고리_코드는_오류():
    assert_한국어_detail(get(contenttypeid=99))


# ---------- 카테고리 ----------


def test_카테고리로_거른다():
    res = get(contenttypeid=39, size=50)
    assert res.status_code == 200
    body = res.json()
    assert body['total'] == TOTAL_음식점
    assert all(item['contenttypeid'] == '39' for item in body['items'])


# ---------- 검색 ----------


def test_제목으로_검색한다():
    res = get(q='오글오글')
    assert res.status_code == 200
    assert '2744431' in ids(res)


def test_주소로_검색한다():
    res = get(q='산내면', size=50)
    body = res.json()
    assert body['total'] >= 1
    assert all('산내면' in item['addr1'] for item in body['items'])


def test_카테고리_이름으로_검색한다():
    res = get(q='음식점')
    assert res.status_code == 200
    assert res.json()['total'] == TOTAL_음식점


def test_검색과_카테고리를_함께_적용한다():
    res = get(q='경주', contenttypeid=12, size=50)
    assert res.status_code == 200
    items = res.json()['items']
    assert len(items) >= 1
    for item in items:
        assert item['contenttypeid'] == '12'
        assert '경주' in item['title'] or '경주' in item['addr1']


def test_검색_결과가_없으면_빈_목록():
    res = get(q=NO_RESULT)
    assert res.status_code == 200
    body = res.json()
    assert body['total'] == 0
    assert body['items'] == []


def test_퍼센트는_글자로_찾는다():
    # 와일드카드로 읽히면 전체(638)가 잡힌다
    res = get(q='%')
    assert res.status_code == 200
    assert res.json()['total'] < TOTAL


def test_밑줄도_글자로_찾는다():
    res = get(q='_')
    assert res.status_code == 200
    assert res.json()['total'] < TOTAL


def test_공백만_있는_키워드는_전체_보기와_같다():
    res = get(q='   ')
    assert res.status_code == 200
    assert res.json()['total'] == TOTAL


def test_키워드_앞뒤_공백은_무시한다():
    assert get(q='  오글오글  ').json()['total'] == get(q='오글오글').json()['total']


# ---------- 띄어쓰기 = 단어마다 모두 포함 (AND) ----------


def test_띄어쓴_단어는_모두_포함한_장소만_나온다():
    # 제목에 '오글오글', 제목 · 주소에 '캠핑장'이 있는 곳
    res = get(q='오글오글 캠핑장')
    assert '2744431' in ids(res)


def test_한_단어라도_맞지_않으면_결과가_없다():
    res = get(q=f'오글오글 {NO_RESULT}')
    assert res.status_code == 200
    assert res.json()['total'] == 0


def test_단어가_늘수록_결과는_줄거나_같다():
    one = get(q='경주').json()['total']
    both = get(q='경주 음식점').json()['total']
    assert 0 < both <= one
    assert both <= get(q='음식점').json()['total']


def test_카테고리_이름_단어는_그_카테고리로_찾는다():
    # '음식점'은 카테고리 이름이므로 코드 39 장소가 대상이다
    res = get(q='경주 음식점', size=50)
    items = res.json()['items']
    assert len(items) >= 1
    for item in items:
        assert '경주' in item['title'] or '경주' in item['addr1']


def test_단어_순서는_상관없다():
    assert get(q='경주 음식점').json()['total'] == get(q='음식점 경주').json()['total']


def test_단어_사이_공백이_여러_개여도_같다():
    assert get(q='경주    음식점').json()['total'] == get(q='경주 음식점').json()['total']


def test_띄어쓴_단어에서도_퍼센트는_글자로_찾는다():
    res = get(q='경주 %')
    assert res.status_code == 200
    assert res.json()['total'] < get(q='경주').json()['total']


# ---------- 응답 모양 · CORS ----------


def test_응답_모양():
    body = get().json()
    assert set(body) == {'total', 'page', 'size', 'items'}
    for item in body['items']:
        assert set(item) == ITEM_KEYS


def test_CORS는_프론트_주소를_허용():
    res = client.get(URL, headers={'Origin': FRONT})
    assert res.headers.get('access-control-allow-origin') == FRONT
