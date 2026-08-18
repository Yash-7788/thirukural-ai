"""
app/models/user.py — OWNER: YASH

User-related Pydantic models matching 02_CONTRACT.md.
"""

from pydantic import BaseModel, Field
from typing import Optional
from app.models.kural import Kural


class SavedKuralsResponse(BaseModel):
    kurals: list[Kural] = Field(default_factory=list)
    total: int


class SaveKuralResponse(BaseModel):
    saved: bool
    kural_id: int


class AuthResponse(BaseModel):
    user_id: str
    email: str
    access_token: str
    error: Optional[str] = None
