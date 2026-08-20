from pydantic_settings import BaseSettings
from pydantic import field_validator

class Settings(BaseSettings):
    database_url: str
    google_api_key: str = ""

    openai_api_key: str = ""
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    tavily_api_key: str = ""
    jwt_secret_key: str = "change-me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440
    redis_url: str = "redis://localhost:6379/0"
    cookie_secure: bool = True  # set False in development (HTTP)

    class Config:
        env_file = ".env"

    @field_validator("database_url", mode="before")
    @classmethod
    def normalize_database_url(cls, v):
        v = (v or "").strip()
        if not v:
            raise ValueError("DATABASE_URL is not set")
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        return v

settings = Settings()