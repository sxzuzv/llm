from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parent.parent  # korean-semantle/


class Settings(BaseSettings):
    """.env에서 설정을 읽는다."""

    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")

    ANTHROPIC_API_KEY: str = ""
    VOYAGE_API_KEY: str = ""


settings = Settings()
