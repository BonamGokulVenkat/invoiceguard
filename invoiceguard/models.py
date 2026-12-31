"""Invoice values copied from a document, before business checks."""

import re
from datetime import date
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    PlainSerializer,
    WithJsonSchema,
)


def _decimal_string(value: object) -> Decimal:
    """Require plain decimal text to avoid rounding through binary floats."""
    if not isinstance(value, str) or not re.fullmatch(
        r"-?[0-9]+(?:\.[0-9]+)?", value
    ):
        raise ValueError("Expected a decimal string")
    return Decimal(value)


Amount = Annotated[
    Decimal,
    BeforeValidator(_decimal_string),
    PlainSerializer(lambda value: format(value, "f"), when_used="json"),
    WithJsonSchema({"type": "string", "description": "Plain decimal string"}),
]


class LineItem(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    description: str | None
    quantity: Amount | None
    unit_price: Amount | None
    line_amount: Amount | None


class Invoice(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    document_title: str | None = None
    vendor_name: str | None
    invoice_number: str | None
    invoice_date: date | None
    due_date: date | None
    currency: str | None
    line_items: list[LineItem] | None
    subtotal: Amount | None
    tax: Amount | None
    discount: Amount | None
    additional_charges: Amount | None
    total: Amount | None
