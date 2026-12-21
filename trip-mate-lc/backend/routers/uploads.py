import base64
import logging
import re
from io import BytesIO

from fastapi import APIRouter, HTTPException, UploadFile
from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import select

from ai.upload_graph import BookingInfo, graph, save_booking
from deps import SessionDep
from models import Booking, PdfChunk
from routers.trips import get_trip_or_404

logger = logging.getLogger(__name__)

router = APIRouter(prefix='/api/trips', tags=['uploads'])

MAX_BYTES = 10 * 1024 * 1024  # 파일 10MB
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 사진은 모델이 5MB까지만 받는다
MAX_PAGES = 50

# 010-1234-1234 · 01012341234 — 저장하기 전에 가린다
PHONE = re.compile(r'010-?\d{4}-?\d{4}')


def sniff_mime(data: bytes):
    """파일 첫 바이트로 종류를 안다. 보낸 쪽이 말한 content_type은 믿지 않는다."""
    if data.startswith(b'%PDF'):
        return 'application/pdf'
    if data.startswith(b'\xff\xd8\xff'):
        return 'image/jpeg'
    if data.startswith(b'\x89PNG\r\n\x1a\n'):
        return 'image/png'
    if data.startswith((b'GIF87a', b'GIF89a')):
        return 'image/gif'
    if data[:4] == b'RIFF' and data[8:12] == b'WEBP':
        return 'image/webp'
    return None


def read_pages(data: bytes):
    """PDF의 쪽마다 글을 뽑는다. 글이 없는 쪽은 빈 글자."""
    try:
        reader = PdfReader(BytesIO(data))
        if reader.is_encrypted:
            raise HTTPException(status_code=422, detail='암호가 걸린 PDF는 읽을 수 없습니다.')
        if len(reader.pages) == 0:
            raise HTTPException(status_code=422, detail='쪽이 없는 PDF입니다.')
        if len(reader.pages) > MAX_PAGES:
            raise HTTPException(status_code=422, detail=f'{MAX_PAGES}쪽 이하의 PDF만 올릴 수 있습니다.')

        pages = []
        for page in reader.pages:
            try:
                text = page.extract_text() or ''
            except Exception:  # 글자를 못 읽는 쪽은 글이 없는 쪽으로 본다
                text = ''
            pages.append(PHONE.sub('010-****-****', text))
        return pages
    except PyPdfError:
        raise HTTPException(status_code=422, detail='읽을 수 없는 PDF입니다. 파일이 깨졌을 수 있습니다.')


# 서류를 읽는 동안 모델을 기다리므로 async가 아닌 일반 함수로 둔다(서버가 멈추지 않게)
@router.post('/{trip_id}/uploads')
def upload(trip_id: int, file: UploadFile, db: SessionDep):
    trip = get_trip_or_404(db, trip_id)

    data = file.file.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail='파일이 너무 큽니다. 10MB 이하로 올려 주세요.')
    if not data:
        raise HTTPException(status_code=422, detail='빈 파일입니다.')

    mime_type = sniff_mime(data)
    if mime_type is None:
        raise HTTPException(status_code=422, detail='PDF 또는 사진(JPG · PNG · WEBP · GIF)만 올릴 수 있습니다.')
    if mime_type != 'application/pdf' and len(data) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail='사진이 너무 큽니다. 5MB 이하로 올려 주세요.')

    pages = read_pages(data) if mime_type == 'application/pdf' else ['']
    file_name = (file.filename or '여행 서류').replace('\\', '/').split('/')[-1][:200]

    try:
        result = graph.invoke({
            'trip_id': trip_id,
            'file_name': file_name,
            'pages': pages,
            'data': base64.b64encode(data).decode(),
            'mime_type': mime_type,
            'trip_start': str(trip.start_date),
            'trip_end': str(trip.end_date),
        })
    except Exception:
        # 모델 · 임베딩 서비스 오류, 모델이 형식에 맞지 않는 답을 준 경우 등
        logger.exception('여행 서류 처리 실패: trip=%s file=%s', trip_id, file_name)
        raise HTTPException(status_code=502, detail='서류를 읽는 중 문제가 생겼습니다. 잠시 후 다시 시도해 주세요.')

    return {
        'kind': result['kind'],
        'file_name': file_name,
        'pages': len(pages),
        'chunks': result.get('chunk_count', 0),
        'booking': result.get('booking'),
        'in_trip': result.get('in_trip'),
    }


@router.get('/{trip_id}/uploads')
def list_uploads(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    stmt = select(PdfChunk.file_name).where(PdfChunk.trip_id == trip_id).distinct().order_by(PdfChunk.file_name)
    return [{'file_name': name} for name in db.scalars(stmt).all()]


# 여행 기간과 날짜가 달라 저장하지 않았던 예약을, 사용자가 확인한 뒤 그대로 넣는다
@router.post('/{trip_id}/bookings')
def confirm_booking(trip_id: int, body: BookingInfo, db: SessionDep):
    get_trip_or_404(db, trip_id)
    created = save_booking(trip_id, body.model_dump())
    return {'saved': created}


@router.get('/{trip_id}/bookings')
def list_bookings(trip_id: int, db: SessionDep):
    get_trip_or_404(db, trip_id)
    stmt = select(Booking).where(Booking.trip_id == trip_id).order_by(Booking.start, Booking.id)
    return [
        {'kind': b.kind, 'title': b.title, 'start': b.start, 'end': b.end, 'location': b.location}
        for b in db.scalars(stmt).all()
    ]
