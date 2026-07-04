"""Settings for the Computer Use application."""

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import Field
from pydantic_settings import BaseSettings


class ComputerUseSettings(BaseSettings):
    """Computer Use API settings."""

    model: str = Field(default="claude-sonnet-4-20250514")
    display_width: int = Field(default=1920)
    display_height: int = Field(default=1080)
    max_actions_per_session: int = Field(default=100)
    screenshot_quality: int = Field(default=85)
    action_delay_ms: int = Field(default=500)


class SecuritySettings(BaseSettings):
    """Security and sandboxing settings."""

    allowed_domains: list[str] = Field(default_factory=lambda: ["localhost"])
    blocked_actions: list[str] = Field(default_factory=lambda: ["rm", "del", "format", "shutdown"])
    max_url_length: int = Field(default=2048)
    sandbox_enabled: bool = Field(default=True)
    injection_detection: bool = Field(default=True)


class APISettings(BaseSettings):
    """API configuration."""

    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8000)
    reload: bool = Field(default=False)


class LoggingSettings(BaseSettings):
    """Logging configuration."""

    level: str = Field(default="INFO")
    format: str = Field(default="json")
    file: str = Field(default="logs/app.log")


class Settings(BaseSettings):
    """Root settings."""

    computer_use: ComputerUseSettings = Field(default_factory=ComputerUseSettings)
    security: SecuritySettings = Field(default_factory=SecuritySettings)
    api: APISettings = Field(default_factory=APISettings)
    logging: LoggingSettings = Field(default_factory=LoggingSettings)
    anthropic_api_key: str = Field(default="")

    model_config = {"env_prefix": "", "env_nested_delimiter": "__"}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache settings."""
    env = os.getenv("APP_ENV", "development")
    config_dir = Path(__file__).parent.parent.parent.parent / "config"
    env_map = {"development": "dev", "production": "prod"}
    suffix = env_map.get(env, "")
    config_file = config_dir / f"application-{suffix}.yaml" if suffix else config_dir / "application.yaml"
    if not config_file.exists():
        config_file = config_dir / "application.yaml"
    cfg = {}
    if config_file.exists():
        with open(config_file) as f:
            cfg = yaml.safe_load(f) or {}
    return Settings(
        computer_use=ComputerUseSettings(**cfg.get("computer_use", {})) if cfg.get("computer_use") else ComputerUseSettings(),
        security=SecuritySettings(**cfg.get("security", {})) if cfg.get("security") else SecuritySettings(),
        api=APISettings(**cfg.get("api", {})) if cfg.get("api") else APISettings(),
        logging=LoggingSettings(**cfg.get("logging", {})) if cfg.get("logging") else LoggingSettings(),
    )
