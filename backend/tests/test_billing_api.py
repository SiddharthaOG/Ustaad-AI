"""Billing API tests: B01-B20 mandatory scenarios plus edge cases.

Both routes run end-to-end over ASGI. The shared provider boundary is faked
through `app.state.gemini_provider` (the same seam the diagnosis tests use),
so CI needs no live key; media validation, routing, schemas and all
financial arithmetic are real.
"""

import struct

import httpx
import pytest

from backend.app.billing_models import BillExtraction, BillItemExtraction
from backend.app.main import app
from backend.app.providers.gemini import ProviderFailure


def api_request(method: str, path: str, **kwargs):
    import asyncio

    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://test",
        ) as client:
            return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def make_wav(seconds: float = 1.0) -> bytes:
    sample_rate = 16_000
    audio = b"\x00\x01" * int(sample_rate * seconds)
    fmt = struct.pack("<HHIIHH", 1, 1, sample_rate, 32_000, 2, 16)
    body = b"fmt " + struct.pack("<I", len(fmt)) + fmt
    body += b"data" + struct.pack("<I", len(audio)) + audio
    return b"RIFF" + struct.pack("<I", len(body) + 4) + b"WAVE" + body


class FakeBillingProvider:
    """Configurable transcript + extraction, recording provider calls."""

    def __init__(self, transcript, extraction, error=None):
        self.transcript = transcript
        self.extraction = extraction
        self.error = error
        self.transcribe_calls = []
        self.generate_calls = []

    async def transcribe_audio(self, audio, language):
        self.transcribe_calls.append((audio, language))
        if self.error is not None:
            raise self.error
        return self.transcript

    async def generate_structured(self, contents, response_model, *, max_output_tokens=512):
        self.generate_calls.append((contents, response_model))
        if self.error is not None:
            raise self.error
        return self.extraction


def item_raw(name="Capacitor", qty="1", unit="piece", unit_price="250.00", kind="part"):
    return BillItemExtraction(name=name, qty=qty, unit=unit, unit_price=unit_price, kind=kind)


def extraction(items=None, customer=None, mentions=None) -> BillExtraction:
    return BillExtraction(
        customer=customer,
        items=items if items is not None else [],
        unsupported_mentions=mentions or [],
    )


def use_provider(monkeypatch, provider: FakeBillingProvider) -> FakeBillingProvider:
    monkeypatch.setattr(app.state, "gemini_provider", provider, raising=False)
    return provider


def post_bill(wav: bytes, data=None):
    return api_request(
        "POST",
        "/api/bill",
        data=data or {},
        files={"audio": ("clip.wav", wav, "audio/wav")},
    )


def post_confirm(payload: dict):
    return api_request("POST", "/api/bill/confirm", json=payload)


def confirm_payload(items, customer="Ramesh Kumar", **extra):
    payload = {"customer": customer, "items": items, "unsupported_mentions": []}
    payload.update(extra)
    return payload


def confirm_item(name="Capacitor", qty="1", unit="piece", unit_price="250.00", kind="part"):
    return {"name": name, "qty": qty, "unit": unit, "unit_price": unit_price, "kind": kind}


def test_staged_transcription_then_extraction_round_trip(monkeypatch):
    provider = use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Capacitor lagaya, price chaar sau pachaas, labour teen sau",
            extraction(items=[
                item_raw(name="Capacitor", unit_price="450.00"),
                item_raw(name="Labour", unit="job", unit_price="300.00", kind="labour"),
            ]),
        ),
    )
    transcription = api_request(
        "POST", "/api/bill/transcribe", data={"lang": "hinglish"},
        files={"audio": ("clip.wav", make_wav(), "audio/wav")},
    )
    assert transcription.status_code == 200
    assert transcription.json()["transcript"] == provider.transcript
    assert transcription.json()["provider"] == "gemini"
    assert len(provider.transcribe_calls) == 1

    extracted = api_request(
        "POST", "/api/bill/extract",
        json={"transcript": transcription.json()["transcript"], "customer_name": "Ramesh"},
    )
    assert extracted.status_code == 200
    body = extracted.json()
    assert [line["name"] for line in body["items"]] == ["Capacitor", "Labour"]
    assert body["customer"] == "Ramesh"
    assert body["total"] is None and body["whatsapp_text"] is None
    assert len(provider.generate_calls) == 1


