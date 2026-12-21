from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env를 환경변수로도 올린다 — LangChain · LangSmith는 환경변수에서 키를 읽는다
load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DB_URL: str
    ANTHROPIC_API_KEY: str
    POSTGRES_PASSWORD: str
    VOYAGE_API_KEY: str
    DATA_GO_KR_KEY: str = ''


settings = Settings()
