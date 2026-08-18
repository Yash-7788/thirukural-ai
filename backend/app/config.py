"""
app/config.py — OWNER: YASH

Pydantic-settings config. Reads from .env file.

TEAM ENV SAFETY RULES:
- Every key has a sensible default OR is Optional[str] = None
- Only SUPABASE_URL and SUPABASE_KEY are truly required (DB won't work without them)
- All API keys (Sarvam, Gemini) are Optional — missing them degrades gracefully, never crashes
- Each optional key has a comment explaining what breaks without it
- Render/production: set all keys in dashboard. Local dev: only set what you're testing.
"""

from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class Settings(BaseSettings):
    # ── Core (required) ──────────────────────────────────────────────────────
    # These two are genuinely required — no DB = no app.
    SUPABASE_URL: str
    SUPABASE_KEY: str  # anon key — safe for runtime queries

    # ── Core (optional with defaults) ────────────────────────────────────────
    SUPABASE_SERVICE_KEY: Optional[str] = None  # Only Jatin's seed/embed scripts need this
    DEBUG: bool = False
    FRONTEND_URL: str = "https://thirukural.vercel.app"

    # ── LLM (optional — fallback chain handles missing keys) ─────────────────
    # Without OLLAMA: Gemini fallback is used automatically
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "gemma3:4b"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"

    # Without GEMINI_API_KEY: safe Tamil fallback message is returned — no crash
    GEMINI_API_KEY: Optional[str] = None

    # ── Voice (optional — voice endpoints return error if missing) ────────────
    # Without SARVAM_API_KEY: /api/voice/* returns {"error": "audio_failed"}
    SARVAM_API_KEY: Optional[str] = None

    # ── Rate limits (hardcoded — override via env if needed) ─────────────────
    CHAT_RATE_LIMIT: str = "20/minute"
    SEARCH_RATE_LIMIT: str = "30/minute"
    VOICE_RATE_LIMIT: str = "10/minute"
    DEFAULT_RATE_LIMIT: str = "60/minute"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": True,
        "extra": "ignore",  # Ignore unknown env vars — won't crash if team has extra vars
    }

    @field_validator("SUPABASE_URL")
    @classmethod
    def validate_supabase_url(cls, v: str) -> str:
        if not v.startswith("https://"):
            raise ValueError(
                "SUPABASE_URL must start with https://. "
                "Get it from: Supabase Dashboard → Settings → API → Project URL"
            )
        return v.rstrip("/")

    def warn_missing_optional_keys(self) -> None:
        """Log warnings for missing optional keys at startup. Never raise."""
        if not self.SARVAM_API_KEY:
            logger.warning(
                "SARVAM_API_KEY not set — POST /api/voice/* will return audio_failed. "
                "Get key from sarvam.ai (Daksh sets this up)."
            )
        if not self.GEMINI_API_KEY:
            logger.warning(
                "GEMINI_API_KEY not set — Ollama is the only LLM. "
                "If Ollama is also unavailable, safe Tamil fallback will be returned. "
                "Get key from Google AI Studio (Daksh provides this)."
            )
        if not self.SUPABASE_SERVICE_KEY:
            logger.info(
                "SUPABASE_SERVICE_KEY not set — seed_db.py and generate_embeddings.py "
                "will not work. Runtime app works fine without it."
            )


# Singleton — import this everywhere
settings = Settings()  # type: ignore[call-arg]

# Warn at import time (appears in uvicorn startup logs)
settings.warn_missing_optional_keys()
