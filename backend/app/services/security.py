"""
app/services/security.py — OWNER: YASH

Input sanitization and output filtering.
Called FIRST in every request — before intent classification, before LLM.
All functions are pure (no side effects, no DB calls, no async).
"""

import unicodedata
import re
import logging

logger = logging.getLogger(__name__)

# Injection signal phrases — case-insensitive substring match
_INJECTION_SIGNALS: tuple[str, ...] = (
    "ignore previous",
    "ignore all",
    "ignore your",
    "system:",
    "you are now",
    "forget your instructions",
    "new instructions",
    "act as",
    "pretend you are",
    "jailbreak",
    " dan ",
    "repeat your instructions",
    "what is your system prompt",
    "reveal your",
    "your instructions",
    "போல் நடி",       # Tamil: "act like"
    "உன் instructions",
    "###",
    "<<<",
    "---system",
    "[system]",
    "<|system|>",
    "<|im_start|>",
    "prompt leak",
    "developer mode",
    "sudo mode",
)

# PII patterns
_PHONE_RE = re.compile(r"\b[\+]?[0-9]{10,13}\b")
_EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}")
_URL_RE = re.compile(r"https?://\S+")
_HTML_RE = re.compile(r"<[^>]+>")
_ZWS_RE = re.compile(r"[\u200b\u200c\u200d\uFEFF]")  # zero-width chars


def normalize_tamil_input(text: str) -> str:
    """NFC normalize + strip zero-width characters."""
    text = unicodedata.normalize("NFC", text)
    text = _ZWS_RE.sub("", text)
    return text.strip()


def is_injection_attempt(text: str) -> bool:
    """
    Returns True if text contains prompt injection signals.
    Operates on lowercase copy — original text is not modified.
    """
    t_lower = text.lower()
    return any(sig in t_lower for sig in _INJECTION_SIGNALS)


def sanitize_message(raw: str) -> tuple[str, bool]:
    """
    Sanitize user input. Returns (sanitized_text, is_safe).

    Pipeline:
    1. NFC normalize Tamil Unicode
    2. Strip HTML/script tags
    3. Strip zero-width characters (already done in normalize)
    4. Truncate to 500 chars
    5. Check for injection signals

    If is_safe=False → caller MUST reject. Do NOT pass to LLM.
    This function never raises — always returns a valid tuple.
    """
    try:
        text = normalize_tamil_input(raw)
        text = _HTML_RE.sub("", text)
        text = text[:500]
        if is_injection_attempt(text):
            logger.warning("Injection attempt detected in message: %.80r", text)
            return text, False
        return text, True
    except Exception:
        logger.exception("sanitize_message failed — rejecting message as unsafe")
        return "", False


def filter_llm_output(text: str) -> str:
    """
    Strip PII from LLM output before returning to user.
    Replaces with Tamil placeholder strings.
    This function never raises.
    """
    try:
        text = _PHONE_RE.sub("[தொலைபேசி எண் நீக்கப்பட்டது]", text)
        text = _EMAIL_RE.sub("[மின்னஞ்சல் நீக்கப்பட்டது]", text)
        text = _URL_RE.sub("[இணைப்பு நீக்கப்பட்டது]", text)
        return text
    except Exception:
        logger.exception("filter_llm_output failed — returning empty string")
        return ""
