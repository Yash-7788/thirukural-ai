"""
app/main.py — OWNER: YASH

FastAPI application entry point.
- CORS (dev + prod origins)
- Rate limiter (slowapi, in-process, no Redis)
- Router includes (all 4 routers)
- Global exception handler (never leaks internals)
- /api/health endpoint with service availability report
"""

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.config import settings
from app.routers import chat, kural, voice, user

# ── Logging setup ──────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

# ── Rate limiter (in-process — works on Render free tier, no Redis needed) ─
limiter = Limiter(key_func=get_remote_address, default_limits=[settings.DEFAULT_RATE_LIMIT])


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup/shutdown events."""
    logger.info("Thirukural AI API starting up...")
    logger.info("DEBUG=%s OLLAMA=%s", settings.DEBUG, settings.OLLAMA_BASE_URL)
    yield
    logger.info("Thirukural AI API shutting down.")


app = FastAPI(
    title="Thirukural AI API",
    version="1.0.0",
    description="Conversational AI for Thirukural — SRM CINTEL",
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    lifespan=lifespan,
)

# ── Rate limiting ──────────────────────────────────────────────────────────
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# ── CORS ───────────────────────────────────────────────────────────────────
# Gayatri: when you get your Vercel URL, add it here and redeploy.
_ALLOWED_ORIGINS = list({
    "http://localhost:3000",           # Gayatri + Sharanya local dev
    "http://localhost:3001",           # Alt port
    "https://thirukural.vercel.app",   # Default Vercel URL (update when known)
    settings.FRONTEND_URL,             # From env — Daksh sets in Render dashboard
})

app.add_middleware(
    CORSMiddleware,
    allow_origins=_ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

# ── Routers ────────────────────────────────────────────────────────────────
app.include_router(chat.router, prefix="/api", tags=["chat"])
app.include_router(kural.router, prefix="/api", tags=["kural"])      # Daksh's router
app.include_router(voice.router, prefix="/api", tags=["voice"])     # Daksh's router
app.include_router(user.router, prefix="/api", tags=["user"])


# ── Health endpoint ────────────────────────────────────────────────────────
@app.get("/api/health", tags=["health"])
async def health():
    """
    Health check for Render. Also reports which optional services are configured.
    Returns 200 always — degraded services are reported in the body, not as errors.
    """
    return {
        "status": "ok",
        "version": "1.0.0",
        "services": {
            "supabase": bool(settings.SUPABASE_URL and settings.SUPABASE_KEY),
            "ollama": True,  # Assumed available locally; Jatin's rag.py handles fallback
            "gemini_fallback": bool(settings.GEMINI_API_KEY),
            "sarvam_voice": bool(settings.SARVAM_API_KEY),
        },
    }


# ── Global exception handler ───────────────────────────────────────────────
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch-all — never leak internal details to client."""
    logger.exception("Unhandled exception on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={
            "error": "internal_error",
            "message": "சேவையகத்தில் பிழை ஏற்பட்டது.",
        },
    )
