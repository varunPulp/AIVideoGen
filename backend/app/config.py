"""Secure application configuration.

Values are read from backend/.env when it exists. Secret values are never
printed by this module.
"""

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]


def load_local_env(path: Path) -> None:
    """Load simple KEY=value lines without printing or exposing values."""
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


load_local_env(BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str | None = os.getenv("GEMINI_API_KEY")
    gemini_model: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    fal_key: str | None = os.getenv("FAL_KEY")
    telegram_bot_token: str | None = os.getenv("TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str | None = os.getenv("TELEGRAM_CHAT_ID")

    def security_summary(self) -> dict[str, bool]:
        """Return presence checks only; never return secret values."""
        return {
            "GEMINI_API_KEY configured": bool(self.gemini_api_key),
            "FAL_KEY configured": bool(self.fal_key),
            "TELEGRAM_BOT_TOKEN configured": bool(self.telegram_bot_token),
            "TELEGRAM_CHAT_ID configured": bool(self.telegram_chat_id),
        }


settings = Settings()