def test_staged_extraction_rejects_blank_transcript():
    response = api_request("POST", "/api/bill/extract", json={"transcript": "   "})
    assert response.status_code == 400


# ---------------------------------------------------------------- B01-B04
def test_b01_one_part_with_explicit_price(monkeypatch):
    spy = use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Capacitor four hundred fifty rupees",
            extraction(items=[item_raw(name="Capacitor", unit_price="450.00")]),
        ),
    )
    response = post_bill(make_wav())
    assert response.status_code == 200
    body = response.json()
    assert body["transcript"] == "Capacitor four hundred fifty rupees"
    assert body["items"] == [
        {
            "name": "Capacitor",
            "qty": "1",
            "unit": "piece",
            "unit_price": "450.00",
            "kind": "part",
            "needs_confirmation": False,
        }
    ]
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None
    assert body["provider"] == "gemini"
    assert isinstance(body["latency_ms"], int) and body["latency_ms"] >= 0
    assert spy.transcribe_calls[0][0].sample_rate == 16_000


def test_b02_multiple_parts_are_separate_line_items(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Connector eighty, sensor three fifty",
            extraction(
                items=[
                    item_raw(name="Connector", unit_price="80.00"),
                    item_raw(name="Sensor", unit_price="350.00"),
                ]
            ),
        ),
    )
    body = post_bill(make_wav()).json()
    assert [item["name"] for item in body["items"]] == ["Connector", "Sensor"]
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


def test_b03_quantities_are_preserved(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Do capacitor lagaye, ek ek sau pachaas ka",
            extraction(items=[item_raw(name="Capacitor", qty="2", unit_price="150.00")]),
        ),
    )
    body = post_bill(make_wav()).json()
    assert body["items"][0]["qty"] == "2"
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


def test_b04_labour_is_represented_exactly_once(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "PCB replace kiya two thousand five hundred, labour four hundred",
            extraction(
                items=[
                    item_raw(name="PCB", unit_price="2500.00"),
                    item_raw(name="Labour", qty="1", unit="job", unit_price="400.00", kind="labour"),
                ]
            ),
        ),
    )
    body = post_bill(make_wav()).json()
    labour_lines = [item for item in body["items"] if item["kind"] == "labour"]
    assert len(labour_lines) == 1
    assert labour_lines[0]["name"] == "Labour"
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


# ---------------------------------------------------------------- B05-B06
def test_b05_unknown_price_needs_confirmation_and_total_is_null(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Contactor badla, price baad mein confirm karunga",
            extraction(items=[item_raw(name="Contactor", unit_price=None)]),
        ),
    )
    body = post_bill(make_wav()).json()
    assert body["items"][0]["unit_price"] is None
    assert body["items"][0]["needs_confirmation"] is True
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


def test_b06_known_price_kept_unknown_keeps_total_null(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Wire dedh sau, switch dhai sau, labour saadhe teen sau",
            extraction(
                items=[
                    item_raw(name="Wire", unit_price="150.00"),
                    item_raw(name="Switch", unit_price=None),
                ]
            ),
        ),
    )
    body = post_bill(make_wav()).json()
    known = next(item for item in body["items"] if item["name"] == "Wire")
    unknown = next(item for item in body["items"] if item["name"] == "Switch")
    assert known["unit_price"] == "150.00"
    assert unknown["needs_confirmation"] is True
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


# ------------------------------------------------------- B07-B09, B10-B11
def test_b07_price_supplied_during_confirmation_recomputes_total():
    response = post_confirm(
        confirm_payload(
            [
                confirm_item(unit_price=None),
                confirm_item(name="Labour", qty="1", unit="job", unit_price="300.00", kind="labour"),
            ]
        )
    )
    assert response.status_code == 200
    assert response.json()["total"] is None
    # After the mechanic supplies the missing price, the total is recomputed.
    response = post_confirm(
        confirm_payload(
            [
                confirm_item(unit_price="450.00"),
                confirm_item(name="Labour", qty="1", unit="job", unit_price="300.00", kind="labour"),
            ]
        )
    )
    body = response.json()
    assert body["items"][0]["line_total"] == "450.00"
    assert body["total"] == "750.00"
    assert body["total_complete"] is True


