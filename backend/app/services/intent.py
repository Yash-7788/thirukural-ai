"""
app/services/intent.py — OWNER: YASH

Intent classification. Pure sync function — no async, no DB, no network.

Returns (intent: ChatIntent, language_code: str)

Called AFTER sanitize_message(), BEFORE any LLM call.
"""

import re
import logging
from typing import Literal

logger = logging.getLogger(__name__)

ChatIntent = Literal[
    "kural_lookup", "theme_search", "explanation",
    "quiz", "off_topic", "greeting",
]

# Kural number pattern: "குறள் 5", "kural 5", "#5", "5வது குறள்"
_KURAL_NUMBER_RE = re.compile(
    r"(?:குறள்|kural|திருக்குறள்|#)\s*(\d{1,4})"
    r"|^\s*(\d{1,4})\s*$",  # bare number alone
    re.IGNORECASE,
)

# Off-topic fast path — clearly unrelated topics
_OFFTOPIC_SIGNALS: tuple[str, ...] = (
    "cricket", "football", "movie", "film", "recipe",
    "weather", "stock", "bitcoin", "crypto", "instagram",
    "hack", "cheat", "password", "sex", "porn",
)

# Thirukural relevance signals (Tamil + English)
_KURAL_KEYWORDS: frozenset[str] = frozenset([
    "குறள்", "kural", "thirukkural", "thirukural",
    "வள்ளுவர்", "valluvar", "திருவள்ளுவர்",
    "அதிகாரம்", "adhikaram",
    "பால்", "அறம்", "பொருள்", "இன்பம்",
    "அன்பு", "நட்பு", "அறிவு", "ஒழுக்கம்",
    "virtue", "friendship", "love", "wealth", "dharma",
    "couplet", "thiruvalluvar",
])

# Theme-search signals
_THEME_SIGNALS: tuple[str, ...] = (
    "பற்றி", "about", "என்ன", "what", "சொல்",
    "குறிப்பிட", "explain", "tell me", "பொருள்",
    "பற்றிய", "related to",
)

# Quiz signals
_QUIZ_SIGNALS: tuple[str, ...] = (
    "quiz", "test me", "question", "கேள்வி",
    "சோதி", "விளையாட்டு",
)


def _detect_language(text: str) -> str:
    """Fast language detection without langdetect (no network, no corpus load at import)."""
    tamil_chars = sum(1 for c in text if "\u0B80" <= c <= "\u0BFF")
    total = max(len(text), 1)
    if tamil_chars / total > 0.2:
        return "ta"
    # Check for common Hindi unicode range
    hindi_chars = sum(1 for c in text if "\u0900" <= c <= "\u097F")
    if hindi_chars / total > 0.2:
        return "hi"
    return "en"


def classify_intent(message: str) -> tuple[ChatIntent, str]:
    """
    Returns (intent, language_code).
    Pure sync — no I/O, no imports that need network.
    Always returns a valid value, never raises.
    """
    try:
        lang = _detect_language(message)
        msg_lower = message.lower().strip()

        # 1. Kural number lookup — highest priority
        if _KURAL_NUMBER_RE.search(message):
            return "kural_lookup", lang

        # 2. Short greeting — let through without keyword check
        words = msg_lower.split()
        if len(words) <= 3:
            greetings = ("hi", "hello", "vanakkam", "வணக்கம்", "hey", "namaste")
            if any(g in msg_lower for g in greetings):
                return "greeting", lang

        # 3. Fast off-topic rejection — clearly unrelated
        if any(sig in msg_lower for sig in _OFFTOPIC_SIGNALS):
            return "off_topic", lang

        # 4. Check Thirukural relevance
        has_kural_keyword = any(kw in msg_lower for kw in _KURAL_KEYWORDS)

        # Tamil script = almost certainly Thirukural-related
        tamil_count = sum(1 for c in message if "\u0B80" <= c <= "\u0BFF")
        is_tamil_input = tamil_count > 3

        if not has_kural_keyword and not is_tamil_input:
            # English input with no Thirukural signal
            if len(words) >= 4:
                return "off_topic", lang

        # 5. Quiz intent
        if any(sig in msg_lower for sig in _QUIZ_SIGNALS):
            return "quiz", lang

        # 6. Theme search vs explanation
        if any(sig in msg_lower for sig in _THEME_SIGNALS):
            return "theme_search", lang

        return "explanation", lang

    except Exception:
        logger.exception("classify_intent failed — defaulting to off_topic")
        return "off_topic", "unknown"
