from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql://altum:password@db:5432/regtracker"
    redis_url: str = "redis://redis:6379/0"

    # API Keys
    anthropic_api_key: str = ""
    federal_register_api_key: str = ""
    legiscan_api_key: str = ""
    courtlistener_api_key: str = ""

    # Claude Settings
    claude_model: str = "claude-sonnet-4-5-20250929"
    claude_max_tokens_classification: int = 1000
    claude_max_tokens_analysis: int = 2000

    # Alerting
    slack_webhook_url: Optional[str] = None
    alert_email: Optional[str] = None

    # Briefing
    firm_name: str = "Altum Legal"
    firm_tagline: str = "AI Infrastructure & Autonomous Systems Counsel"
    accent_color: str = "#2E75B6"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
