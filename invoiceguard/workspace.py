"""Native Streamlit controls for one comparison and its saved history."""

import sqlite3
from datetime import datetime, timezone
from typing import Any

import pandas as pd
import streamlit as st
from streamlit.delta_generator import DeltaGenerator

from invoiceguard import repository
from invoiceguard.models import Invoice
from invoiceguard.review import (
    AMOUNTS,
    COLUMNS,
    HEADERS,
    LABELS,
    blank_to_none,
    field_label,
    parse_draft,
)
from invoiceguard.validation import (
    Finding,
    ready_for_approval,
    validate_invoice,
)

PANEL_HEIGHT = 610


def restart_editor() -> None:
    """Give the widgets a fresh identity, including the table's edit log."""
    state = st.session_state
    state.version = state.get("version", 0) + 1
    state.pop("draft", None)
    state.pop("compared", None)
    state.dirty = False


def clear_result() -> None:
    restart_editor()
    for key in ("result", "record_id", "saved_draft", "saved_confirmation"):
        st.session_state.pop(key, None)


def mark_edit() -> None:
    st.session_state.compared = False
    st.session_state.dirty = True


def edit_fields(original: dict[str, Any]) -> dict[str, Any]:
    """Always use the same baseline for Streamlit's cumulative table edits."""
    version = st.session_state.get("version", 0)
    draft = original.copy()
    fields, totals, lines = st.tabs(["Invoice fields", "Totals", "Line items"])
    for tab, group in ((fields, HEADERS), (totals, AMOUNTS)):
        columns = tab.columns(2)
        for index, (field, label) in enumerate(group.items()):
            with columns[index % 2]:
                value = st.text_input(
                    label,
                    value=original[field] or "",
                    key=f"{field}_{version}",
                    placeholder=(
                        "YYYY-MM-DD" if field.endswith("_date") else None
                    ),
                    help="YYYY-MM-DD" if field.endswith("_date") else None,
                    on_change=mark_edit,
                    live=True,
                )
                draft[field] = blank_to_none(value)

    lines.caption(
        "Use decimal text such as 12.50. Press Enter to finish a cell. "
        "Use the last row to add an item or select rows to delete them."
    )
    source = original["line_items"] or []
    # Specify string columns even for an empty or entirely null extraction.
    table = pd.DataFrame(source, columns=list(COLUMNS), dtype="string")
    edited = lines.data_editor(
        table,
        key=f"lines_{version}",
        column_config={
            name: st.column_config.TextColumn(
                label, width="medium" if name == "description" else "small"
            )
            for name, label in COLUMNS.items()
        },
        num_rows="dynamic",
        height=230,
        hide_index=True,
        width="stretch",
        on_change=mark_edit,
        alt="Editable invoice line items",
    )
    rows = [
        {name: blank_to_none(row[name]) for name in COLUMNS}
        for row in edited.to_dict(orient="records")
    ]
    if rows or original["line_items"] is not None:
        draft["line_items"] = rows
    else:
        draft["line_items"] = None
    return draft


def show_findings(findings: list[Finding]) -> None:
    matches = []
    for finding in findings:
        if finding.match:
            match = finding.match
            matches.append({
                "Record ID": match.record_id,
                "Match": "Exact" if finding.code == "exact_duplicate"
                else "Potential",
                "Vendor": match.vendor_name,
                "Invoice number": match.invoice_number,
                "Invoice date": match.invoice_date,
                "Total": format(match.total, "f")
                if match.total is not None else None,
                "Currency": match.currency,
            })
        else:
            st.text(f"{field_label(finding.field)} · {finding.message}")
    if matches:
        st.subheader("Possible duplicates")
        st.write(
            "Compare these saved reviews. Exact matches share a vendor and "
            "invoice number. Potential matches share a vendor, date, total "
            "and currency."
        )
        st.dataframe(
            matches, key="matches", hide_index=True, width="stretch"
        )