def test_b08_corrected_price_is_used():
    assert post_confirm(confirm_payload([confirm_item(unit_price="250.00")])).json()["total"] == "250.00"
    assert post_confirm(confirm_payload([confirm_item(unit_price="450.00")])).json()["total"] == "450.00"


def test_b09_corrected_quantity_is_used():
    body = post_confirm(confirm_payload([confirm_item(qty="2", unit_price="150.00")])).json()
    assert body["items"][0]["line_total"] == "300.00"
    body = post_confirm(confirm_payload([confirm_item(qty="3", unit_price="150.00")])).json()
    assert body["items"][0]["line_total"] == "450.00"


def test_b10_negative_price_is_rejected():
    response = post_confirm(confirm_payload([confirm_item(unit_price="-5.00")]))
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_b11_zero_or_negative_quantity_is_rejected():
    for qty in ("0", "-1"):
        response = post_confirm(confirm_payload([confirm_item(qty=qty)]))
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_REQUEST"


# ------------------------------------------------------- B12-B13, B14-B16
def test_b12_ambiguous_name_becomes_a_mention_not_a_guess(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Kuch ek part lagaya tha, kaunsa tha pata nahi",
            extraction(mentions=["Part name was unclear; mechanic must confirm."]),
        ),
    )
    body = post_bill(make_wav()).json()
    assert body["items"] == []
    assert body["unsupported_mentions"] == ["Part name was unclear; mechanic must confirm."]
    assert body["total"] is None


def test_b13_unintelligible_recording_fails_safe(monkeypatch):
    spy = use_provider(monkeypatch, FakeBillingProvider("", extraction()))
    body = post_bill(make_wav()).json()
    assert body["transcript"] == ""
    assert body["items"] == []
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None
    assert body["unsupported_mentions"] == [
        "The recording was not clear enough to identify a bill."
    ]
    assert spy.generate_calls == []  # no extraction on an empty transcript


@pytest.mark.parametrize("lang", ["hi", "hinglish", "en"])
def test_b14_b15_b16_language_is_passed_to_the_provider(monkeypatch, lang):
    transcripts = {
        "hi": "केपेसिटर लगाया चार सौ पचास रुपया",
        "hinglish": "Capacitor lagaya, four fifty",
        "en": "Replaced one capacitor for four hundred fifty rupees",
    }
    spy = use_provider(
        monkeypatch,
        FakeBillingProvider(
            transcripts[lang], extraction(items=[item_raw(unit_price="450.00")])
        ),
    )
    body = post_bill(make_wav(), data={"lang": lang}).json()
    assert spy.transcribe_calls[0][1] == lang
    assert spy.generate_calls[0][1] is BillExtraction
    assert body["transcript"] == transcripts[lang]


def test_b15_default_language_is_hinglish(monkeypatch):
    spy = use_provider(monkeypatch, FakeBillingProvider("Capacitor lagaya", extraction()))
    post_bill(make_wav())
    assert spy.transcribe_calls[0][1] == "hinglish"


# ---------------------------------------------------------------- B17-B18
def test_b17_decimal_arithmetic_is_exact():
    body = post_confirm(confirm_payload([confirm_item(qty="1.5", unit_price="10.01")])).json()
    assert body["items"][0]["line_total"] == "15.02"
    assert body["total"] == "15.02"
    body = post_confirm(confirm_payload([confirm_item(qty="0.125", unit_price="100.00")])).json()
    assert body["items"][0]["line_total"] == "12.50"


def test_b18_repeated_identical_mentions_are_preserved_and_flagged(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "Capacitor lagaya. Capacitor lagaya.",
            extraction(items=[item_raw(), item_raw()]),
        ),
    )
    body = post_bill(make_wav()).json()
    assert len(body["items"]) == 2
    assert any("Possible duplicate line item" in mention for mention in body["unsupported_mentions"])
    assert body["total"] is None
    assert body["whatsapp_text"] is None


# ---------------------------------------------------------------- B19-B20
def test_b19_incomplete_bill_has_no_receipt():
    body = post_confirm(confirm_payload([confirm_item(unit_price=None)])).json()
    assert body["items"][0]["needs_confirmation"] is True
    assert body["items"][0]["line_total"] is None
    assert body["subtotal"] is None
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


