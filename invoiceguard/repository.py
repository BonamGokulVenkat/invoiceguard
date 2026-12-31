"""Local SQLite review history for synthetic documents."""

import json
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from pydantic import BaseModel

from invoiceguard.models import Invoice
from invoiceguard.validation import (
    Finding,
    Match,
    normalize,
    ready_for_approval,
    validate_invoice,
)

DEFAULT_PATH = Path("invoiceguard.sqlite3")


class Review(BaseModel):
    record_id: int
    extracted: Invoice
    reviewed: Invoice
    findings: list[Finding]
    confirmed: bool
    checked_at: datetime

    @property
    def ready(self) -> bool:
        return ready_for_approval(self.findings, self.confirmed)


def decimal_text(amount: Decimal) -> str:
    """Plain, scale-independent text without context rounding."""
    if not amount:
        return "0"
    text = format(amount, "f")
    return text.rstrip("0").rstrip(".") if "." in text else text


def snapshot(invoice: Invoice) -> str:
    """Serialize exact decimal text and ISO dates for strict JSON reload."""
    def encode(value: Decimal | date) -> str:
        if isinstance(value, Decimal):
            return decimal_text(value)
        return value.isoformat()

    return json.dumps(invoice.model_dump(), default=encode)


class Repository:
    def __init__(self, path: Path = DEFAULT_PATH) -> None:
        self.path = path

    def initialize(self) -> None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY,
                    extracted TEXT NOT NULL,
                    reviewed TEXT NOT NULL,
                    findings TEXT NOT NULL,
                    confirmed INTEGER NOT NULL,
                    checked_at TEXT NOT NULL,
                    vendor_key TEXT,
                    number_key TEXT,
                    total_key TEXT,
                    currency_key TEXT,
                    invoice_date TEXT
                )
            """)

    def _duplicates(
        self, db: sqlite3.Connection, invoice: Invoice, record_id: int | None
    ) -> list[Finding]:
        vendor = normalize(invoice.vendor_name)
        number = normalize(invoice.invoice_number)
        currency = normalize(invoice.currency)
        if not vendor:
            return []
        total = (
            decimal_text(invoice.total) if invoice.total is not None else None
        )
        issued = invoice.invoice_date
        rows = db.execute(
            """
            SELECT id, reviewed, number_key = ? AS exact_match
            FROM reviews
            WHERE vendor_key = ? AND id IS NOT ? AND (
                number_key = ? OR
                (total_key = ? AND currency_key = ? AND invoice_date = ?)
            )
            ORDER BY id
            """,
            (number or None, vendor, record_id, number or None, total,
             currency or None, issued.isoformat() if issued else None),
        )
        findings = []
        for matched_id, saved, exact in rows:
            prior = Invoice.model_validate_json(saved)
            match = Match(
                record_id=matched_id,
                vendor_name=prior.vendor_name,
                invoice_number=prior.invoice_number,
                invoice_date=prior.invoice_date,
                currency=prior.currency,
                total=prior.total,
            )
            findings.append(Finding(
                code="exact_duplicate" if exact else "potential_duplicate",
                severity="review",
                field="invoice_number" if exact else "total",
                message=(
                    "Compare vendor and invoice number with the saved record."
                    if exact else
                    "Compare vendor, total, currency and date with the record."
                ),
                match=match,
            ))
        return findings

    def check(
        self, invoice: Invoice, today: date, record_id: int | None = None
    ) -> list[Finding]:
        with closing(sqlite3.connect(self.path)) as db:
            if record_id is not None and not db.execute(
                "SELECT 1 FROM reviews WHERE id = ?", (record_id,)
            ).fetchone():
                raise sqlite3.IntegrityError("Saved review unavailable.")
            return validate_invoice(invoice, today) + self._duplicates(
                db, invoice, record_id
            )

    def save(
        self, extracted: Invoice, reviewed: Invoice, confirmed: bool,
        record_id: int | None = None,
    ) -> Review:
        """Serialize writers so each save checks the latest committed rows."""
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            now = datetime.now(timezone.utc)
            findings = validate_invoice(reviewed, now.date())
            findings.extend(self._duplicates(db, reviewed, record_id))
            params = {
                "extracted": snapshot(extracted),
                "reviewed": snapshot(reviewed),
                "findings": json.dumps([
                    finding.model_dump(mode="json") for finding in findings
                ]),
                "confirmed": confirmed,
                "checked_at": now.isoformat(),
                "vendor": normalize(reviewed.vendor_name) or None,
                "number": normalize(reviewed.invoice_number) or None,
                "total": decimal_text(reviewed.total)
                if reviewed.total is not None else None,
                "currency": normalize(reviewed.currency) or None,
                "issued": reviewed.invoice_date.isoformat()
                if reviewed.invoice_date else None,
            }
            if record_id is None:
                cursor = db.execute("""
                    INSERT INTO reviews (
                        extracted, reviewed, findings, confirmed, checked_at,
                        vendor_key, number_key, total_key, currency_key,
                        invoice_date
                    ) VALUES (
                        :extracted, :reviewed, :findings, :confirmed,
                        :checked_at, :vendor, :number, :total, :currency,
                        :issued
                    )
                """, params)
                record_id = cursor.lastrowid
            else:
                cursor = db.execute("""
                    UPDATE reviews SET reviewed = :reviewed,
                        findings = :findings, confirmed = :confirmed,
                        checked_at = :checked_at, vendor_key = :vendor,
                        number_key = :number, total_key = :total,
                        currency_key = :currency, invoice_date = :issued
                    WHERE id = :id AND extracted = :extracted
                """, {**params, "id": record_id})
                if cursor.rowcount != 1:
                    raise sqlite3.IntegrityError("Review identity changed.")
            if record_id is None:
                raise sqlite3.IntegrityError("Missing review ID.")
            return self._read(db, record_id)

    def get(self, record_id: int) -> Review:
        with closing(sqlite3.connect(self.path)) as db:
            return self._read(db, record_id)

    def list_reviews(self) -> list[Review]:
        """Return the latest saved snapshot of each review, newest first."""
        with closing(sqlite3.connect(self.path)) as db:
            rows = db.execute(
                "SELECT id, extracted, reviewed, findings, confirmed, "
                "checked_at FROM reviews ORDER BY checked_at DESC, id DESC"
            )
            return [self._from_row(row) for row in rows]

    @classmethod
    def _read(cls, db: sqlite3.Connection, record_id: int) -> Review:
        row = db.execute(
            "SELECT id, extracted, reviewed, findings, confirmed, checked_at "
            "FROM reviews WHERE id = ?", (record_id,)
        ).fetchone()
        if row is None:
            raise LookupError("Unknown review ID")
        return cls._from_row(row)

    @staticmethod
    def _from_row(row: tuple) -> Review:
        record_id, extracted, reviewed, findings, confirmed, checked_at = row
        return Review(
            record_id=record_id,
            extracted=Invoice.model_validate_json(extracted),
            reviewed=Invoice.model_validate_json(reviewed),
            findings=[Finding.model_validate(f) for f in json.loads(findings)],
            confirmed=bool(confirmed),
            checked_at=datetime.fromisoformat(checked_at),
        )
