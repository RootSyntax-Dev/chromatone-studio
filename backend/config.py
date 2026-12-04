"""Application configuration and directory paths."""

import os
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional before dependencies are installed
    load_dotenv = None

BASE_DIR = Path(__file__).resolve().parent.parent


def _load_env() -> None:
    if load_dotenv is not None:
        load_dotenv(BASE_DIR / ".env", override=True)


_load_env()

TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
ASSETS_DIR = STATIC_DIR / "assets"

APP_TITLE = "Personal Color & Style Analysis"
APP_VERSION = "0.3.0"
MAX_UPLOAD_SIZE_MB = 10
ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
PLACEHOLDER_KEYS = {"", "your_gemini_api_key_here"}


def get_gemini_api_key() -> str:
    """Return configured Gemini API key from environment or .env."""
    _load_env()
    key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    return "" if key in PLACEHOLDER_KEYS else key


def get_gemini_model() -> str:
    """Return configured Gemini Vision model name."""
    _load_env()
    return os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite").strip() or "gemini-3.5-flash-lite"


def get_server_host() -> str:
    """Return bind host (defaults to 0.0.0.0 for cloud/Render deployments)."""
    return os.getenv("HOST", "0.0.0.0").strip() or "0.0.0.0"


def get_server_port() -> int:
    """Return bind port from PORT environment variable (defaults to 8000)."""
    raw_port = os.getenv("PORT", "8000").strip()
    try:
        return int(raw_port)
    except ValueError:
        return 8000
