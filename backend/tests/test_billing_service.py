"""Billing service unit tests: Decimal engine, receipts, normalization, settling.

The provider boundary is faked, so no key or network is needed; everything
else (schemas, arithmetic, receipts, completeness rules) runs for real.
"""

import asyncio
from decimal import Decimal

import pytest

from backend.app.billing_models import BillExtraction, BillItemExtraction
from backend.app.media import ValidatedAudio
from backend.app.providers.gemini import ProviderFailure
from backend.app.schemas import BillConfirmRequest
from backend.app.services.billing import (
    UNCLEAR_AUDIO_MENTION,
    _line_total,
    _normalize_extraction,
    _parse_decimal,
    _quantize_money,
    _sum_line_totals,
    confirm_bill,
    extract_bill,
    format_receipt,
)


class FakeBillingProvider:
    """Records calls while returning a canned transcript + extraction."""

    def __init__(self, transcript="Capacitor four hundred fifty rupees", extraction=None):
        self.transcript = transcript
        self.extraction = (
            extraction
            if extraction is not None
            else BillExtraction(
                items=[BillItemExtraction(name="Capacitor", qty="1", unit="piece", unit_price="450.00", kind="part")]
            )
        )
        self.transcribe_calls = []
        self.generate_calls = []

    async def transcribe_audio(self, audio, language):
        self.transcribe_calls.append((audio, language))
        return self.transcript

    async def generate_structured(self, contents, response_model, *, max_output_tokens=512):
        self.generate_calls.append((contents, response_model, max_output_tokens))
        return self.extraction


def item_raw(name="Capacitor", qty="1", unit="piece", unit_price="250.00", kind="part"):
    return BillItemExtraction(name=name, qty=qty, unit=unit, unit_price=unit_price, kind=kind)


def audio() -> ValidatedAudio:
    return ValidatedAudio(data=b"wav-bytes", duration_seconds=1.0)


# --------------------------------------------------------------------- money
@pytest.mark.parametrize(
    ("qty", "unit_price", "expected"),
    [
        ("1", "10.01", "10.01"),
        ("2", "10.01", "20.02"),
        ("1.5", "10.01", "15.02"),   # 15.015 rounds half-up to 15.02
        ("0.125", "100.00", "12.50"),
        ("1", "0.00", "0.00"),      # an explicit free item stays 0.00
        ("2.5", "40.00", "100.00"),
    ],
)
def test_line_total_quantizes_half_up(qty, unit_price, expected):
    assert _line_total(qty, unit_price) == expected


def test_line_totals_sum_exactly():
    totals = [_line_total("2", "150.00"), _line_total("1", "1200.00"), _line_total("1", "500.00")]
    assert _sum_line_totals(totals) == "2000.00"


def test_sum_is_decimal_not_float():
    assert _sum_line_totals(["0.1"] * 10) == "1.00"  # float would accumulate error


def test_parse_decimal_rejects_unsafe_strings():
    for value in ("NaN", "Infinity", "abc", "", "1e3", "1E3", None, 1.5):
        with pytest.raises(ValueError):
            _parse_decimal(value)


def test_quantize_money_rejects_overflow():
    with pytest.raises(ValueError):
        _quantize_money(Decimal("1000000000001"))
    with pytest.raises(ValueError):
        _line_total("999999999999", "999")


def test_quantize_money_half_up_documented_rule():
    assert _quantize_money(Decimal("2.005")) == Decimal("2.01")
    assert _quantize_money(Decimal("2.004")) == Decimal("2.00")


# ------------------------------------------------------------------ receipts
class _Item:
    def __init__(self, name, qty, unit, unit_price, line_total):
        self.name = name
        self.qty = qty
        self.unit = unit
        self.unit_price = unit_price
        self.line_total = line_total


def test_complete_receipt_matches_documented_format():
    receipt = format_receipt(
        "Ramesh Kumar",
        [_Item("Capacitor", "1", "piece", "450.00", "450.00"),
         _Item("Labour", "1", "job", "300.00", "300.00")],
        "750.00",
    )
    assert receipt == (
        "Ustaad AI · Service bill\n"
        "Customer: Ramesh Kumar\n"
        "\n"
        "Items:\n"
        "• Capacitor — 1 piece × ₹450.00 = ₹450.00\n"
        "• Labour — 1 job × ₹300.00 = ₹300.00\n"
        "\n"
        "Total: ₹750.00\n"
        "(No GST included)"
    )


def test_blank_customer_is_omitted():
    receipt = format_receipt(
        "   ",
        [_Item("Wire", "2", "metre", "150.00", "300.00")],
        "300.00",
    )
    assert "Customer" not in receipt
    assert receipt.startswith("Ustaad AI · Service bill\n\nItems:")


