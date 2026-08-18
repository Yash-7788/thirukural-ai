"""
app/routers/user.py — OWNER: YASH

POST /api/user/save/{kural_id}  — Save a Kural to user profile (auth required)
GET  /api/user/saved            — Get user's saved Kurals (auth required)

Auth: Supabase JWT via Authorization: Bearer <token>
Daksh's user_repo.py handles DB queries.
"""

import logging
from typing import Optional

from fastapi import APIRouter, Request, Header, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.user import SaveKuralResponse, SavedKuralsResponse

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)


def _extract_user_id(authorization: Optional[str]) -> str:
    """
    Extract user_id from Supabase JWT.
    Supabase tokens are validated by Supabase itself on DB queries —
    we extract the sub claim here for our own logging/routing.

    Returns user_id string or raises 401.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "Authorization header required"})

    token = authorization.removeprefix("Bearer ").strip()
    if not token:
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "Empty token"})

    # Decode JWT payload (no signature check — Supabase does that on DB RLS)
    try:
        import base64, json as _json
        payload_b64 = token.split(".")[1]
        # Fix base64 padding
        payload_b64 += "=" * (4 - len(payload_b64) % 4)
        payload = _json.loads(base64.urlsafe_b64decode(payload_b64))
        user_id = payload.get("sub", "")
        if not user_id:
            raise ValueError("sub claim missing")
        return user_id
    except Exception:
        raise HTTPException(status_code=401, detail={"error": "unauthorized", "message": "Invalid token"})


@router.post("/user/save/{kural_id}", response_model=SaveKuralResponse)
@limiter.limit("60/minute")
async def save_kural(
    request: Request,
    kural_id: int,
    authorization: Optional[str] = Header(default=None),
) -> SaveKuralResponse:
    if not 1 <= kural_id <= 1330:
        raise HTTPException(
            status_code=400,
            detail={"error": "not_found", "message": f"Kural {kural_id} does not exist. Valid range: 1–1330."},
        )

    user_id = _extract_user_id(authorization)

    try:
        from app.db.user_repo import save_kural as db_save  # Daksh's file
        await db_save(user_id=user_id, kural_id=kural_id)
        return SaveKuralResponse(saved=True, kural_id=kural_id)
    except Exception:
        logger.exception("save_kural DB error. user=%s kural=%d", user_id, kural_id)
        raise HTTPException(
            status_code=500,
            detail={"error": "internal_error", "message": "சேவையகத்தில் பிழை ஏற்பட்டது."},
        )


@router.get("/user/saved", response_model=SavedKuralsResponse)
@limiter.limit("60/minute")
async def get_saved_kurals(
    request: Request,
    authorization: Optional[str] = Header(default=None),
) -> SavedKuralsResponse:
    user_id = _extract_user_id(authorization)

    try:
        from app.db.user_repo import get_saved_kurals as db_get  # Daksh's file
        rows = await db_get(user_id=user_id)
        # rows is list[dict] from Daksh — convert to Kural objects
        from app.db.kural_repo import format_kural_for_api  # Daksh's file
        kurals = [format_kural_for_api(r) for r in rows if r]
        return SavedKuralsResponse(kurals=kurals, total=len(kurals))
    except HTTPException:
        raise
    except Exception:
        logger.exception("get_saved_kurals DB error. user=%s", user_id)
        raise HTTPException(
            status_code=500,
            detail={"error": "internal_error", "message": "சேவையகத்தில் பிழை ஏற்பட்டது."},
        )
