"""Enforce the JSON contract independently of the model provider."""

import json

import pytest
from pydantic import ValidationError

from invoiceguard.models import Invoice, LineItem


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("total", 10.25),
        ("total", "NaN"),
        ("subtotal", "1,000.00"),
        ("tax", "10%"),
        ("invoice_number", 123),
        ("invoice_date", "2026-02-30"),
        ("due_date", "01/02/2026"),
        ("line_items", [{"description": "Incomplete"}]),
        ("approval", "Approved"),
    ],
)
def test_invalid_fields(field: str, value: object) -> None:
    payload = dict.fromkeys(Invoice.model_fields)
    payload[field] = value
    with pytest.raises(ValidationError):
        Invoice.model_validate_json(json.dumps(payload))


def test_missing_amounts_remain_null() -> None:
    payload = dict.fromkeys(Invoice.model_fields)
    payload["line_items"] = [
        {"description": "Test", "quantity": "2", "unit_price": "3.20",
         "line_amount": None}
    ]
    invoice = Invoice.model_validate_json(json.dumps(payload))
    assert invoice.line_items and invoice.line_items[0].line_amount is None
    assert invoice.total is None and invoice.subtotal is None


def test_schema_requests_strings_for_amounts() -> None:
    for model, field in [(Invoice, "total"), (LineItem, "unit_price")]:
        options = model.model_json_schema()["properties"][field]["anyOf"]
        assert {option["type"] for option in options} == {"string", "null"}


def test_legacy_snapshot_loads_without_title() -> None:
    payload = dict.fromkeys(Invoice.model_fields)
    del payload["document_title"]
    invoice = Invoice.model_validate_json(json.dumps(payload))
    assert invoice.document_title is None
