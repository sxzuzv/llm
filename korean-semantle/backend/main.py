from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

import game
from routers import game as game_router
from routers import give_up as give_up_router
from routers import guess as guess_router
from routers import hint as hint_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    game.start_new_game()  # 서버를 켜면 게임 하나를 시작해 둔다
    yield


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(game_router.router)
app.include_router(guess_router.router)
app.include_router(hint_router.router)
app.include_router(give_up_router.router)
