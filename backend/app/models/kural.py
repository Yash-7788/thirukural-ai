"""
app/models/kural.py — OWNER: YASH

Pydantic models matching 02_CONTRACT.md exactly.
Field names here are the law — backend and frontend both derive from these.
DO NOT rename any field without a joint team decision.
"""

from pydantic import BaseModel, Field
from typing import Optional


class AdhikaramInfo(BaseModel):
    id: int
    name_ta: str
    name_en: str


class PaalInfo(BaseModel):
    id: int
    name_ta: str
    name_en: str


class IyalInfo(BaseModel):
    id: int
    name_ta: str
    name_en: str


class Kural(BaseModel):
    id: int = Field(..., ge=1, le=1330, description="Kural number 1–1330")
    line1: str
    line2: str
    line1_roman: str
    line2_roman: str
    meaning_ta: str
    meaning_en: str
    adhikaram: AdhikaramInfo
    paal: PaalInfo
    iyal: IyalInfo
    tags: list[str] = Field(default_factory=list)
