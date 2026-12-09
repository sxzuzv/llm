from typing import Annotated

from fastapi import Depends
from sqlalchemy.orm import Session
import voyageai

from config import settings
from database import SessionLocal


def get_db():
    with SessionLocal() as db:
        yield db

SessionDep = Annotated[Session, Depends(get_db)]


vo = voyageai.Client(api_key=settings.VOYAGE_API_KEY)

def get_voyage():
    return vo

VoyageDep = Annotated[voyageai.Client, Depends(get_voyage)]
