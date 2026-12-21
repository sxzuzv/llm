from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers import favorites, places, trips, chat, uploads

app = FastAPI(title='trip-mate')

app.add_middleware(
    CORSMiddleware,
    allow_origins=['http://localhost:5173'],
    allow_methods=['*'],
    allow_headers=['*'],
)
app.include_router(places.router)
app.include_router(trips.router)
app.include_router(favorites.router)
app.include_router(chat.router)
app.include_router(uploads.router)


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError):
    """pydantic 영어 오류 목록 대신 한국어 문장 한 줄을 돌려준다."""
    err = exc.errors()[0]
    if err['type'] == 'value_error':
        message = str(err['ctx']['error'])
    else:
        message = '입력값이 올바르지 않습니다.'
    return JSONResponse(status_code=422, content={'detail': message})


@app.get('/api/health')
def health():
    return {'status': 'ok'}
