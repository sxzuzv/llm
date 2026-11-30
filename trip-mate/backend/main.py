from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
