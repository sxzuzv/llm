from pydantic import BaseModel


class GuessRequest(BaseModel):
    word: str


class Guess(BaseModel):
    word: str
    similarity: float
    rank: int
    in_list: bool
    correct: bool


class NewGameResponse(BaseModel):
    total: int


class HintResponse(BaseModel):
    hint: str


class GiveUpResponse(BaseModel):
    answer: str
