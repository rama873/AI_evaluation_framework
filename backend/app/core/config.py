"""
AEC Backend Configuration

Handles environment variables and application settings.
Uses pydantic-settings for validation and type safety.
"""

from pydantic_settings import BaseSettings
from functools import lru_cache
from typing import Optional, List


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    # ===== Database Settings =====
    database_url: str = "postgresql+asyncpg://user:password@localhost:5432/aec_db"
    
    # Alternative individual connection params (optional)
    postgres_host: Optional[str] = None
    postgres_port: Optional[int] = 6543
    postgres_user: Optional[str] = None
    postgres_password: Optional[str] = None
    postgres_db: Optional[str] = "postgres"
    
    # ===== Supabase Settings =====
    supabase_url: Optional[str] = None
    supabase_anon_key: Optional[str] = None
    supabase_service_key: Optional[str] = None
    
    # ===== Application Settings =====
    app_name: str = "AEC Backend"
    app_env: str = "development"
    debug: bool = True
    
    # ===== CORS Settings =====
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    
    # ===== File Upload Settings =====
    upload_dir: str = "./uploads"
    max_upload_size_mb: int = 50
    
    # ===== LLM Evaluation Settings =====
    groq_api_key: Optional[str] = None
    groq_model: str = "openai/gpt-oss-120b"
    
    @property
    def cors_origins_list(self) -> List[str]:
        """Parse comma-separated CORS origins into a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]
    
    @property
    def is_production(self) -> bool:
        """Check if running in production environment."""
        return self.app_env.lower() == "production"
    
    def get_database_url(self) -> str:
        """
        Get the database URL.
        Uses DATABASE_URL if set, otherwise constructs from individual params.
        """
        if self.database_url and "user:password@localhost" not in self.database_url:
            return self.database_url
        
        if all([self.postgres_host, self.postgres_user, self.postgres_password]):
            return (
                f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
                f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            )
        
        return self.database_url
    
    def get_sync_database_url(self) -> str:
        """Get synchronous database URL (for migrations)."""
        async_url = self.get_database_url()
        return async_url.replace("postgresql+asyncpg", "postgresql+psycopg2")
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses lru_cache to avoid reading .env file on every request.
    """
    return Settings()


# Export settings instance for easy import
settings = get_settings()
