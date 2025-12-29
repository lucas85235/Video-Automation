"""Centralized configuration using Pydantic Settings."""

from pathlib import Path
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    # LLM Provider (openai, openrouter)
    llm_provider: Literal["openai", "openrouter"] = "openai"
    llm_model: str = "gpt-4o"
    
    # OpenAI / OpenRouter
    openai_api_key: str = ""
    openrouter_api_key: str = ""
    openrouter_base_url: str = "https://openrouter.ai/api/v1"

    # Image Provider (openai, local)
    image_provider: Literal["openai", "local"] = "openai"
    local_sd_url: str = "http://localhost:7860"  # Stable Diffusion WebUI API

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Application
    debug: bool = False
    log_level: str = "INFO"

    # Video Settings
    default_video_duration: int = 30
    video_width: int = 1080
    video_height: int = 1920
    video_fps: int = 30

    # Paths
    output_dir: Path = Path("./outputs")
    assets_dir: Path = Path("./assets")

    # Optional TTS
    elevenlabs_api_key: str | None = None

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir.mkdir(parents=True, exist_ok=True)

    def get_llm_api_key(self) -> str:
        """Get the API key for the configured LLM provider."""
        if self.llm_provider == "openrouter":
            return self.openrouter_api_key
        return self.openai_api_key

    def get_llm_base_url(self) -> str | None:
        """Get the base URL for the configured LLM provider."""
        if self.llm_provider == "openrouter":
            return self.openrouter_base_url
        return None  # OpenAI uses default


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