def show_review(extracted: Invoice, status: DeltaGenerator) -> None:
    state = st.session_state
    original = extracted.model_dump(mode="json")
    with st.container(height=PANEL_HEIGHT, border=False, key="invoice_fields"):
        draft = edit_fields(original)
        actions = st.container()
    if state.get("draft") != draft:
        state.compared = False
        state.draft = draft

    changed = [label for key, label in LABELS.items()
               if original[key] != draft[key]]
    if changed:
        st.caption("Edited since extraction · " + ", ".join(changed))
    invoice, errors = parse_draft(draft)
    record_id = state.get("record_id")
    history = repository.Repository()
    today = datetime.now(timezone.utc).date()
    findings: list[Finding] = []
    available = True
    if invoice is not None:
        try:
            history.initialize()
            findings = history.check(invoice, today, record_id)
        except (sqlite3.Error, ValueError):
            available = False
            findings = validate_invoice(invoice, today)
            st.error("History unavailable. Check database access and retry.")

    actions.divider()
    confirmed = actions.checkbox(
        "I compared all fields with the original document.", key="compared"
    )
    saved = record_id is not None
    unchanged = (
        saved and state.saved_draft == draft
        and state.saved_confirmation == confirmed
    )
    dirty = not unchanged if saved else bool(changed or confirmed)
    if state.get("dirty", False) != dirty:
        # The uploader and extraction button are above the comparison box.
        state.dirty = dirty
        st.rerun()
    save_col, reset_col = actions.columns(2)
    save = save_col.button(
        "Update review" if saved else "Save review",
        key="save",
        type="primary",
        disabled=unchanged or invoice is None or not available,
        width="stretch",
    )
    reset_col.button(
        "Reset to extraction",
        key="reset",
        on_click=restart_editor,
        disabled=not changed,
        width="stretch",
        help="Discard corrections and clear your confirmation.",
    )
    if save and invoice is not None and available and not unchanged:
        try:
            stored = history.save(extracted, invoice, confirmed, record_id)
        except (sqlite3.Error, ValueError):
            available = False
            st.error("History save failed. Your draft is still open. Retry.")
        else:
            state.record_id = stored.record_id
            state.saved_draft = draft
            state.saved_confirmation = confirmed
            state.dirty = False
            st.rerun()

    with status:
        if invoice and available and ready_for_approval(findings, confirmed):
            st.success("Ready for approval")
        else:
            st.warning("Needs review")
        if saved:
            st.caption(f"Review #{record_id} · " + (
                "Saved" if unchanged else "Unsaved changes"
            ))
        elif changed:
            st.caption("Unsaved changes")
        if not errors and not findings and available and not confirmed:
            st.caption("Checks passed. Compare and confirm below.")

    for error in errors:
        st.error(error)
    if errors:
        st.caption("Correct these inputs to resume checks and saving.")
    show_findings(findings)
    actions.caption(
        "Check every blank. Reconciliation treats missing tax, additional "
        "charges and discount as zero only for the calculation."
    )

    with st.expander("Technical details"):
        st.write("Original extraction")
        st.json(original)
        st.write("Reviewed values" if invoice else "Draft with input errors")
        st.json(invoice.model_dump(mode="json") if invoice else draft)
        if findings:
            st.caption("Reason codes")
            st.text(", ".join(f.code for f in findings))


def show_history() -> None:
    st.subheader("Saved reviews")
    st.caption(
        "Status reflects the last explicit save. Review history is separate "
        "from the payment ledger. Check the ledger for payment information."
    )
    history = repository.Repository()
    try:
        history.initialize()
        reviews = history.list_reviews()
    except (sqlite3.Error, ValueError):
        st.error("History unavailable. Check database access and retry.")
        return
    if not reviews:
        st.caption("Saved invoices will appear here after your first save.")
        return
    records = []
    for review in reviews:
        invoice = review.reviewed
        records.append({
            "Record ID": review.record_id,
            "Vendor": invoice.vendor_name,
            "Invoice number": invoice.invoice_number,
            "Invoice date": invoice.invoice_date,
            "Total": format(invoice.total, "f")
            if invoice.total is not None else None,
            "Currency": invoice.currency,
            "Review status": "Ready for approval" if review.ready
            else "Needs review",
            "Saved (UTC)": review.checked_at.strftime("%Y-%m-%d %H:%M:%S"),
        })
    st.dataframe(records, key="history", hide_index=True, width="stretch")
