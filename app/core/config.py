import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parents[2]


def _split_csv(value: str, fallback: list[str]) -> list[str]:
    if not value:
        return fallback
    parts = [item.strip() for item in value.split(",")]
    return [item for item in parts if item]


APP_NAME = os.getenv("APP_NAME", "VERAI Premium")
APP_ENV = os.getenv("APP_ENV", "development").lower()
APP_HOST = os.getenv("APP_HOST", "0.0.0.0")
APP_PORT = int(os.getenv("APP_PORT", "8001"))

ALLOWED_ORIGINS = _split_csv(
    os.getenv("ALLOWED_ORIGINS", ""),
    [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8001",
        "http://127.0.0.1:8001",
    ],
)
ALLOWED_HOSTS = _split_csv(
    os.getenv("ALLOWED_HOSTS", ""),
    ["localhost", "127.0.0.1"],
)

STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"
UPLOADS_DIR = BASE_DIR / "uploads"
