import httpx
import pytest

from config import settings
from scripts import collect_area

# collect_area.py — 네트워크 · DB 없이 가짜 응답으로 확인한다
SECRET = 'SECRET-KEY-VALUE'


class FakeResponse:
    def __init__(self, data=None, status_code=200, text=''):
        self._data = data
        self.status_code = status_code
        self.text = text

    def json(self):
        if self._data is None:
            raise ValueError('JSON 아님')
        return self._data


def body(items):
    return {'response': {'header': {'resultCode': '0000'}, 'body': {'items': items}}}


@pytest.fixture(autouse=True)
def 키_바꾸기(monkeypatch):
    monkeypatch.setattr(settings, 'DATA_GO_KR_KEY', SECRET)
    monkeypatch.setattr(collect_area.time, 'sleep', lambda seconds: None)


def test_clean_text는_br을_줄바꿈으로_바꾼다():
    assert collect_area.clean_text(' 가<br>나<br />다 ') == '가\n나\n다'


def test_to_place는_장소_칸만_담고_없는_칸은_빈_문자열():
    place = collect_area.to_place({'contentid': '1', 'title': '가', 'overview': '소개<br>끝', 'extra': 'x'})
    assert list(place) == collect_area.PLACE_COLUMNS
    assert place['overview'] == '소개\n끝'
    assert place['firstimage'] == ''


def test_to_document는_이용_정보에_이름표를_붙이고_빈_값은_뺀다():
    common = {'contentid': '1', 'contenttypeid': '39', 'title': '맛집', 'overview': '소개'}
    intro = {'opentimefood': '10시~20시', 'restdatefood': '', 'parkingfood': '가능'}
    document = collect_area.to_document(common, intro)
    assert document['id'] == '1'
    assert document['text'] == '맛집\n소개\n영업시간: 10시~20시\n주차: 가능'


def test_to_document는_긴_제목을_100자로_자르고_모르는_분류도_견딘다():
    common = {'contentid': '1', 'contenttypeid': '99', 'title': '가' * 150, 'overview': ''}
    document = collect_area.to_document(common, {})
    assert len(document['title']) == 100


def test_call은_장소가_하나여도_목록으로_돌려준다(monkeypatch):
    monkeypatch.setattr(collect_area.httpx, 'get', lambda *a, **k: FakeResponse(body({'item': {'contentid': '1'}})))
    assert collect_area.call('x') == [{'contentid': '1'}]


def test_call은_결과가_없으면_빈_목록(monkeypatch):
    monkeypatch.setattr(collect_area.httpx, 'get', lambda *a, **k: FakeResponse(body('')))
    assert collect_area.call('x') == []


def test_call은_JSON이_아니거나_오류_코드면_이유를_담아_실패한다(monkeypatch):
    monkeypatch.setattr(collect_area.httpx, 'get', lambda *a, **k: FakeResponse(None, text='SERVICE KEY IS NOT REGISTERED'))
    with pytest.raises(RuntimeError, match='JSON이 아닌'):
        collect_area.call('x')

    monkeypatch.setattr(collect_area.httpx, 'get', lambda *a, **k: FakeResponse({'resultCode': '-4'}))
    with pytest.raises(RuntimeError, match='TourAPI 오류'):
        collect_area.call('x')

    monkeypatch.setattr(collect_area.httpx, 'get', lambda *a, **k: FakeResponse(status_code=500))
    with pytest.raises(RuntimeError, match='HTTP 500'):
        collect_area.call('x')


def test_call은_연결이_계속_실패해도_서비스_키를_글에_드러내지_않는다(monkeypatch):
    tries = []

    def broken(url, params, timeout):
        tries.append(1)
        # 실제 httpx 오류처럼 키가 든 주소를 글에 담는다
        raise httpx.ConnectError(f'{url}?serviceKey={params["serviceKey"]} 연결 실패')

    monkeypatch.setattr(collect_area.httpx, 'get', broken)
    with pytest.raises(RuntimeError) as error:
        collect_area.call('x')
    assert len(tries) == collect_area.RETRIES
    assert SECRET not in str(error.value)
    assert SECRET not in repr(error.value.__cause__)


def test_fetch_list는_100개씩_쪽을_넘기며_분류마다_받는다(monkeypatch):
    pages = {('12', 1): 100, ('12', 2): 3, ('39', 1): 2}
    asked = []

    def fake_call(operation, **params):
        key = (params['contentTypeId'], params['pageNo'])
        asked.append(key)
        return [{'contentid': f'{key}-{i}'} for i in range(pages[key])]

    monkeypatch.setattr(collect_area, 'call', fake_call)
    assert len(collect_area.fetch_list()) == 105
    assert asked == [('12', 1), ('12', 2), ('39', 1)]


def test_fetch_detail은_공통_정보가_없으면_None(monkeypatch):
    monkeypatch.setattr(collect_area, 'call', lambda operation, **params: [])
    assert collect_area.fetch_detail({'contentid': '1', 'contenttypeid': '12'}) is None
