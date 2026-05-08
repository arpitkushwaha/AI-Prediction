from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+asyncpg://postgres:password@localhost:5432/ai_prediction"
    REDIS_URL: str = "redis://localhost:6379"

    NEWS_API_KEY: str = ""
    GITHUB_TOKEN: str = ""
    GROQ_API_KEY: str = ""

    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    class Config:
        env_file = ".env"


settings = Settings()
