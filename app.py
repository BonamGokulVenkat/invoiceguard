"""Streamlit entry point for synthetic invoice previews."""

from io import BytesIO

import streamlit as st
from PIL import Image

from invoiceguard.config import gemini_api_key


def show_preview(filename: str, data: bytes) -> None:
    """Check the selected format before passing bytes to the viewer."""
    if not data:
        st.error("This file is empty. Choose another invoice.")
        return

    extension = filename.lower().rsplit(".", 1)[-1]
    if extension == "pdf":
        if not data.startswith(b"%PDF-") or b"%%EOF" not in data[-1024:]:
            st.error("Choose a complete PDF file.")
            return
        st.pdf(data, height=620)
        return

    image_format = "PNG" if extension == "png" else "JPEG"
    try:
        with Image.open(BytesIO(data), formats=[image_format]) as image:
            if image.width * image.height > 20_000_000:
                st.error("Choose an image of 20 megapixels or less.")
                return
            image.load()
    except (OSError, ValueError, Image.DecompressionBombError):
        st.error("Choose a readable PNG or JPEG with a matching extension.")
        return
    st.image(data)


def main() -> None:
    st.set_page_config(page_title="InvoiceGuard", page_icon="📄")
    st.caption("ACCOUNTS PAYABLE  /  DOCUMENT INTAKE")
    st.title("InvoiceGuard")
    st.write("Upload one synthetic invoice to preview it. Use test data only.")
    if not gemini_api_key():
        st.info(
            "Gemini API key missing. Upload and preview are available. "
            "AI extraction is disabled."
        )

    with st.container(border=True):
        invoice = st.file_uploader(
            "Invoice", type=["pdf", "png", "jpg", "jpeg"], max_upload_size=10
        )
        st.button("Extract with AI", disabled=True)
        st.caption("Preview only. Extraction and payment checks are disabled.")

    if invoice is None:
        return

    st.subheader("Document preview")
    st.warning("Uploaded · Unprocessed")
    show_preview(invoice.name, invoice.getvalue())


if __name__ == "__main__":
    main()
