"""Billing service: extraction orchestration, Decimal totals and receipts.

The flow mirrors `services/diagnosis.py`: the route validates media, resolves
the shared provider and calls this service with validated inputs. The model
proposes candidate data only; Python re-validates it against the frozen
schemas, performs every financial calculation with ``Decimal`` (never
``float``), and generates the WhatsApp receipt text. Extraction always remains a draft. Confirmation is complete only when every
required price is explicit and every unsupported mention has been reviewed;
otherwise aggregate totals and the shareable receipt are withheld.

Documented bound: item and bill amounts are capped at one trillion rupees
(10^12). The frozen schemas cap unit prices at 12 integer digits and
quantities at three decimal places; this bound keeps sums from the remaining
arithmetic abuse.
"""

from __future__ import annotations

import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Protocol

from pydantic import ValidationError

from ..billing_models import BillExtraction
from ..media import ValidatedAudio
from ..providers.gemini import ProviderFailure
from ..schemas import (
    BillConfirmRequest,
    BillConfirmResponse,
    BillExtractionResponse,
    BillItem,
    BillItemDraft,
    ConfirmedBillItem,
)

MAX_CUSTOMER_CHARS = 80
MAX_MENTION_CHARS = 200

MONEY_QUANTUM = Decimal("0.01")
MAX_MONEY = Decimal("1000000000000")

UNCLEAR_AUDIO_MENTION = "The recording was not clear enough to identify a bill."


class BillingProvider(Protocol):
    """The shared Gemini provider surface used by billing."""

    async def transcribe_audio(self, audio: ValidatedAudio, language: str) -> str: ...

    async def generate_structured(self, contents, response_model, *, max_output_tokens: int = 512): ...


# The model returns candidate data only. Python re-validates everything below,
# and every rule exists to stop the model from inventing or calculating
# anything the mechanic did not explicitly say.
_EXTRACTION_PROMPT = (
    "You extract billable items for an Indian mechanic's bill from one transcript.\n"
    "Return one JSON object matching the provided schema exactly, with no extra keys.\n"
    "Rules:\n"
    "1. Extract only what the mechanic actually said. Never invent parts, "
    "quantities, units, prices, customers, or charges.\n"
    "2. Never invent, estimate, or infer a price. Never use general knowledge to "
    "fill a missing price. If no price was spoken, unit_price is null.\n"
    '3. Phrases such as "price baad mein confirm karunga" mean unit_price is null.\n'
    '4. Preserve quantities and units exactly in meaning. qty is a decimal string '
    'like "1", "2" or "1.5"; keep the spoken unit (piece, metre, job...).\n'
    '5. Distinguish parts (kind "part") from work, service, visit, inspection or '
    'labour charges (kind "labour").\n'
    '6. unit_price is a two-decimal string like "250.00", or null. A price is '
    "explicit only if the speaker stated it clearly.\n"
    "7. A clear later correction supersedes an earlier value.\n"
    "8. Never mistake model numbers, sizes, quantities, dates, phone numbers, or "
    "vehicle registration numbers for prices.\n"
    "9. If an item's name or quantity is unclear, do not guess: add a short note "
    "to unsupported_mentions instead of creating an item.\n"
    "10. customer: only if the mechanic clearly said a customer name; otherwise "
    "null. Never invent names.\n"
    "11. Do not create billable items from unrelated conversation. Discounts, "
    "taxes/GST, extra fees, surcharges, and other non-item adjustments are not "
    "supported in this MVP: record each in unsupported_mentions and never add, "
    "subtract, or estimate an amount for them.\n"
    "12. Record unknown parts/services, ambiguous quantities or prices, unclear "
    "charges, and any item that cannot be safely represented as a line item in "
    "unsupported_mentions. Never silently omit a possible charge.\n"
    "13. Do not calculate totals, line totals, or receipts.\n"
    "14. unsupported_mentions holds short notes about ambiguous, uncertain, or "
    "unsupported mentions.\n"
    "\n"
    f"Transcript:\n{{transcript}}"
)


# --------------------------------------------------------------------- money
def _parse_decimal(value: str) -> Decimal:
    """Parse a finite plain-decimal string. Rejects anything else.

    Exponent notation is rejected for consistency with the frozen schemas,
    even though the schema patterns already block it at the boundary.
    """
    if not isinstance(value, str) or not value or "e" in value.lower():
        raise ValueError("Value must be a decimal string.")
    try:
        amount = Decimal(value)
    except (InvalidOperation, ValueError):
        raise ValueError("Value must be a decimal string.") from None
    if not amount.is_finite():
        raise ValueError("Value must be a finite decimal string.")
    return amount