def test_newlines_and_control_chars_stay_on_one_line():
    receipt = format_receipt(
        "Ra\nmesh\x00",
        [_Item("Cap\nacitor", "1", "piece", "10.00", "10.00")],
        "10.00",
    )
    lines = receipt.split("\n")
    assert lines[1] == "Customer: Ra mesh"
    assert lines[4] == "• Cap acitor — 1 piece × ₹10.00 = ₹10.00"
    assert sum(1 for line in lines if line.startswith("Total:")) == 1  # no injected lines


def test_receipt_total_is_the_formatted_backend_total():
    receipt = format_receipt(None, [_Item("Sensor", "1", "piece", "450.00", "450.00")], "450.00")
    assert "Total: ₹450.00" in receipt


def test_receipt_never_claims_payment():
    receipt = format_receipt(
        "Sharma", [_Item("Fan motor", "1", "piece", "1800.00", "1800.00")], "1800.00"
    )
    assert "paid" not in receipt.lower()
    assert "GST included" in receipt  # the required no-GST note


def test_unicode_names_survive_untouched():
    receipt = format_receipt(
        "रमेश कुमार", [_Item("केबल", "2", "metre", "150.00", "300.00")], "300.00"
    )
    assert "रमेश कुमार" in receipt
    assert "केबल" in receipt


# -------------------------------------------------------------- normalizing
def test_valid_extraction_is_normalized_through_frozen_schema():
    draft = _normalize_extraction(
        BillExtraction(items=[item_raw(name=" Capacitor ", qty="2", unit_price="250.5")]),
        customer_name=None,
    )
    item = draft.items[0]
    assert (item.name, item.qty, item.unit_price) == ("Capacitor", "2", "250.50")
    assert item.needs_confirmation is False


def test_null_price_keeps_needs_confirmation_true():
    draft = _normalize_extraction(
        BillExtraction(items=[item_raw(unit_price=None)]), customer_name=None
    )
    assert draft.items[0].unit_price is None
    assert draft.items[0].needs_confirmation is True


@pytest.mark.parametrize(
    "item",
    [
        item_raw(qty="abc"),
        item_raw(qty="1.2345"),
        item_raw(unit_price="-5.00"),
        item_raw(unit_price="10.005"),
        item_raw(name="   "),
        item_raw(name="x" * 101),
    ],
)
def test_invalid_model_items_reject_the_extraction(item):
    with pytest.raises(ProviderFailure) as excinfo:
        _normalize_extraction(BillExtraction(items=[item]), customer_name=None)
    assert excinfo.value.code == "MODEL_BAD_OUTPUT"
    assert excinfo.value.status_code == 502


def test_model_customer_over_80_chars_rejects_the_extraction():
    with pytest.raises(ProviderFailure):
        _normalize_extraction(
            BillExtraction(items=[], customer="x" * 81), customer_name=None
        )


def test_supplied_customer_name_takes_precedence_over_extracted():
    draft = _normalize_extraction(
        BillExtraction(items=[], customer="Model Guessed"),
        customer_name="  Ramesh Kumar  ",
    )
    assert draft.customer == "Ramesh Kumar"


def test_extracted_customer_is_used_when_no_name_supplied():
    draft = _normalize_extraction(
        BillExtraction(items=[], customer="Sharma ji"), customer_name=None
    )
    assert draft.customer == "Sharma ji"


def test_exact_duplicate_mentions_are_preserved_and_flagged():
    draft = _normalize_extraction(
        BillExtraction(items=[item_raw(), item_raw(), item_raw(name="Wire", unit_price=None)]),
        customer_name=None,
    )
    assert len(draft.items) == 3
    assert len(draft.unsupported_mentions) == 1
    assert "Possible duplicate line item" in draft.unsupported_mentions[0]


def test_duplicate_detection_normalizes_equivalent_decimal_quantities():
    draft = _normalize_extraction(
        BillExtraction(items=[item_raw(qty="1"), item_raw(qty="1.0")]),
        customer_name=None,
    )
    assert len(draft.items) == 2
    assert any("Possible duplicate line item" in note for note in draft.unsupported_mentions)


def test_non_identical_repeated_items_are_preserved():
    draft = _normalize_extraction(
        BillExtraction(items=[item_raw(qty="1"), item_raw(qty="2")]), customer_name=None
    )
    assert [item.qty for item in draft.items] == ["1", "2"]


def test_unsupported_mentions_are_trimmed_and_kept():
    draft = _normalize_extraction(
        BillExtraction(items=[], unsupported_mentions=["  Discount mentioned  ", ""]),
        customer_name=None,
    )
    assert draft.unsupported_mentions == ["Discount mentioned"]