def test_unresolved_mentions_block_totals_and_receipt():
    body = post_confirm(
        confirm_payload(
            [confirm_item(unit_price="250.00")],
            unsupported_mentions=["Discount was mentioned but not resolved."],
        )
    ).json()
    assert body["items"][0]["line_total"] == "250.00"
    assert body["subtotal"] is None
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None


def test_b20_complete_bill_receipt_matches_documented_format():
    body = post_confirm(
        confirm_payload(
            [
                confirm_item(name="Capacitor", unit_price="450.00"),
                confirm_item(
                    name="Labour", qty="1", unit="job", unit_price="300.00", kind="labour"
                ),
            ]
        )
    ).json()
    assert body["subtotal"] == "750.00"
    assert body["total"] == "750.00"
    assert body["total_complete"] is True
    assert body["whatsapp_text"] == (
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


# ------------------------------------------------------- request validation
def test_missing_audio_field_is_rejected():
    response = api_request("POST", "/api/bill", data={"lang": "hi"})
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


def test_unsupported_language_is_rejected():
    response = post_bill(make_wav(), data={"lang": "spanish"})
    assert response.status_code == 400


def test_overlong_customer_name_is_rejected():
    response = post_bill(make_wav(), data={"customer_name": "x" * 81})
    assert response.status_code == 400


def test_wrong_audio_media_type_is_unsupported():
    response = api_request(
        "POST",
        "/api/bill",
        data={"lang": "hi"},
        files={"audio": ("clip.mp3", make_wav(), "audio/mpeg")},
    )
    assert response.status_code == 415
    error = response.json()["error"]
    assert error["code"] == "UNSUPPORTED_MEDIA_TYPE"
    assert error["request_id"] == response.headers["x-request-id"]


def test_non_ripped_audio_bytes_are_invalid():
    response = post_bill(b"ID3" + b"\x00" * 40)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "AUDIO_INVALID"


def test_invalid_wav_parameters_are_rejected():
    wav = make_wav()
    stereo = struct.pack("<HHIIHH", 1, 2, 16_000, 64_000, 4, 16)
    broken = wav.replace(struct.pack("<HHIIHH", 1, 1, 16_000, 32_000, 2, 16), stereo)
    response = post_bill(broken)
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "AUDIO_INVALID"


def test_oversized_upload_is_too_large():
    response = post_bill(b"\x00" * (2 * 1024 * 1024 + 1))
    assert response.status_code == 413
    assert response.json()["error"]["code"] == "FILE_TOO_LARGE"


def test_confirm_empty_item_list_is_rejected():
    response = post_confirm(confirm_payload([]))
    assert response.status_code == 400


def test_confirm_too_many_items_is_rejected():
    items = [confirm_item(name=f"Part {i}") for i in range(51)]
    response = post_confirm(confirm_payload(items))
    assert response.status_code == 400


def test_confirm_unexpected_top_level_field_is_rejected():
    response = post_confirm(confirm_payload([confirm_item()], total="1.00"))
    assert response.status_code == 400


def test_confirm_client_supplied_line_total_is_rejected():
    response = post_confirm(confirm_payload([dict(confirm_item(), line_total="1.00")]))
    assert response.status_code == 400


def test_confirm_client_supplied_needs_confirmation_is_rejected():
    response = post_confirm(confirm_payload([dict(confirm_item(), needs_confirmation=False)]))
    assert response.status_code == 400


@pytest.mark.parametrize(
    "price", ["10.005", "1e3", "NaN", "Infinity", "-0.01", "10,00", " 10.00 "]
)
def test_confirm_malformed_prices_are_rejected(price):
    response = post_confirm(confirm_payload([confirm_item(unit_price=price)]))
    assert response.status_code == 400


@pytest.mark.parametrize("qty", ["1.2345", "abc", "0", "-2", "NaN"])
def test_confirm_malformed_quantities_are_rejected(qty):
    response = post_confirm(confirm_payload([confirm_item(qty=qty)]))
    assert response.status_code == 400


def test_confirm_overflow_is_rejected():
    response = post_confirm(
        confirm_payload([confirm_item(qty="2", unit_price="999999999999.99")])
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "INVALID_REQUEST"


# ------------------------------------------------------------ provider edge
def test_provider_not_configured_returns_clean_503(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delattr(app.state, "gemini_provider", raising=False)
    response = post_bill(make_wav())
    assert response.status_code == 503
    error = response.json()["error"]
    assert error["code"] == "MODEL_ERROR"
    assert "GEMINI_API_KEY" in error["message"]


def test_provider_timeout_returns_model_timeout(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "",
            extraction(),
            error=ProviderFailure(
                "MODEL_TIMEOUT", "The AI service took too long. Please try again.", 504
            ),
        ),
    )
    response = post_bill(make_wav())
    assert response.status_code == 504
    assert response.json()["error"]["code"] == "MODEL_TIMEOUT"


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("RATE_LIMITED", 429),
        ("MODEL_BAD_OUTPUT", 502),
        ("MODEL_ERROR", 503),
    ],
)
def test_provider_failures_map_to_their_status_codes(monkeypatch, code, status):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "", extraction(), error=ProviderFailure(code, "provider failed", status)
        ),
    )
    response = post_bill(make_wav())
    assert response.status_code == status
    assert response.json()["error"]["code"] == code


