from typing import Annotated

import anthropic
from fastapi import Depends
from sqlalchemy.orm import Session
import voyageai

from config import settings
from database import SessionLocal


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

SessionDep = Annotated[Session, Depends(get_db)]


client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)

def get_client():
    return client

ClientDep = Annotated[anthropic.Anthropic, Depends(get_client)]


vo = voyageai.Client(api_key=settings.VOYAGE_API_KEY)

def get_voyage():
    return vo

VoyageDep = Annotated[voyageai.Client, Depends(get_voyage)]