# ----------------------------------------------------------------- settling
def _confirm(items, customer="Ramesh Kumar", unsupported_mentions=None):
    return confirm_bill(
        BillConfirmRequest(
            customer=customer,
            items=items,
            unsupported_mentions=unsupported_mentions or [],
        )
    )


def _draft_item(**overrides):
    base = {"name": "Capacitor", "qty": "1", "unit": "piece", "unit_price": "250.00", "kind": "part"}
    base.update(overrides)
    return base


def test_confirmation_recalculates_totals_and_generates_receipt():
    body = _confirm(
        [
            _draft_item(qty="1.5", unit_price="10.01"),
            _draft_item(name="Labour", qty="1", unit="job", unit_price="300.00", kind="labour"),
        ]
    )
    assert body.items[0].line_total == "15.02"
    assert body.items[1].line_total == "300.00"
    assert body.subtotal == "315.02"
    assert body.total == "315.02"
    assert body.total_complete is True
    assert body.whatsapp_text.startswith("Ustaad AI · Service bill")
    assert "Total: ₹315.02" in body.whatsapp_text


def test_unresolved_mentions_withhold_all_aggregate_totals_and_receipt():
    body = _confirm(
        [_draft_item()],
        unsupported_mentions=["A possible extra charge was mentioned."],
    )
    assert body.items[0].line_total == "250.00"
    assert (body.subtotal, body.total, body.whatsapp_text) == (None, None, None)
    assert body.total_complete is False


def test_incomplete_confirmation_withholds_all_totals():
    body = _confirm([_draft_item(unit_price=None)])
    assert body.items[0].needs_confirmation is True
    assert body.items[0].line_total is None
    assert (body.subtotal, body.total, body.whatsapp_text) == (None, None, None)
    assert body.total_complete is False


def test_zero_price_explicit_free_item_is_complete():
    body = _confirm([_draft_item(unit_price="0.00")])
    assert body.items[0].needs_confirmation is False
    assert body.total == "0.00"
    assert body.total_complete is True
    assert "Total: ₹0.00" in body.whatsapp_text


def test_blank_customer_is_normalized_to_none():
    body = _confirm([_draft_item()], customer="   ")
    assert "Customer" not in body.whatsapp_text


def test_confirmation_overflow_raises_value_error():
    with pytest.raises(ValueError):
        _confirm([_draft_item(qty="2", unit_price="999999999999.99")])


# ---------------------------------------------------------------- extraction
def test_extract_bill_returns_reviewable_draft_without_totals_or_receipt():
    provider = FakeBillingProvider()
    response = asyncio.run(
        extract_bill(audio=audio(), language="hinglish", customer_name=None, provider=provider)
    )
    assert response.transcript == "Capacitor four hundred fifty rupees"
    assert response.items[0].unit_price == "450.00"
    assert response.items[0].needs_confirmation is False
    assert response.total is None
    assert response.total_complete is False
    assert response.whatsapp_text is None
    assert response.provider == "gemini"
    assert isinstance(response.latency_ms, int) and response.latency_ms >= 0


def test_extract_bill_draft_passes_language_and_transcript_to_provider():
    provider = FakeBillingProvider(transcript="केपेसिटर लगाया")
    asyncio.run(
        extract_bill(audio=audio(), language="hi", customer_name=None, provider=provider)
    )
    assert provider.transcribe_calls[0][1] == "hi"
    contents, response_model, max_output_tokens = provider.generate_calls[0]
    assert "केपेसिटर लगाया" in contents[0]          # transcript inside the prompt
    assert response_model is BillExtraction
    assert max_output_tokens == 2048               # room for long bills


def test_unintelligible_recording_fails_safe_without_extraction_call():
    provider = FakeBillingProvider(transcript="   ")
    response = asyncio.run(
        extract_bill(
            audio=audio(), language="hinglish", customer_name="Ramesh", provider=provider
        )
    )
    assert response.transcript == ""
    assert response.items == []
    assert response.customer == "Ramesh"
    assert response.unsupported_mentions == [UNCLEAR_AUDIO_MENTION]
    assert (response.total, response.total_complete, response.whatsapp_text) == (None, False, None)
    assert provider.generate_calls == []


def test_model_extraction_with_missing_price_yields_incomplete_draft():
    provider = FakeBillingProvider(
        extraction=BillExtraction(items=[item_raw(name="Contactor", unit_price=None)])
    )
    response = asyncio.run(
        extract_bill(audio=audio(), language="hinglish", customer_name=None, provider=provider)
    )
    assert response.items[0].needs_confirmation is True
    assert response.total is None
    assert response.total_complete is False
    assert response.whatsapp_text is None
