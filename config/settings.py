from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # LiveKit Configuration
    livekit_api_key: str = ""
    livekit_api_secret: str = ""
    livekit_url: str = ""

    # Anam.ai Configuration
    anam_api_key: str = ""
    anam_persona_id: str = "647f0a9d-3442-4624-8af2-fb9f7eb884eb"  # Gabriel persona from Anam Lab
    anam_avatar_id: str = "30fa96d0-26c4-4e55-94a0-517025942e18"  # Default Cara avatar
    anam_voice_id: str = "6bfbe25a-979d-40f3-a92b-5394170af54b"  # Default voice

    # OpenAI Configuration
    openai_api_key: str = ""

    # Server Configuration
    server_host: str = "0.0.0.0"
    server_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://localhost:8000"

    # Webhook Configuration (n8n, Make, Zapier, etc.)
    webhook_url: str = ""  # URL to send events to (e.g., n8n webhook)
    webhook_secret: str = ""  # Secret for webhook authentication
    webhook_enabled: bool = False  # Enable/disable webhook

    # Whisper Configuration (for Arabic speech-to-text)
    whisper_api_url: str = ""  # Custom Whisper endpoint (e.g., incredibly-fast-whisper)
    whisper_language: str = "ar"  # Default transcription language

    # Replicate Configuration (for incredibly-fast-whisper)
    replicate_api_token: str = ""  # Get from https://replicate.com/account/api-tokens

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
