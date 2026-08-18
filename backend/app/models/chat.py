"""
app/models/chat.py — OWNER: YASH

ChatRequest and ChatResponse matching 02_CONTRACT.md exactly.
intent field uses Literal — any value not in this list is a contract violation.
"""

from pydantic import BaseModel, Field
from typing import Optional, Literal
from app.models.kural import Kural


ChatIntent = Literal[
    "kural_lookup",   # User asked for a specific Kural by number
    "theme_search",   # User asked for Kurals about a topic
    "explanation",    # User asked for explanation of a Kural
    "quiz",           # User wants a quiz question
    "off_topic",      # Rejected — not related to Thirukural
    "greeting",       # Short greeting — allow through
]


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    input_type: Literal["text", "voice", "image", "kural_number"] = "text"


class ChatResponse(BaseModel):
    session_id: str
    response_text: str
    kurals: list[Kural] = Field(default_factory=list)
    audio_url: Optional[str] = None
    language_detected: str
    intent: ChatIntent
    error: Optional[str] = None
