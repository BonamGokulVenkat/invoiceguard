import json
from datetime import date
from decimal import Decimal

import pytest

from invoiceguard.models import Invoice
from invoiceguard.validation import validate_invoice

TODAY = date(2025, 1, 15)


def test_valid_invoice(invoice: Invoice) -> None:
    assert not validate_invoice(invoice, TODAY)


@pytest.mark.parametrize(
    ("field", "value", "code"),
    [
        ("vendor_name", "  ", "missing_vendor"),
        ("vendor_name", None, "missing_vendor"),
        ("invoice_number", "\t ", "missing_number"),
        ("invoice_number", None, "missing_number"),
        ("invoice_date", None, "missing_date"),
        ("invoice_date", "2025-01-16", "future_date"),
        ("due_date", "2025-01-14", "early_due_date"),
        ("currency", "GBP", "unsupported_currency"),
        ("currency", None, "unsupported_currency"),
        ("total", None, "missing_total"),
        ("line_items", None, "missing_lines"),
        ("line_items", [], "missing_lines"),
        ("total", "26.76", None),
        ("total", "26.74", None),
        ("total", "26.7601", "total_mismatch"),
        ("total", "26.7399", "total_mismatch"),
        ("subtotal", "25.01", None),
        ("subtotal", "24.989", "subtotal_mismatch"),
        ("document_title", "CREDIT  Note", "credit_note"),
        ("document_title", "Credit Memo", "credit_note"),
        ("tax", "-1.00", "negative_amount"),
        ("additional_charges", "-1", "negative_amount"),
        ("discount", "-1", "negative_amount"),
        ("total", "-1", "negative_amount"),
    ],
)
def test_headers(
    invoice: Invoice, field: str, value: object, code: str | None
) -> None:
    payload = invoice.model_dump(mode="json")
    payload[field] = value
    checked = Invoice.model_validate_json(json.dumps(payload))
    findings = validate_invoice(checked, TODAY)
    if code is None:
        assert not findings
    else:
        assert any(f.code == code and f.field == field for f in findings)


@pytest.mark.parametrize(
    ("name", "value", "code"),
    [
        ("description", " ", "missing_description"),
        ("quantity", None, "missing_line_value"),
        ("unit_price", None, "missing_line_value"),
        ("line_amount", None, "missing_line_value"),
        ("unit_price", "-10", "negative_amount"),
        ("quantity", "-1", "negative_amount"),
        ("line_amount", "-15", "negative_amount"),
        ("line_amount", "15.010", None),
        ("line_amount", "14.99", None),
        ("line_amount", "15.0101", "line_mismatch"),
    ],
)
def test_item(
    invoice: Invoice, name: str, value: str | None, code: str | None
) -> None:
    payload = invoice.model_dump(mode="json")
    payload["line_items"][0][name] = value
    checked = Invoice.model_validate_json(json.dumps(payload))
    findings = validate_invoice(checked, TODAY)
    if code is None:
        assert not findings
    else:
        assert any(
            f.field == f"line_items[0].{name}" and f.code == code
            for f in findings
        )


def test_optional_values_stay_missing(invoice: Invoice) -> None:
    invoice.tax = invoice.discount = invoice.additional_charges = None
    invoice.subtotal = None
    invoice.total = Decimal("25.00")
    before = invoice.model_dump_json()
    assert not validate_invoice(invoice, TODAY)
    assert invoice.model_dump_json() == before


def test_large_exact_values(invoice: Invoice) -> None:
    assert invoice.line_items
    item = invoice.line_items[0]
    invoice.line_items = [item]
    item.quantity = Decimal("1")
    item.unit_price = Decimal("10000000000000000000000000000.02")
    item.line_amount = Decimal("10000000000000000000000000000.00")
    invoice.tax = invoice.discount = invoice.additional_charges = None
    invoice.subtotal = invoice.total = item.line_amount
    assert [f.code for f in validate_invoice(invoice, TODAY)] == [
        "line_mismatch"
    ]