def _quantize_money(amount: Decimal) -> Decimal:
    """Quantize to paisa with ROUND_HALF_UP, within the documented bound."""
    if abs(amount) > MAX_MONEY:
        raise ValueError("Amount exceeds the supported maximum.")
    return amount.quantize(MONEY_QUANTUM, rounding=ROUND_HALF_UP)


def _line_total(qty: str, unit_price: str) -> str:
    """line_total = quantity x unit_price, quantized to paisa (half-up)."""
    product = _parse_decimal(qty) * _parse_decimal(unit_price)
    return format(_quantize_money(product), ".2f")


def _sum_line_totals(totals: Sequence[str]) -> str:
    """Sum already-quantized line totals into the final total."""
    total = Decimal("0")
    for value in totals:
        total += _parse_decimal(value)
    return format(_quantize_money(total), ".2f")


# ------------------------------------------------------------------ receipts
_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]+")


def _sanitize_line(value: str) -> str:
    """Collapse control characters (including newlines) into single spaces."""
    return _CONTROL_CHARS.sub(" ", value).strip()


def format_receipt(customer: str | None, items: Sequence[ConfirmedBillItem], total: str) -> str:
    """Format a complete bill as WhatsApp-ready plain text.

    The receipt total is the formatted backend ``total`` itself (no digit
    grouping), so the two can never disagree. The MVP never claims payment:
    no GST, no discounts, and never the word "paid".
    """
    lines = ["Ustaad AI · Service bill"]
    name = _sanitize_line(customer or "")
    if name:
        lines.append(f"Customer: {name}")
    lines.append("")
    lines.append("Items:")
    for item in items:
        lines.append(
            f"• {_sanitize_line(item.name)} — {_sanitize_line(item.qty)} "
            f"{_sanitize_line(item.unit)} × ₹{item.unit_price} = ₹{item.line_total}"
        )
    lines.append("")
    lines.append(f"Total: ₹{total}")
    lines.append("(No GST included)")
    return "\n".join(lines)


# -------------------------------------------------------------- normalizing
@dataclass(frozen=True)
class _Draft:
    customer: str | None
    items: list[BillItem]
    unsupported_mentions: list[str]


def _normalize_customer(value: str | None, *, from_model: bool = False) -> str | None:
    if value is None:
        return None
    trimmed = value.strip()
    if not trimmed:
        return None
    if len(trimmed) > MAX_CUSTOMER_CHARS and from_model:
        raise ProviderFailure(
            "MODEL_BAD_OUTPUT", "The AI service returned an invalid structured response.", 502
        )
    return trimmed


def _to_bill_item(name: str, qty: str, unit: str, unit_price: str | None, kind: str) -> BillItem:
    """Re-validate one extracted item through the frozen schema."""
    try:
        draft = BillItemDraft(
            name=name, qty=qty, unit=unit, unit_price=unit_price, kind=kind
        )
    except ValidationError:
        raise ProviderFailure(
            "MODEL_BAD_OUTPUT", "The AI service returned an invalid structured response.", 502
        ) from None
    # needs_confirmation is derived from the data, never taken from the model.
    return BillItem(
        name=draft.name,
        qty=draft.qty,
        unit=draft.unit,
        unit_price=draft.unit_price,
        kind=draft.kind,
        needs_confirmation=draft.unit_price is None,
    )


def _normalize_extraction(
    extraction: BillExtraction, *, customer_name: str | None
) -> _Draft:
    """Validate and normalize model output; never change data silently."""
    items: list[BillItem] = []
    seen: set[tuple[str, Decimal, str, str | None, str]] = set()
    duplicate_items: list[str] = []
    for extracted in extraction.items:
        item = _to_bill_item(
            extracted.name, extracted.qty, extracted.unit, extracted.unit_price, extracted.kind
        )
        # Never silently collapse repeated mentions: they may represent two
        # separately used parts. Preserve each line and require human review.
        key = (
            item.name.casefold(),
            _parse_decimal(item.qty),
            item.unit.casefold(),
            item.unit_price,
            item.kind,
        )
        if key in seen:
            if item.name.casefold() not in {name.casefold() for name in duplicate_items}:
                duplicate_items.append(item.name)
        seen.add(key)
        items.append(item)

    mentions: list[str] = []
    for mention in extraction.unsupported_mentions:
        text = mention.strip()[:MAX_MENTION_CHARS]
        if text:
            mentions.append(text)

    if duplicate_items:
        names = ", ".join(duplicate_items[:8])
        remaining = len(duplicate_items) - 8
        if remaining > 0:
            names += f" and {remaining} more"
        mentions.append(
            f"Possible duplicate line items detected ({names}). Verify each repeated item explicitly."[:MAX_MENTION_CHARS]
        )
    customer = _normalize_customer(customer_name) or _normalize_customer(
        extraction.customer, from_model=True
    )
    return _Draft(customer=customer, items=items, unsupported_mentions=mentions)


