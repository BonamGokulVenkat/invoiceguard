import json
import sqlite3
from datetime import date, timezone
from decimal import Decimal
from pathlib import Path

import pytest

from invoiceguard.models import Invoice
from invoiceguard.repository import Repository

TODAY = date(2026, 1, 1)


def test_snapshot_and_edit(history: Repository, invoice: Invoice) -> None:
    history.initialize()
    edited = invoice.model_dump(mode="json")
    edited.update(invoice_number="0008", tax="0.00000001", total="24.25000001")
    reviewed = Invoice.model_validate_json(json.dumps(edited))
    saved = history.save(invoice, reviewed, False)
    assert not saved.ready
    assert saved.checked_at.tzinfo == timezone.utc
    assert history.get(saved.record_id) == saved
    assert saved.extracted.invoice_number == "0007-A"
    assert saved.reviewed.invoice_number == "0008"
    assert saved.reviewed.tax == Decimal("0.00000001")
    assert history.check(reviewed, TODAY, saved.record_id) == []
    updated = history.save(invoice, reviewed, True, saved.record_id)
    assert updated.ready and updated.record_id == saved.record_id
    assert updated.extracted == invoice
    with sqlite3.connect(history.path) as db:
        rows = db.execute("SELECT extracted, reviewed FROM reviews").fetchall()
    assert len(rows) == 1
    assert json.loads(rows[0][0])["invoice_date"] == "2025-01-15"
    assert json.loads(rows[0][0])["total"] == "26.75"
    assert json.loads(rows[0][1])["tax"] == "0.00000001"


def test_exact_duplicate(history: Repository, invoice: Invoice) -> None:
    first = history.save(invoice, invoice, True)
    assert first.ready
    other = invoice.model_copy()
    other.vendor_name = "  SYNTHETIC  willow\tSupplies  "
    other.invoice_number = " 0007-a "
    other.total = None
    found = history.check(other, TODAY)
    duplicate = next(f for f in found if f.code == "exact_duplicate")
    assert duplicate.match and duplicate.match.record_id == first.record_id
    assert duplicate.match.invoice_number == "0007-A"
    assert duplicate.match.vendor_name == invoice.vendor_name
    assert duplicate.match.total == invoice.total
    saved = history.save(other, other, True)
    assert not saved.ready
    assert history.get(saved.record_id).findings == found
    assert history.check(other, TODAY, saved.record_id) == found


def test_potential_duplicate(history: Repository, invoice: Invoice) -> None:
    first = history.save(invoice, invoice, False)
    invoice.invoice_number = "7-A"
    invoice.total = Decimal("26.7500")
    invoice.currency = " usd "
    result = history.check(invoice, TODAY)
    assert len(result) == 1 and result[0].code == "potential_duplicate"
    assert result[0].match and result[0].match.record_id == first.record_id
    second = history.save(invoice, invoice, True)
    assert not second.ready
    assert history.check(invoice, TODAY, second.record_id) == result


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("vendor_name", "Different Vendor"),
        ("vendor_name", " "),
        ("vendor_name", None),
        ("currency", "EUR"),
        ("currency", None),
        ("invoice_date", None),
        ("invoice_date", date(2025, 1, 14)),
        ("total", None),
        ("total", Decimal("26.751")),
    ],
)
def test_distinct_or_missing_potential_key(
    history: Repository, invoice: Invoice, field: str, value: object
) -> None:
    history.save(invoice, invoice, True)
    invoice.invoice_number = "7-A"
    setattr(invoice, field, value)
    assert not any(f.match for f in history.check(invoice, TODAY))


def test_blank_numbers_never_match(
    history: Repository, invoice: Invoice
) -> None:
    invoice.invoice_number = " "
    invoice.total = None
    saved = history.save(invoice, invoice, False)
    assert not saved.ready
    assert not any(f.match for f in history.check(invoice, TODAY))


def test_recheck_on_save(history: Repository, invoice: Invoice) -> None:
    assert not history.check(invoice, TODAY)
    first = history.save(invoice, invoice, True)
    second = history.save(invoice, invoice, True)
    assert not second.ready
    assert second.findings[0].code == "exact_duplicate"
    assert second.findings[0].match.record_id == first.record_id
    with pytest.raises(sqlite3.IntegrityError):
        history.save(invoice, invoice, True, record_id=999)
    with pytest.raises(sqlite3.IntegrityError):
        history.check(invoice, TODAY, record_id=999)
    assert history.get(first.record_id).ready


def test_bad_database_path(tmp_path: Path, invoice: Invoice) -> None:
    broken = Repository(tmp_path)
    with pytest.raises(sqlite3.Error):
        broken.initialize()
    with pytest.raises(sqlite3.Error):
        broken.check(invoice, TODAY)
    with pytest.raises(sqlite3.Error):
        broken.save(invoice, invoice, True)
