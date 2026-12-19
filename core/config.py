"""Configuration and path management for GUTS EDU."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv


def get_app_root() -> Path:
    """Return the application root directory (works in dev and PyInstaller)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS)
    return Path(__file__).resolve().parent.parent


def get_data_dir() -> Path:
    """Return writable user data directory for SQLite, exports, and logs."""
    if override := os.getenv("GUTS_DATA_DIR"):
        base = Path(override).expanduser()
    elif getattr(sys, "frozen", False):
        base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "GUTS_EDU"
    else:
        base = get_app_root() / "data"
    base.mkdir(parents=True, exist_ok=True)
    return base


@dataclass
class AppConfig:
    """Runtime configuration loaded from environment and local settings."""

    app_name: str = "GUTS EDU"
    version: str = "2.0.0"
    app_root: Path = field(default_factory=get_app_root)
    data_dir: Path = field(default_factory=get_data_dir)

    gemini_api_key: str = field(default="", repr=False)
    live_eligible: bool = False
    gemini_live_model: str = "gemini-3.8-live"
    gemini_text_model: str = "gemini-3.6-flash"

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    parent_email: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = field(default="", repr=False)
    twilio_from_number: str = ""

    local_model: str = "qwen3.5:4b"
    text_provider: str = "ollama"
    nvidia_api_key: str = field(default="", repr=False)
    nvidia_model: str = ""

    @property
    def db_path(self) -> Path:
        return self.data_dir / "guts_edu.db"

    @property
    def exports_dir(self) -> Path:
        path = self.data_dir / "exports"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def logs_dir(self) -> Path:
        path = self.data_dir / "logs"
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def web_dir(self) -> Path:
        return self.app_root / "workspace" / "web"

    @classmethod
    def load(cls) -> "AppConfig":
        """Load configuration from .env file and environment variables."""
        env_path = get_app_root() / ".env"
        if env_path.exists():
            load_dotenv(env_path)
        else:
            load_dotenv()

        return cls(
            local_model=os.getenv("GUTS_LOCAL_MODEL", "qwen3.5:4b").strip(),
            nvidia_api_key=os.getenv("NVIDIA_API_KEY", "").strip(),
            nvidia_model=os.getenv("NVIDIA_TEXT_MODEL", "").strip(),
            gemini_api_key=os.getenv("GEMINI_API_KEY", "").strip(),
            live_eligible=os.getenv("GUTS_LIVE_ELIGIBLE", "") == "1",
            gemini_live_model=os.getenv("GEMINI_LIVE_MODEL", "gemini-3.8-live").strip(),
            gemini_text_model=os.getenv("GEMINI_TEXT_MODEL", "gemini-3.6-flash").strip(),
            smtp_host=os.getenv("SMTP_HOST", "").strip(),
            smtp_port=int(os.getenv("SMTP_PORT", "587") or 587),
            smtp_user=os.getenv("SMTP_USER", "").strip(),
            twilio_account_sid=os.getenv("TWILIO_ACCOUNT_SID", "").strip(),
            twilio_auth_token=os.getenv("TWILIO_AUTH_TOKEN", "").strip(),
            twilio_from_number=os.getenv("TWILIO_FROM_NUMBER", "").strip(),
            parent_email=os.getenv("PARENT_EMAIL", "").strip(),
        )
