"""InvoiceGuard accounts payable workspace."""

from io import BytesIO

import streamlit as st
from PIL import Image, ImageOps

from invoiceguard.config import gemini_api_key
from invoiceguard.extraction import ExtractionError, extract_invoice
from invoiceguard.workspace import (
    PANEL_HEIGHT,
    clear_result,
    show_history,
    show_review,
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


def image_preview(data: bytes, fit_page: bool) -> None:
    """Resize only the display copy. Streamlit caps content at column width."""
    with Image.open(BytesIO(data)) as image:
        ImageOps.exif_transpose(image, in_place=True)
        if fit_page:
            # Leave room inside the panel for the native border and padding.
            image.thumbnail((image.width, PANEL_HEIGHT - 40))
        with st.container(
            height=PANEL_HEIGHT,
            horizontal_alignment="center",
            vertical_alignment="center" if fit_page else "top",
            key="page_preview" if fit_page else "width_preview",
        ):
            st.image(image, width="content", alt="Uploaded invoice image")


def review_document() -> None:
    state = st.session_state
    configured = bool(gemini_api_key())
    if not configured:
        st.info(
            "Gemini API key missing. Upload and preview are available. "
            "AI extraction is disabled."
        )

    dirty = state.get("dirty", False)
    selector, action = st.columns([3, 1], vertical_alignment="center")
    with selector:
        upload = st.file_uploader(
            "Synthetic invoice",
            type=["pdf", "png", "jpg", "jpeg"],
            max_upload_size=10,
            on_change=clear_result,
            disabled=dirty,
            label_visibility="collapsed",
        )
        data = upload.getvalue() if upload is not None else b""
        mime = document_mime(upload.name, data) if upload else None
    with action:
        label = "Extract with AI"
        if "record_id" in state:
            label = "Extract as new review"
        elif "result" in state:
            label = "Re-extract with AI"
        if st.button(
            label, key="extract", type="primary", width="stretch",
            disabled=not configured or not mime or dirty,
        ) and mime and not dirty:
            with st.spinner("Extracting invoice fields…"):
                try:
                    invoice = extract_invoice(data, mime)
                except ExtractionError as exc:
                    st.error(str(exc))
                else:
                    clear_result()
                    state.result = invoice
                    st.rerun()
        if dirty:
            st.button(
                "Discard unsaved review", key="discard",
                on_click=clear_result, type="tertiary",
                help="Save or discard changes to switch documents.",
            )
        else:
            st.caption("Extraction sends this file to Google Gemini.")

    if upload is None:
        return

    fit = "Fit page"
    controls, summary = st.columns([5, 6], gap="large")
    with controls:
        st.subheader("Original document")
        if mime:
            with st.container(horizontal=True, vertical_alignment="center"):
                if mime.startswith("image/"):
                    fit = st.segmented_control(
                        "Image size", ["Fit page", "Fit width"],
                        default="Fit page", required=True,
                        label_visibility="collapsed",
                        key=f"fit_{upload.file_id}",
                    )
                st.download_button(
                    "Download original", data=data, file_name=upload.name,
                    mime=mime, on_click="ignore", icon=":material/download:",
                )
    with summary:
        st.subheader("Invoice details")
        status = st.container(horizontal=True, vertical_alignment="center")
        if "result" not in state:
            status.warning("Needs review")
            status.caption("Uploaded · Unprocessed")

    preview, details = st.columns([5, 6], gap="large")
    with preview:
        if mime == "application/pdf":
            # The PDF viewer handles page scrolling and zoom itself.
            st.pdf(data, height=PANEL_HEIGHT, alt="Uploaded invoice PDF")
        elif mime:
            image_preview(data, fit == "Fit page")
    with details:
        if "result" in state:
            show_review(state.result, status)


def main() -> None:
    st.set_page_config(page_title="InvoiceGuard", layout="wide")
    st.title("InvoiceGuard")
    st.caption(
        "Accounts payable   /   Synthetic documents only. "
        "This tool does not authorize or execute payment."
    )
    review, history = st.tabs(
        ["Invoice Review", "Review History"], key="section", on_change="rerun"
    )
    with review:
        review_document()
    with history:
        if history.open:
            show_history()


if __name__ == "__main__":
    main()
