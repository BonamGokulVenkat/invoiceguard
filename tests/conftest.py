"""Synthetic review fixtures with per-test history."""

from pathlib import Path

import pytest

from invoiceguard.models import Invoice
from invoiceguard.repository import Repository


@pytest.fixture
def history(tmp_path: Path) -> Repository:
    repository = Repository(tmp_path / "reviews.sqlite3")
    repository.initialize()
    return repository


@pytest.fixture
def invoice() -> Invoice:
    return Invoice.model_validate_json("""
        {
            "document_title": "Invoice",
            "vendor_name": "Synthetic Willow Supplies",
            "invoice_number": "0007-A",
            "invoice_date": "2025-01-15",
            "due_date": null,
            "currency": "USD",
            "line_items": [
                {"description": "Test folders", "quantity": "1.5",
                 "unit_price": "10.00", "line_amount": "15.00"},
                {"description": "Test paper", "quantity": "2",
                 "unit_price": "5.00", "line_amount": "10.00"}
            ],
            "subtotal": "25.00",
            "tax": "2.50",
            "discount": "1.00",
            "additional_charges": "0.25",
            "total": "26.75"
        }
    """)
