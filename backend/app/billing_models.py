"""Structured model-output contracts for billing extraction.

Mirrors `diagnosis_models.py`: the provider returns candidate data in this
shape (enforced by the Gemini JSON schema), and the billing service then
re-validates everything against the frozen API schemas before any amount is
calculated. Model output is never trusted and never passed through.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

BillExtractionItemKind = Literal["part", "labour"]


class BillItemExtraction(BaseModel):
    """One candidate item proposed by the model."""

    model_config = ConfigDict(extra="forbid")

    name: str
    qty: str
    unit: str
    unit_price: str | None
    kind: BillExtractionItemKind


class BillExtraction(BaseModel):
    """Structured candidate output for one bill extraction."""

    model_config = ConfigDict(extra="forbid")

    customer: str | None = None
    items: list[BillItemExtraction] = Field(default_factory=list, max_length=50)
    unsupported_mentions: list[str] = Field(default_factory=list, max_length=20)
