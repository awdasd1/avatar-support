from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LiveKit Configuration
    livekit_api_key: str
    livekit_api_secret: str
    livekit_url: str

    # Anam.ai Configuration
    anam_api_key: str
    anam_persona_id: str = ""  # Use existing Persona ID (if set, overrides avatar/voice)
    anam_avatar_id: str = "30fa96d0-26c4-4e55-94a0-517025942e18"  # Default Cara avatar
    anam_voice_id: str = "6bfbe25a-979d-40f3-a92b-5394170af54b"  # Default voice

    # OpenAI Configuration
    openai_api_key: str

    # Server Configuration
    server_host: str = "0.0.0.0"
    server_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://localhost:8000"

    @property
    def cors_origins_list(self) -> list[str]:
        """Return CORS origins as a list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()


settings = get_settings()
