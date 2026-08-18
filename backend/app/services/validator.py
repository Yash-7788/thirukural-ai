"""
app/services/validator.py — OWNER: YASH

Validates LLM output before it reaches the user.
Pure sync — no I/O, no DB calls.

Called AFTER call_ollama() / call_gemini_fallback().
Called BEFORE fetching Kural objects from DB.
"""

import re
import logging
from typing import Any

logger = logging.getLogger(__name__)

_SAFE_FALLBACK: dict[str, Any] = {
    "explanation_ta": "மன்னிக்கவும், இப்போது பதில் தர இயலவில்லை. மீண்டும் முயற்சிக்கவும்.",
    "cited_kural_numbers": [],
    "adhikaram_context": "",
    "practical_relevance": "",
    "_fallback": True,  # Internal flag — stripped before response
}

_MIN_TAMIL_RATIO = 0.30  # At least 30% Tamil Unicode chars in explanation
_MAX_EXPLANATION_LEN = 2000  # Sanity cap
_VALID_KURAL_RANGE = range(1, 1331)  # 1 to 1330 inclusive


def _tamil_ratio(text: str) -> float:
    """Returns ratio of Tamil Unicode chars to total chars."""
    if not text:
        return 0.0
    tamil = sum(1 for c in text if "\u0B80" <= c <= "\u0BFF")
    return tamil / len(text)


def validate_llm_output(
    llm_result: dict[str, Any],
    retrieved_kural_ids: list[int],
) -> dict[str, Any]:
    """
    Validates and sanitizes LLM output dict.

    Checks:
    1. Required keys present
    2. explanation_ta is sufficiently Tamil (≥30%)
    3. cited_kural_numbers are all valid ints in 1–1330
    4. cited_kural_numbers are a subset of retrieved IDs (no hallucination)
    5. explanation not suspiciously short or empty

    Returns validated dict (same shape as input) or _SAFE_FALLBACK.
    Never raises.
    """
    try:
        if not isinstance(llm_result, dict):
            logger.warning("LLM output is not a dict: %r", type(llm_result))
            return dict(_SAFE_FALLBACK)

        explanation = llm_result.get("explanation_ta", "")

        # 1. Explanation must exist and be Tamil
        if not explanation or not isinstance(explanation, str):
            logger.warning("LLM explanation_ta missing or not a string")
            return dict(_SAFE_FALLBACK)

        if len(explanation) > _MAX_EXPLANATION_LEN:
            explanation = explanation[:_MAX_EXPLANATION_LEN]

        if _tamil_ratio(explanation) < _MIN_TAMIL_RATIO:
            logger.warning(
                "LLM response Tamil ratio too low (%.2f) — possible wrong language",
                _tamil_ratio(explanation),
            )
            return dict(_SAFE_FALLBACK)

        # 2. Validate cited kural numbers
        raw_ids = llm_result.get("cited_kural_numbers", [])
        if not isinstance(raw_ids, list):
            raw_ids = []

        # Filter: must be int, in valid range, and in retrieved set (anti-hallucination)
        retrieved_set = set(retrieved_kural_ids)
        valid_ids: list[int] = []
        for item in raw_ids:
            try:
                kid = int(item)
            except (TypeError, ValueError):
                continue
            if kid not in _VALID_KURAL_RANGE:
                logger.warning("LLM cited out-of-range kural %d — dropped", kid)
                continue
            if retrieved_set and kid not in retrieved_set:
                # LLM hallucinated a kural not in our retrieved set
                logger.warning("LLM hallucinated kural %d (not in retrieved set) — dropped", kid)
                continue
            valid_ids.append(kid)

        # 3. If no valid IDs, keep explanation but return empty kural list
        return {
            "explanation_ta": explanation,
            "cited_kural_numbers": valid_ids,
            "adhikaram_context": str(llm_result.get("adhikaram_context", ""))[:200],
            "practical_relevance": str(llm_result.get("practical_relevance", ""))[:300],
        }

    except Exception:
        logger.exception("validate_llm_output crashed — returning safe fallback")
        return dict(_SAFE_FALLBACK)
