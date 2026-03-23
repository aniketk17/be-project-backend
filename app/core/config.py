import os
from typing import Optional


HF_API_KEY: Optional[str] = os.getenv("HF_API_KEY")

HF_BASE_URL: str = os.getenv(
    "HF_BASE_URL",
    "https://router.huggingface.co/v1"
)


GEMINI_API_KEY: Optional[str] = os.getenv("GEMINI_API_KEY")


# ─────────────────────────────────────────────
# Mistral Configuration
# ─────────────────────────────────────────────

MISTRAL_API_KEY: Optional[str] = os.getenv("MISTRAL_API_KEY")


# ─────────────────────────────────────────────
# Redis Configuration
# ─────────────────────────────────────────────

REDIS_HOST: str = os.getenv("REDIS_HOST", "localhost")

REDIS_PORT: int = int(
    os.getenv("REDIS_PORT", "6379")
)

REDIS_PASSWORD: Optional[str] = os.getenv(
    "REDIS_PASSWORD",
    "mypassword"
)


# ─────────────────────────────────────────────
# MongoDB Configuration
# ─────────────────────────────────────────────

MONGO_URI: str = os.getenv(
    "MONGO_URI",
    "mongodb://localhost:27017"
)

MONGO_DB: str = os.getenv(
    "MONGO_DB",
    "compliance_scanner"
)