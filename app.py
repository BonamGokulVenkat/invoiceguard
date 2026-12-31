"""Preview and extract one synthetic invoice per session at a time."""

import sqlite3
from datetime import datetime, timezone
from io import BytesIO

import streamlit as st
from PIL import Image

from invoiceguard.config import gemini_api_key
from invoiceguard.extraction import ExtractionError, extract_invoice
from invoiceguard.models import Invoice
from invoiceguard.repository import Repository
from invoiceguard.validation import (
    Finding,
    ready_for_approval,
    validate_invoice,
)


def document_mime(filename: str, data: bytes) -> str | None:
    """Check the selected format before preview or extraction."""
    if not data:
        st.error("This file is empty. Choose another invoice.")
        return None

    extension = filename.lower().rsplit(".", 1)[-1]
    if extension == "pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            st.error("Choose a complete PDF file.")
            return None
        return "application/pdf"

    image_format = "PNG" if extension == "png" else "JPEG"
    try:
        with Image.open(BytesIO(data), formats=[image_format]) as image:
            if image.width * image.height > 20_000_000:
                st.error("Choose an image of 20 megapixels or less.")
                return None
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        st.error("Choose a readable PNG or JPEG with a matching extension.")
        return None
    return f"image/{image_format.lower()}"


def clear_result() -> None:
    for key in ("result", "compared", "record_id"):
        st.session_state.pop(key, None)


def show_review(invoice: Invoice) -> None:
    st.json(invoice.model_dump(mode="json"))
    st.caption(
        "Reconciliation uses zero for missing tax, additional charges and "
        "discount only. Check every blank against the original."
    )
    confirmed = st.checkbox(
        "I compared all fields with the original document.", key="compared"
    )
    record_id = st.session_state.get("record_id")
    save = st.button("Save to review history", disabled=record_id is not None)
    history = Repository()
    today = datetime.now(timezone.utc).date()
    try:
        history.initialize()
        if save and record_id is None:
            saved = history.save(invoice, invoice, confirmed)
            st.session_state.record_id = saved.record_id
            st.rerun()
        findings = history.check(invoice, today, record_id)
    except (sqlite3.Error, ValueError):
        findings = validate_invoice(invoice, today)
        findings.append(Finding(
            code="history_unavailable", severity="error", field="history",
            message="History check failed. Verify database access and retry.",
        ))
        st.error("History save failed." if save else "History unavailable.")

    if record_id is not None:
        st.caption(f"Saved review #{record_id}.")
    if ready_for_approval(findings, confirmed):
        st.success("Ready for approval")
    else:
        st.warning("Needs review")
        if not confirmed:
            st.caption("Compare the fields and confirm above.")
    for finding in findings:
        st.text(f"{finding.severity.upper()} · {finding.field}")
        st.text(finding.message)
        if finding.match:
            st.json(finding.match.model_dump(mode="json"))


def main() -> None:
    st.set_page_config(page_title="InvoiceGuard", page_icon="📄")
    st.caption("ACCOUNTS PAYABLE  /  DOCUMENT INTAKE")
    st.title("InvoiceGuard")
    st.caption("Review status does not authorize or execute payment.")
    st.write("Upload one synthetic invoice to preview it. Use test data only.")
    configured = bool(gemini_api_key())
    if not configured:
        st.info(
            "Gemini API key missing. Upload and preview are available. "
            "AI extraction is disabled."
        )

    with st.container(border=True):
        upload = st.file_uploader(
            "Invoice",
            type=["pdf", "png", "jpg", "jpeg"],
            max_upload_size=10,
            on_change=clear_result,
        )
        data = upload.getvalue() if upload is not None else b""
        mime = document_mime(upload.name, data) if upload is not None else None
        st.caption("Extraction sends the selected file to Google Gemini.")
        if st.button("Extract with AI", disabled=not configured or not mime):
            clear_result()
            if mime:
                with st.spinner("Extracting invoice fields…"):
                    try:
                        st.session_state.result = extract_invoice(data, mime)
                    except ExtractionError as exc:
                        st.error(str(exc))

    if upload is None:
        return

    preview, details = st.columns(2)
    with preview:
        st.subheader("Document preview")
        if mime == "application/pdf":
            st.pdf(data, height=620)
        elif mime:
            st.image(data)
    with details:
        st.subheader("Extracted fields")
        result: Invoice | None = st.session_state.get("result")
        if result is None:
            st.warning("Needs review")
            st.caption("Uploaded · Unprocessed")
        else:
            show_review(result)


if __name__ == "__main__":
    main()
