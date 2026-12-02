from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from routers import places, trips, ask, chat, plan

app = FastAPI(title="trip-mate")

# 프론트(Vite) 주소만 허용한다
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# 서버 주소는 모두 /api/ 로 시작한다
@app.get("/api/health")
def health():
    return {"status": "ok"}


app.include_router(places.router)
app.include_router(trips.router)
app.include_router(ask.router)
app.include_router(chat.router)
app.include_router(plan.router)

# 요청 값이 틀리면 detail 을 한국어 문자열로 준다 (api.js 가 문자열로 읽는다)
FIELD_MESSAGES = {
    "page": "page는 1 이상의 정수여야 해요.",
    "size": "size는 1부터 50 사이의 정수여야 해요.",
}


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError):
    field = exc.errors()[0]["loc"][-1] if exc.errors() else None
    message = FIELD_MESSAGES.get(field, "요청 값이 올바르지 않아요.")
    return JSONResponse(status_code=422, content={"detail": message})
