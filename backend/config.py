from __future__ import annotations

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-4-neon"
    gemini_embedding_model: str = "gemini-embedding-2"
    gemini_decision_model: str = "gemini-decision-2"

    demo_token: str = "payresolve-demo-2026"
    demo_reviewer: str = "demo-reviewer@payresolve.ai"

    database_url: str = "sqlite:///./payresolve.db"

    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""

    scenario_rate_limit_count: int = 5
    scenario_rate_limit_window_seconds: int = 600
    scenario_daily_global_cap: int = 200

    receipt_storage_dir: str = "./data/receipts"

    # Agent limits (PRD §5)
    max_tool_calls: int = 12
    max_replanning_iterations: int = 3
    per_call_timeout_seconds: float = 5.0
    hard_timeout_seconds: float = 60.0

    @property
    def receipt_dir(self) -> Path:
        path = Path(self.receipt_storage_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path


settings = Settings()
