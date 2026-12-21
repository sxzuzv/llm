from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import text

from ai import upload_graph
from ai.upload_graph import BookingInfo
from database import SessionLocal
from main import app
from routers import uploads

# 여행 서류 올리기 — 모델 · 임베딩은 가짜로 바꿔 네트워크 없이 확인한다
client = TestClient(app)

PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 20
TRIP = {'title': '서류 테스트', 'start_date': '2030-03-01', 'end_date': '2030-03-02'}


def make_pdf(*page_texts):
    """글이 든 PDF를 손으로 만든다(영문). 글이 없는 쪽은 빈 글자로."""
    objects = ['<< /Type /Catalog /Pages 2 0 R >>']
    kids = ' '.join(f'{3 + 2 * i} 0 R' for i in range(len(page_texts)))
    objects.append(f'<< /Type /Pages /Kids [{kids}] /Count {len(page_texts)} >>')
    font_id = 3 + 2 * len(page_texts)
    for i, page_text in enumerate(page_texts):
        content_id = 4 + 2 * i
        objects.append(
            f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Contents {content_id} 0 R '
            f'/Resources << /Font << /F1 {font_id} 0 R >> >> >>'
        )
        stream = f'BT /F1 12 Tf 40 700 Td ({page_text}) Tj ET' if page_text else ''
        objects.append(f'<< /Length {len(stream)} >>\nstream\n{stream}\nendstream')
    objects.append('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>')

    out = b'%PDF-1.4\n'
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f'{number} 0 obj\n{body}\nendobj\n'.encode()
    xref = len(out)
    out += f'xref\n0 {len(objects) + 1}\n0000000000 65535 f \n'.encode()
    for offset in offsets:
        out += f'{offset:010d} 00000 n \n'.encode()
    out += f'trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode()
    return out


def blank_pdf():
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    from io import BytesIO
    buffer = BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


class FakeClassifier:
    def __init__(self, kind='안내 문서', error=None):
        self.kind = kind
        self.error = error
        self.calls = []

    def invoke(self, arg):
        self.calls.append(arg)
        if self.error:
            raise self.error
        return SimpleNamespace(kind=self.kind)


class FakeExtractor:
    def __init__(self, start='2030-03-01 09:30'):
        self.booking = BookingInfo(kind='기차', title='KTX 168', start=start, end='2030-03-01 11:40', location='서울역')
        self.calls = []

    def invoke(self, arg):
        self.calls.append(arg)
        return self.booking


class FakeStore:
    def __init__(self):
        self.added = []

    def add_documents(self, chunks, ids):
        self.added.append((chunks, ids))


@pytest.fixture
def 가짜(monkeypatch):
    fakes = SimpleNamespace(classifier=FakeClassifier(), extractor=FakeExtractor(), store=FakeStore())
    monkeypatch.setattr(upload_graph, 'classifier', fakes.classifier)
    monkeypatch.setattr(upload_graph, 'extractor', fakes.extractor)
    monkeypatch.setattr(upload_graph, 'pdf_store', fakes.store)
    return fakes


@pytest.fixture(autouse=True)
def 만든_일정_지우기():
    # bookings · pdf_chunks는 일정이 지워질 때 CASCADE로 함께 지워진다
    with SessionLocal() as db:
        before = set(db.scalars(text('SELECT id FROM trips')))
    yield
    with SessionLocal() as db:
        for trip_id in set(db.scalars(text('SELECT id FROM trips'))) - before:
            db.execute(text('DELETE FROM trips WHERE id = :i'), {'i': trip_id})
        db.commit()


@pytest.fixture
def trip_id():
    return client.post('/api/trips', json=TRIP).json()['id']


def 올리기(trip_id, data, name='서류.pdf'):
    return client.post(f'/api/trips/{trip_id}/uploads', files={'file': (name, data, 'application/octet-stream')})


# ---------- 거절 ----------

def test_없는_일정에_올리면_404():
    assert 올리기(999999, make_pdf('hi')).status_code == 404
    assert client.get('/api/trips/999999/uploads').status_code == 404
    assert client.get('/api/trips/999999/bookings').status_code == 404


def test_PDF나_사진이_아니면_422(trip_id):
    res = 올리기(trip_id, '그냥 글'.encode(), 'a.txt')
    assert res.status_code == 422
    assert '만 올릴 수' in res.json()['detail']


def test_빈_파일은_422(trip_id):
    assert 올리기(trip_id, b'').status_code == 422