def test_model_output_rejected_by_the_frozen_schemas(monkeypatch):
    # The provider boundary is schema-validated; a transcript the service
    # cannot normalize (e.g. quantities like "abc") must fail safely as 502.
    provider = FakeBillingProvider("Capacitor lagaya", extraction())

    async def returning_invalid_item(contents, response_model, *, max_output_tokens=512):
        return BillExtraction(
            items=[BillItemExtraction(name="C", qty="abc", unit="piece", unit_price="1.00", kind="part")]
        )

    provider.generate_structured = returning_invalid_item
    use_provider(monkeypatch, provider)
    response = post_bill(make_wav())
    assert response.status_code == 502
    assert response.json()["error"]["code"] == "MODEL_BAD_OUTPUT"


# ---------------------------------------------------------------- behaviour
def test_zero_price_explicit_free_item_is_complete():
    body = post_confirm(confirm_payload([confirm_item(unit_price="0.00")])).json()
    assert body["items"][0]["needs_confirmation"] is False
    assert body["total"] == "0.00"
    assert body["total_complete"] is True
    assert "Total: ₹0.00" in body["whatsapp_text"]


def test_unicode_customer_and_items_are_preserved(monkeypatch):
    use_provider(
        monkeypatch,
        FakeBillingProvider(
            "केपेसिटर लगाया",
            extraction(
                items=[item_raw(name="केपेसिटर", unit_price="450.00")], customer="रमेश कुमार"
            ),
        ),
    )
    body = post_bill(make_wav(), data={"lang": "hi"}).json()
    assert body["customer"] == "रमेश कुमार"
    assert body["items"][0]["name"] == "केपेसिटर"
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None

def test_newlines_in_confirmed_names_are_sanitized_in_receipt():
    body = post_confirm(
        confirm_payload(
            [confirm_item(name="Cap\nacitor", unit_price="10.00")], customer="Ra\nmesh"
        )
    ).json()
    receipt_lines = body["whatsapp_text"].split("\n")
    assert receipt_lines[1] == "Customer: Ra mesh"
    assert "Cap acitor" in receipt_lines[4]
    assert len(receipt_lines) == 8  # no injected lines


def test_request_ids_are_present_on_success_and_failure():
    success = post_confirm(confirm_payload([confirm_item()]))
    assert success.status_code == 200
    assert success.headers["x-request-id"]
    failure = post_confirm(confirm_payload([confirm_item(qty="0")]))
    error = failure.json()["error"]
    assert error["request_id"] == failure.headers["x-request-id"]


def test_model_customer_is_never_invented_from_noise(monkeypatch):
    # The structured schema has no needs_confirmation/total fields at all, so
    # the model cannot supply arithmetic or flags; extraction stays candidate-only.
    provider = FakeBillingProvider("Labour teen sau", extraction(items=[
        item_raw(name="Labour", qty="1", unit="job", unit_price="300.00", kind="labour")
    ]))
    use_provider(monkeypatch, provider)
    body = post_bill(make_wav()).json()
    assert body["customer"] is None
    assert body["total"] is None
    assert body["total_complete"] is False
    assert body["whatsapp_text"] is None
    assert set(body["items"][0]) == {
        "name", "qty", "unit", "unit_price", "kind", "needs_confirmation"
    }
