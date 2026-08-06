from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Postgres — async URL for the API (asyncpg), sync URL for Celery workers (psycopg2)
    database_url: str = "postgresql+asyncpg://analysta:analysta@localhost:5432/analysta"
    database_url_sync: str = "postgresql+psycopg2://analysta:analysta@localhost:5432/analysta"

    # Redis, used as both the Celery broker and result backend
    redis_url: str = "redis://localhost:6379/0"

    # Auth
    jwt_secret: str = "change-me-to-a-long-random-secret"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24 * 7  # 7 days

    # Anthropic API — used server-side only, never exposed to the client
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5"

    # File storage — local disk for the prototype; swap for S3/GCS in production
    storage_dir: str = "./uploads"
    max_upload_mb: int = 25

    # Plan limits
    max_free_datasets: int = 3

    # CORS
    frontend_origin: str = "http://localhost:5173"


settings = Settings()