def test_깨진_PDF는_422(trip_id, 가짜):
    res = 올리기(trip_id, b'%PDF-1.4 this is not a pdf')
    assert res.status_code == 422
    assert 'PDF' in res.json()['detail']
    assert 가짜.classifier.calls == []  # 모델은 부르지도 않는다


def test_너무_큰_파일은_413(trip_id, monkeypatch):
    monkeypatch.setattr(uploads, 'MAX_BYTES', 50)
    assert 올리기(trip_id, make_pdf('hi')).status_code == 413


def test_사진은_5MB까지(trip_id, monkeypatch):
    monkeypatch.setattr(uploads, 'MAX_IMAGE_BYTES', 10)
    assert 올리기(trip_id, PNG, 'a.png').status_code == 413


def test_서류를_읽다_모델이_실패하면_502(trip_id, 가짜):
    가짜.classifier.error = RuntimeError('모델 오류')
    res = 올리기(trip_id, make_pdf('Check-in 3pm'))
    assert res.status_code == 502
    assert '문제가 생겼습니다' in res.json()['detail']


# ---------- 안내 문서 ----------

def test_안내_문서는_쪼개_저장한다(trip_id, 가짜):
    가짜.classifier.kind = '안내 문서'
    res = 올리기(trip_id, make_pdf('Check-in 3pm', 'Parking is free'), 'guide.pdf')
    assert res.status_code == 200
    body = res.json()
    assert (body['kind'], body['pages'], body['chunks'], body['booking']) == ('안내 문서', 2, 2, None)

    chunks, ids = 가짜.store.added[0]
    assert [c.metadata['page'] for c in chunks] == [1, 2]
    assert all(c.metadata['trip_id'] == trip_id and c.metadata['file_name'] == 'guide.pdf' for c in chunks)
    assert len(set(ids)) == 2


def test_파일_이름이_아주_길어도_조각_id는_100자_안(trip_id, 가짜):
    올리기(trip_id, make_pdf('Check-in 3pm'), '가' * 190 + '.pdf')
    ids = 가짜.store.added[0][1]
    assert all(len(i) <= 100 for i in ids)


def test_전화번호는_가려서_저장한다(trip_id, 가짜):
    올리기(trip_id, make_pdf('Call 010-1234-5678 or 01011112222'))
    saved = 가짜.store.added[0][0][0].page_content
    assert '010-****-****' in saved
    assert '1234' not in saved and '1111' not in saved


def test_같은_파일을_다시_올리면_예전_조각은_지운다(trip_id, 가짜):
    with SessionLocal() as db:
        for number in (1, 2):
            db.execute(text(
                "INSERT INTO pdf_chunks (id, trip_id, file_name, page, text) VALUES (:id, :t, 'guide.pdf', 1, '예전 글')"
            ), {'id': f'old-{trip_id}-{number}', 't': trip_id})
        db.commit()

    올리기(trip_id, make_pdf('New text'), 'guide.pdf')
    with SessionLocal() as db:
        left = db.scalar(text('SELECT count(*) FROM pdf_chunks WHERE trip_id = :t'), {'t': trip_id})
    assert left == 0  # 저장소는 가짜라 새 조각은 안 들어갔고, 예전 조각만 지워졌다


def test_안내_문서_목록(trip_id):
    with SessionLocal() as db:
        db.execute(text(
            "INSERT INTO pdf_chunks (id, trip_id, file_name, page, text) VALUES (:a, :t, 'b.pdf', 1, 'x'), (:b, :t, 'b.pdf', 2, 'y'), (:c, :t, 'a.pdf', 1, 'z')"
        ), {'a': f'{trip_id}-1', 'b': f'{trip_id}-2', 'c': f'{trip_id}-3', 't': trip_id})
        db.commit()
    assert client.get(f'/api/trips/{trip_id}/uploads').json() == [{'file_name': 'a.pdf'}, {'file_name': 'b.pdf'}]


# ---------- 예약 확인서 ----------

def test_여행_기간_안의_예약은_저장한다(trip_id, 가짜):
    가짜.classifier.kind = '예약 확인서'
    body = 올리기(trip_id, make_pdf('KTX 168 2030-03-01')).json()
    assert body['kind'] == '예약 확인서' and body['in_trip'] is True
    assert body['booking']['title'] == 'KTX 168'
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 1


def test_같은_예약을_두_번_올려도_한_번만_저장한다(trip_id, 가짜):
    가짜.classifier.kind = '예약 확인서'
    올리기(trip_id, make_pdf('KTX 168'))
    올리기(trip_id, make_pdf('KTX 168'))
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 1


