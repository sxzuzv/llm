from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')

    DB_URL: str
    ANTHROPIC_API_KEY: str
    POSTGRES_PASSWORD: str
    VOYAGE_API_KEY: str
    DATA_GO_KR_KEY: str = ''

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()