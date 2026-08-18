"""
app/routers/chat.py — OWNER: YASH

POST /api/chat — main pipeline orchestrator.

Pipeline order (enforced by code structure, not comments):
  sanitize → intent → [kural_lookup] → RAG → LLM → validate → DB-enrich → PII-filter → respond

CONCURRENCY SAFETY:
  Every response object is constructed fresh per request.
  No module-level mutable state is ever mutated. See _make_rejection() below.

DEPENDENCY INTERFACES (stable signatures — do NOT change):
  Jatin's:  retrieve_relevant_kurals(query, top_k) → list[dict]
  Jatin's:  call_ollama(context_kurals, user_question) → dict
  Daksh's:  get_kural_by_id(id) → dict | None
  Daksh's:  format_kural_for_api(row) → Kural
"""

import re
import uuid
import logging
from typing import Optional

from fastapi import APIRouter, Request, HTTPException
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.models.chat import ChatRequest, ChatResponse
from app.models.kural import Kural
from app.services.security import sanitize_message, filter_llm_output
from app.services.intent import classify_intent
from app.services.prompt import format_kurals_as_context
from app.services.validator import validate_llm_output

logger = logging.getLogger(__name__)
router = APIRouter()
limiter = Limiter(key_func=get_remote_address)

# ── Tamil error messages (match 02_CONTRACT.md error code table) ───────────
_REJECTION_TEXT = "மன்னிக்கவும், நான் திருக்குறள் தொடர்பான கேள்விகளுக்கு மட்டுமே பதில் தர முடியும்."
_LLM_ERROR_TEXT = "மன்னிக்கவும், இப்போது பதில் தர இயலவில்லை. மீண்டும் முயற்சிக்கவும்."


def _make_rejection(session_id: str, lang: str = "unknown") -> ChatResponse:
    """Fresh ChatResponse per call — no shared mutable state."""
    return ChatResponse(
        session_id=session_id,
        response_text=_REJECTION_TEXT,
        kurals=[],
        audio_url=None,
        language_detected=lang,
        intent="off_topic",
        error="off_topic",
    )


def _make_llm_error(session_id: str, lang: str = "unknown") -> ChatResponse:
    """Fresh ChatResponse for LLM failure."""
    return ChatResponse(
        session_id=session_id,
        response_text=_LLM_ERROR_TEXT,
        kurals=[],
        audio_url=None,
        language_detected=lang,
        intent="explanation",
        error="llm_unavailable",
    )


@router.post("/chat", response_model=ChatResponse)
@limiter.limit("20/minute")
async def chat(request: Request, body: ChatRequest) -> ChatResponse:
    session_id = body.session_id or f"sess_{uuid.uuid4().hex[:12]}"

    # ── Step 1: Sanitize ───────────────────────────────────────────────────
    clean_message, is_safe = sanitize_message(body.message)
    if not is_safe:
        logger.warning("Injection/unsafe message rejected. session=%s", session_id)
        return _make_rejection(session_id)

    # ── Step 2: Classify intent ────────────────────────────────────────────
    intent, detected_lang = classify_intent(clean_message)
    logger.info("Intent=%s lang=%s session=%s", intent, detected_lang, session_id)

    if intent == "off_topic":
        return _make_rejection(session_id, detected_lang)

    # ── Step 3: Direct kural lookup (no LLM needed) ────────────────────────
    if intent == "kural_lookup":
        numbers = re.findall(r"\d+", clean_message)
        if numbers:
            kural_id = int(numbers[0])
            if 1 <= kural_id <= 1330:
                kural_row = await _get_kural_safe(kural_id)
                if kural_row:
                    kural_obj = _format_kural_safe(kural_row)
                    if kural_obj:
                        return ChatResponse(
                            session_id=session_id,
                            response_text=f"குறள் {kural_id}: {kural_row.get('meaning_ta', '')}",
                            kurals=[kural_obj],
                            audio_url=None,
                            language_detected=detected_lang,
                            intent=intent,
                            error=None,
                        )
        # Kural ID not found → treat as explanation search
        intent = "explanation"

    # ── Step 4: RAG retrieval (Jatin's function) ───────────────────────────
    try:
        from app.services.rag import retrieve_relevant_kurals  # Jatin's file
        raw_kurals: list[dict] = await retrieve_relevant_kurals(clean_message, top_k=5)
    except Exception:
        logger.exception("RAG retrieval failed. session=%s", session_id)
        raw_kurals = []

    # ── Step 5: Build context string ───────────────────────────────────────
    context_str = format_kurals_as_context(raw_kurals)
    retrieved_ids = [k["id"] for k in raw_kurals if "id" in k]

    # ── Step 6: LLM call (Jatin's function) ───────────────────────────────
    try:
        from app.services.llm import call_ollama  # Jatin's file
        llm_raw: dict = await call_ollama(context_str, clean_message)
    except Exception:
        logger.exception("LLM call failed. session=%s", session_id)
        return _make_llm_error(session_id, detected_lang)

    # ── Step 7: Validate LLM output ────────────────────────────────────────
    validated = validate_llm_output(llm_raw, retrieved_ids)

    # ── Step 8: Fetch full Kural objects from DB (NEVER from LLM text) ─────
    cited_ids: list[int] = validated.get("cited_kural_numbers", [])
    cited_kurals: list[Kural] = []
    for kid in cited_ids[:5]:  # Cap at 5
        row = await _get_kural_safe(kid)
        if row:
            obj = _format_kural_safe(row)
            if obj:
                cited_kurals.append(obj)

    # If RAG found results but LLM cited nothing, surface top RAG results
    if not cited_kurals and raw_kurals:
        for k in raw_kurals[:3]:
            obj = _format_kural_safe(k)
            if obj:
                cited_kurals.append(obj)

    # ── Step 9: Filter PII from explanation ────────────────────────────────
    explanation = filter_llm_output(validated.get("explanation_ta", _LLM_ERROR_TEXT))

    return ChatResponse(
        session_id=session_id,
        response_text=explanation,
        kurals=cited_kurals,
        audio_url=None,  # TTS is on-demand via POST /api/voice/synthesize
        language_detected=detected_lang,
        intent=intent,
        error=None,
    )


# ── Safe wrappers for Daksh's DB functions ─────────────────────────────────
# Wrapped so chat.py never crashes if Daksh's functions raise.

async def _get_kural_safe(kural_id: int) -> Optional[dict]:
    try:
        from app.db.kural_repo import get_kural_by_id  # Daksh's file
        return await get_kural_by_id(kural_id)
    except Exception:
        logger.exception("get_kural_by_id(%d) failed", kural_id)
        return None


def _format_kural_safe(row: dict) -> Optional[Kural]:
    try:
        from app.db.kural_repo import format_kural_for_api  # Daksh's file
        return format_kural_for_api(row)
    except Exception:
        logger.exception("format_kural_for_api failed for row id=%s", row.get("id"))
        return None