def test_모델이_이름을_다르게_읽어도_같은_예약이면_한_번만_저장한다(trip_id, 가짜):
    가짜.classifier.kind = '예약 확인서'
    올리기(trip_id, make_pdf('KTX 168'))
    가짜.extractor.booking = BookingInfo(kind='기차', title='KTX 168 신경주 → 서울', start='2030-03-01 09:30', end='', location='')
    올리기(trip_id, make_pdf('KTX 168'))
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 1

    # 시작 시각이 다르면 다른 예약
    가짜.extractor.booking = BookingInfo(kind='기차', title='KTX 168', start='2030-03-02 09:30', end='', location='')
    올리기(trip_id, make_pdf('KTX 168'))
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 2


def test_여행_기간_밖의_예약은_저장하지_않고_알린다(trip_id, 가짜):
    가짜.classifier.kind = '예약 확인서'
    가짜.extractor.booking = FakeExtractor(start='2030-04-10 09:30').booking
    body = 올리기(trip_id, make_pdf('KTX 168')).json()
    assert body['in_trip'] is False
    assert client.get(f'/api/trips/{trip_id}/bookings').json() == []

    # 사용자가 "그래도 넣기"를 누르면 그대로 저장된다
    assert client.post(f'/api/trips/{trip_id}/bookings', json=body['booking']).json() == {'saved': True}
    assert client.post(f'/api/trips/{trip_id}/bookings', json=body['booking']).json() == {'saved': False}
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 1


def test_예약_목록은_시작_일시_순(trip_id):
    for title, start in [('나중', '2030-03-02 10:00'), ('먼저', '2030-03-01 08:00')]:
        client.post(f'/api/trips/{trip_id}/bookings', json={'kind': '숙소', 'title': title, 'start': start, 'end': '', 'location': ''})
    assert [b['title'] for b in client.get(f'/api/trips/{trip_id}/bookings').json()] == ['먼저', '나중']


def test_예약_형식이_틀리면_422(trip_id):
    ok = {'kind': '기차', 'title': 'KTX', 'start': '2030-03-01 09:30', 'end': '', 'location': ''}
    assert client.post(f'/api/trips/{trip_id}/bookings', json=ok).status_code == 200
    for bad in ({'kind': '비행기'}, {'start': '내일 아침'}, {'start': '2030-03-01'}, {'end': '모레'}, {'title': ''}):
        assert client.post(f'/api/trips/{trip_id}/bookings', json={**ok, **bad}).status_code == 422


def test_관련_없는_서류는_아무것도_저장하지_않는다(trip_id, 가짜):
    가짜.classifier.kind = '관련 없음'
    body = 올리기(trip_id, make_pdf('Receipt')).json()
    assert (body['kind'], body['chunks'], body['booking'], body['in_trip']) == ('관련 없음', 0, None, None)
    assert 가짜.store.added == [] and 가짜.extractor.calls == []


# ---------- 글이 없는 파일(스캔 · 사진) ----------

def test_글이_없는_PDF는_모델이_직접_보고_종류를_가린다(trip_id, 가짜):
    가짜.classifier.kind = '관련 없음'
    body = 올리기(trip_id, blank_pdf()).json()
    assert body['kind'] == '관련 없음'
    # 글이 아니라 파일이 함께 간다
    message = 가짜.classifier.calls[0][0]
    assert message['content'][1] == {'type': 'file', 'base64': message['content'][1]['base64'], 'mime_type': 'application/pdf'}


def test_스캔한_안내_문서는_저장하지_못했다고_알린다(trip_id, 가짜):
    가짜.classifier.kind = '안내 문서'
    body = 올리기(trip_id, blank_pdf()).json()
    assert (body['kind'], body['chunks']) == ('글 없음', 0)
    assert 가짜.store.added == []


def test_사진은_실제_종류로_모델에_보낸다(trip_id, 가짜):
    가짜.classifier.kind = '예약 확인서'
    body = 올리기(trip_id, PNG, 'ticket.png').json()
    assert body['kind'] == '예약 확인서' and body['in_trip'] is True
    block = 가짜.classifier.calls[0][0]['content'][1]
    assert block['type'] == 'image' and block['mime_type'] == 'image/png'  # jpeg로 고정하지 않는다
    assert len(client.get(f'/api/trips/{trip_id}/bookings').json()) == 1
