"""Translate a clerk's text edits into the existing invoice schema."""

import json
import re
from typing import Any

from pydantic import ValidationError

from invoiceguard.models import Invoice

HEADERS = {
    "vendor_name": "Vendor",
    "invoice_number": "Invoice number",
    "document_title": "Document title",
    "currency": "Currency",
    "invoice_date": "Invoice date",
    "due_date": "Due date",
}
AMOUNTS = {
    "subtotal": "Subtotal",
    "tax": "Tax",
    "discount": "Discount",
    "additional_charges": "Additional charges",
    "total": "Total",
}
COLUMNS = {
    "description": "Description",
    "quantity": "Quantity",
    "unit_price": "Unit price",
    "line_amount": "Line amount",
}
LABELS = {**HEADERS, **AMOUNTS, "line_items": "Line items"}


def field_label(path: str) -> str:
    item = re.fullmatch(r"line_items\[(\d+)\]\.(\w+)", path)
    if item:
        column = COLUMNS.get(item[2], item[2])
        return f"Line {int(item[1]) + 1} · {column}"
    return LABELS.get(path, path.replace("_", " ").capitalize())


def blank_to_none(value: str | None) -> str | None:
    """Leave nonblank text untouched, including identifier zeros."""
    return value if value and value.strip() else None


def parse_draft(
    draft: dict[str, Any],
) -> tuple[Invoice | None, list[str]]:
    """Keep invalid text in the editor until the clerk corrects it."""
    try:
        return Invoice.model_validate_json(json.dumps(draft)), []
    except ValidationError as exc:
        messages = []
        for error in exc.errors(include_input=False):
            location = error["loc"]
            if location[0] == "line_items":
                path = f"line_items[{location[1]}].{location[2]}"
            else:
                path = str(location[0])
            if path in ("invoice_date", "due_date"):
                guidance = "Enter a valid calendar date in YYYY-MM-DD format."
            else:
                guidance = "Use plain decimal text, such as 12.50."
            messages.append(f"{field_label(path)} · {guidance}")
        return None, messages
