"""Deterministic review rules. All findings require a clerk's attention."""

import re
from datetime import date
from decimal import Decimal, localcontext
from typing import Literal

from pydantic import BaseModel

from invoiceguard.models import Invoice

TOLERANCE = Decimal("0.01")
ZERO = Decimal("0")


class Match(BaseModel):
    record_id: int
    vendor_name: str
    invoice_number: str | None
    invoice_date: date | None
    currency: str | None
    total: Decimal | None


class Finding(BaseModel):
    code: str
    severity: Literal["error", "review"]
    field: str
    message: str
    match: Match | None = None


def normalize(value: str | None) -> str:
    """Keep punctuation, word boundaries and identifier zeros intact."""
    return " ".join((value or "").split()).casefold()


def ready_for_approval(findings: list[Finding], confirmed: bool) -> bool:
    return confirmed and not findings


def validate_invoice(invoice: Invoice, today: date) -> list[Finding]:
    """Check printed values against a supplied calendar date."""
    findings: list[Finding] = []

    def flag(
        code: str, field: str, message: str, *, review: bool = False
    ) -> None:
        findings.append(Finding(
            code=code, field=field, message=message,
            severity="review" if review else "error",
        ))

    if not normalize(invoice.vendor_name):
        flag("missing_vendor", "vendor_name", "Verify the vendor name.")
    if not normalize(invoice.invoice_number):
        flag("missing_number", "invoice_number", "Verify the invoice number.")
    if normalize(invoice.currency) != "usd":
        flag("unsupported_currency", "currency", "Only USD is supported.")
    if invoice.invoice_date is None:
        flag("missing_date", "invoice_date", "Verify the invoice date.")
    else:
        if invoice.invoice_date > today:
            flag("future_date", "invoice_date", "Check the future date.")
        if invoice.due_date and invoice.due_date < invoice.invoice_date:
            flag("early_due_date", "due_date", "Due date precedes issue date.")
    if invoice.total is None:
        flag("missing_total", "total", "Verify the printed grand total.")
    heading = normalize(invoice.document_title)
    if re.search(r"\bcredit[\s-]*(note|memo)\b", heading):
        flag("credit_note", "document_title", "Review credit separately.",
             review=True)

    amounts: list[Decimal] = []
    for name in ("subtotal", "discount", "tax", "additional_charges", "total"):
        value = getattr(invoice, name)
        if value is not None:
            amounts.append(value)
            if value < ZERO:
                flag("negative_amount", name, "Review negative amount.",
                     review=True)

    if not invoice.line_items:
        flag("missing_lines", "line_items", "Verify the itemized charges.")
        return findings

    # Allow for both sides of a product, aligned scales and sum carry digits.
    for item in invoice.line_items:
        amounts.extend(x for x in (item.quantity, item.unit_price,
                                   item.line_amount) if x is not None)
    digits = max((len(format(x, "f")) for x in amounts), default=1)
    with localcontext() as context:
        context.prec = 4 * digits + len(str(len(invoice.line_items))) + 2
        line_sum = ZERO
        complete = True
        for index, item in enumerate(invoice.line_items):
            path = f"line_items[{index}]"
            if not normalize(item.description):
                flag("missing_description", f"{path}.description",
                     "Verify the item description.")
            for name in ("quantity", "unit_price", "line_amount"):
                value = getattr(item, name)
                if value is None:
                    complete = False
                    flag("missing_line_value", f"{path}.{name}",
                         f"Verify the printed {name.replace('_', ' ')}.")
                elif value < ZERO:
                    flag("negative_amount", f"{path}.{name}",
                         "Review the negative value or credit.", review=True)
            if (item.quantity is None or item.unit_price is None
                    or item.line_amount is None):
                continue
            expected = item.quantity * item.unit_price
            if abs(expected - item.line_amount) > TOLERANCE:
                flag("line_mismatch", f"{path}.line_amount",
                     f"Quantity × unit price gives {expected:f} USD.")
            line_sum += item.line_amount

        if not complete:
            return findings
        if (invoice.subtotal is not None
                and abs(invoice.subtotal - line_sum) > TOLERANCE):
            flag("subtotal_mismatch", "subtotal",
                 f"Line amounts sum to {line_sum:f} USD.")
        # Missing adjustments count as zero only in this comparison.
        expected_total = (
            line_sum + (invoice.tax or ZERO)
            + (invoice.additional_charges or ZERO) - (invoice.discount or ZERO)
        )
        if (invoice.total is not None
                and abs(invoice.total - expected_total) > TOLERANCE):
            flag("total_mismatch", "total",
                 f"Check the grand total against {expected_total:f} USD.")
    return findings
