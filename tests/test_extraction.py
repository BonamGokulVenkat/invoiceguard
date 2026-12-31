"""Exercise the installed Gemini SDK with an in-memory HTTP response."""

import json
from base64 import b64encode
from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import httpx2
import pytest

from invoiceguard.config import DEFAULT_MODEL
from invoiceguard.extraction import ExtractionError, extract_invoice
from invoiceguard.models import Invoice


@pytest.fixture
def transport(monkeypatch: pytest.MonkeyPatch) -> Mock:
    monkeypatch.setenv("GOOGLE_GENAI_HTTP_CLIENT", "httpx2")
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    monkeypatch.delenv("GEMINI_MODEL", raising=False)
    send = Mock()
    monkeypatch.setattr(httpx2.Client, "send", send)
    return send


def response(text: str) -> httpx2.Response:
    return httpx2.Response(
        200,
        json={"candidates": [
            {"content": {"parts": [{"text": text}]}, "finishReason": "STOP"}
        ]},
    )


@pytest.mark.parametrize(
    "mime", ["application/pdf", "image/png", "image/jpeg"]
)
def test_structured_request(
    transport: Mock, mime: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test-flash")
    payload = dict.fromkeys(Invoice.model_fields)
    payload.update(
        invoice_number="0007-A",
        invoice_date="2026-01-20",
        line_items=[{
            "description": "Synthetic bolts",
            "quantity": "1.5",
            "unit_price": "0.10",
            "line_amount": "0.150",
        }],
        total="1234567890123456.78",
    )
    transport.return_value = response(json.dumps(payload))
    data = b"synthetic document"
    invoice = extract_invoice(data, mime)
    assert invoice.invoice_number == "0007-A"
    assert invoice.invoice_date == date(2026, 1, 20)
    assert invoice.total == Decimal("1234567890123456.78")
    assert invoice.line_items
    assert invoice.line_items[0].quantity == Decimal("1.5")
    assert invoice.model_dump(mode="json") == payload
    transport.assert_called_once()
    request = transport.call_args.args[0]
    assert "gemini-test-flash" in request.url.path
    body = json.loads(request.content)
    assert body["contents"][0]["parts"][0]["inlineData"] == {
        "mime_type": mime,
        "data": b64encode(data).decode(),
    }
    config = body["generationConfig"]
    assert config["responseMimeType"] == "application/json"
    schema = config["responseJsonSchema"]
    assert set(schema["required"]) == set(Invoice.model_fields)
    assert schema["additionalProperties"] is False
    assert "untrusted" in str(body["systemInstruction"])


def test_unreadable_invoice(transport: Mock) -> None:
    payload = dict.fromkeys(Invoice.model_fields)
    transport.return_value = response(json.dumps(payload))
    invoice = extract_invoice(b"synthetic", "image/png")
    assert invoice.model_dump() == payload
    assert DEFAULT_MODEL in transport.call_args.args[0].url.path


@pytest.mark.parametrize(
    ("text", "message"),
    [("", "empty"), ("   ", "empty"), ("private-test-data", "invalid JSON"),
     ("{}", "schema"), ("null", "schema")],
)
def test_bad_response(transport: Mock, text: str, message: str) -> None:
    transport.return_value = response(text)
    with pytest.raises(ExtractionError, match=message):
        extract_invoice(b"synthetic", "application/pdf")


@pytest.mark.parametrize(
    ("code", "message"),
    [(400, "rejected"), (403, "permissions"), (404, "unavailable"),
     (429, "quota"), (503, "unavailable")],
)
def test_api_failure(
    transport: Mock, code: int, message: str, caplog: pytest.LogCaptureFixture
) -> None:
    transport.return_value = httpx2.Response(
        code, json={"error": {"code": code, "message": "private-test-data"}}
    )
    with pytest.raises(ExtractionError, match=message) as caught:
        extract_invoice(b"synthetic", "image/png")
    transport.assert_called_once()
    for private in ("private-test-data", "synthetic-test-value"):
        assert private not in str(caught.value) + caplog.text


def test_timeout(transport: Mock) -> None:
    transport.side_effect = httpx2.ReadTimeout("private-test-data")
    with pytest.raises(ExtractionError, match="connection"):
        extract_invoice(b"synthetic", "image/png")
    transport.assert_called_once()


def test_incomplete_response(transport: Mock) -> None:
    transport.return_value = httpx2.Response(
        200, json={"candidates": [{"finishReason": "MAX_TOKENS"}]}
    )
    with pytest.raises(ExtractionError, match="incomplete"):
        extract_invoice(b"synthetic", "application/pdf")


def test_missing_key(transport: Mock, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(ExtractionError, match="GEMINI_API_KEY"):
        extract_invoice(b"synthetic", "image/png")
    transport.assert_not_called()