# ----------------------------------------------------------------- settling
@dataclass(frozen=True)
class _SettledBill:
    items: list[ConfirmedBillItem]
    subtotal: str | None
    total: str | None
    complete: bool
    whatsapp_text: str | None


def _settle_bill(
    customer: str | None,
    drafts: Sequence[BillItemDraft],
    *,
    has_unresolved_mentions: bool = False,
) -> _SettledBill:
    """Recalculate every amount; unresolved prices or mentions block completion.

    Shared by extraction and confirmation so the arithmetic, the completeness
    rule and the receipt have exactly one implementation.
    """
    items: list[ConfirmedBillItem] = []
    totals: list[str] = []
    complete = bool(drafts) and not has_unresolved_mentions
    for draft in drafts:
        needs_confirmation = draft.unit_price is None
        line_total_value = None
        if draft.unit_price is None:
            complete = False
        else:
            line_total_value = _line_total(draft.qty, draft.unit_price)
            totals.append(line_total_value)
        items.append(
            ConfirmedBillItem(
                name=draft.name,
                qty=draft.qty,
                unit=draft.unit,
                unit_price=draft.unit_price,
                kind=draft.kind,
                needs_confirmation=needs_confirmation,
                line_total=line_total_value,
            )
        )

    if not complete:
        return _SettledBill(items, None, None, False, None)

    total = _sum_line_totals(totals)
    return _SettledBill(items, total, total, True, format_receipt(customer, items, total))


def _elapsed_ms(started: float) -> int:
    return max(0, int((time.perf_counter() - started) * 1000))


# ----------------------------------------------------------------- use cases
async def extract_bill_from_transcript(
    *,
    transcript: str,
    customer_name: str | None,
    provider: BillingProvider,
    started: float | None = None,
) -> BillExtractionResponse:
    """Turn an already-transcribed recording into an editable bill draft."""
    started = started if started is not None else time.perf_counter()
    transcript = transcript.strip()
    if not transcript:
        return BillExtractionResponse(
            transcript="",
            customer=_normalize_customer(customer_name),
            items=[],
            unsupported_mentions=[UNCLEAR_AUDIO_MENTION],
            total=None,
            total_complete=False,
            whatsapp_text=None,
            provider="gemini",
            latency_ms=_elapsed_ms(started),
        )

    extraction = await provider.generate_structured(
        [_EXTRACTION_PROMPT.format(transcript=transcript)],
        BillExtraction,
        max_output_tokens=2048,
    )
    draft = _normalize_extraction(extraction, customer_name=customer_name)
    return BillExtractionResponse(
        transcript=transcript,
        customer=draft.customer,
        items=draft.items,
        unsupported_mentions=draft.unsupported_mentions,
        total=None,
        total_complete=False,
        whatsapp_text=None,
        provider="gemini",
        latency_ms=_elapsed_ms(started),
    )


async def extract_bill(
    *,
    audio: ValidatedAudio,
    language: str,
    customer_name: str | None,
    provider: BillingProvider,
) -> BillExtractionResponse:
    """Backward-compatible combined transcription and extraction use case."""
    started = time.perf_counter()
    transcript = await provider.transcribe_audio(audio, language)
    return await extract_bill_from_transcript(
        transcript=transcript,
        customer_name=customer_name,
        provider=provider,
        started=started,
    )


async def transcribe_bill_audio(
    *, audio: ValidatedAudio, language: str, provider: BillingProvider
) -> str:
    """Transcribe bill audio as a distinct, observable workflow stage."""
    return (await provider.transcribe_audio(audio, language)).strip()


def confirm_bill(payload: BillConfirmRequest) -> BillConfirmResponse:
    """Recalculate the mechanic-confirmed draft from scratch."""
    customer = _normalize_customer(payload.customer)
    settled = _settle_bill(
        customer,
        payload.items,
        has_unresolved_mentions=bool(payload.unsupported_mentions),
    )
    return BillConfirmResponse(
        items=settled.items,
        subtotal=settled.subtotal,
        total=settled.total,
        total_complete=settled.complete,
        whatsapp_text=settled.whatsapp_text,
    )
