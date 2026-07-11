from functools import lru_cache
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    db_connection: str = "pgsql"
    db_host: str
    db_port: int = 5432
    db_database: str
    db_username: str
    db_password: str

    # Required hackathon setting — isolates team writes on the shared DB.
    table_prefix: str = ""

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"
    gemini_vision_model: str = "gemini-2.0-flash"
    # Key & model khusus endpoint tanya kopdes (AI); fallback ke gemini_api_key kalau kosong.
    gemini_api_key_rei: str = ""
    gemini_tanya_model: str = "gemini-3-flash-preview"

    # Supabase — DB tambahan milik tim (riwayat tanya AI, dsb.).
    # Isi dengan connection string dari dashboard Supabase (Connect → URI).
    supabase_db_url: str = ""

    verification_tolerance: float = 0.10
    min_confidence: float = 0.50

    allowed_origins: str = "http://localhost:3000,http://localhost:8080"
    max_audio_bytes: int = 10_485_760
    max_image_bytes: int = 5_242_880

    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 1440

    @property
    def database_url(self) -> str:
        user = quote_plus(self.db_username)
        password = quote_plus(self.db_password)
        if self.db_host.startswith("/") or "cloudsql" in self.db_host:
            return (
                f"postgresql+asyncpg://{user}:{password}@/{self.db_database}"
                f"?host={self.db_host}"
            )
        return (
            f"postgresql+asyncpg://{user}:{password}"
            f"@{self.db_host}:{self.db_port}/{self.db_database}"
        )

    @property
    def supabase_database_url(self) -> str:
        """Connection string Supabase dalam format asyncpg."""
        url = self.supabase_db_url.strip()
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
        elif url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql+asyncpg://", 1)
        return url

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
