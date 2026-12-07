from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # backend/.env 에서 읽는다 (DB_URL 은 직접 만들어 둔다)
    DB_URL: str
    ANTHROPIC_API_KEY: str
    POSTGRES_PASSWORD: str
    VOYAGE_API_KEY: str

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()