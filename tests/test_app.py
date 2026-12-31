from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image, ImageDraw
from streamlit.testing.v1 import AppTest

from invoiceguard.extraction import ExtractionError
from invoiceguard.models import Invoice
from invoiceguard.repository import Repository


@pytest.fixture(autouse=True)
def isolated_history(
    history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr("invoiceguard.repository.Repository", lambda: history)


@pytest.mark.parametrize(
    ("extension", "mime", "element"),
    [
        ("png", "image/png", "image"),
        ("jpeg", "image/jpeg", "image"),
        ("jpg", "image/jpeg", "image"),
        ("pdf", "application/pdf", "bidi_component"),
    ],
)
def test_preview_without_key(
    monkeypatch: pytest.MonkeyPatch, extension: str, mime: str, element: str
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    image = Image.new("RGB", (320, 120), "white")
    ImageDraw.Draw(image).text((10, 10), "Synthetic invoice", fill="black")
    buffer = BytesIO()
    image.save(buffer, format=mime.split("/")[-1].upper())

    app = AppTest.from_file("../app.py", default_timeout=15).run()
    assert "key missing" in app.info[0].value
    uploader = app.file_uploader[0]
    uploader.upload(f"sample.{extension}", buffer.getvalue(), mime).run()
    assert not app.exception
    assert app.get(element)
    assert app.warning[0].value == "Needs review"
    assert "Uploaded · Unprocessed" in [c.value for c in app.caption]
    assert app.button[0].disabled
    assert "ready for approval" not in str(app).lower()
    app.file_uploader[0].clear().run()
    assert not app.exception and not app.warning and not app.get(element)


@pytest.mark.parametrize(
    ("filename", "data", "message"),
    [
        ("empty.pdf", b"", "empty"),
        ("fake.pdf", b"synthetic", "complete PDF"),
        ("partial.pdf", b"%PDF-1.7", "complete PDF"),
        ("fake.jpg", b"synthetic", "readable PNG or JPEG"),
        ("fake.png", b"%PDF-1.7\n%%EOF", "readable PNG or JPEG"),
    ],
)
def test_unreadable_upload(
    monkeypatch: pytest.MonkeyPatch, filename: str, data: bytes, message: str
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    app.file_uploader[0].upload(filename, data).run()
    assert not app.exception
    assert message in app.error[0].value
    assert app.warning[0].value == "Needs review"
    assert "Uploaded · Unprocessed" in [c.value for c in app.caption]
    assert not app.get("image") and not app.get("bidi_component")
    assert app.button[0].disabled


def test_mislabeled_image(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    uploader = app.file_uploader[0]
    uploader.upload("sample.jpg", buffer.getvalue(), "image/jpeg").run()
    assert not app.exception and not app.get("image")
    assert "matching extension" in app.error[0].value


def test_configured_key_stays_private(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    dummy = "synthetic-test-value"
    monkeypatch.setenv("GEMINI_API_KEY", dummy)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    assert not app.exception and not app.info
    assert app.button[0].disabled
    assert dummy not in str(app) + caplog.text


def test_click_and_replace(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    result = Invoice.model_validate(
        {**dict.fromkeys(Invoice.model_fields), "invoice_number": "0001"}
    )
    extract = Mock(return_value=result)
    monkeypatch.setattr("invoiceguard.extraction.extract_invoice", extract)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
    data = buffer.getvalue()
    app.file_uploader[0].upload("sample.png", data, "image/png").run()
    assert not app.button[0].disabled
    extract.assert_not_called()
    app.button[0].click().run()
    app.run()
    extract.assert_called_once_with(data, "image/png")
    assert not app.exception and app.get("image")
    assert app.warning[0].value == "Needs review"
    assert "0001" in app.json[0].value

    uploader = app.file_uploader[0]
    uploader.upload("sample.png", data + b"test", "image/png").run()
    assert not app.json and app.warning[0].value == "Needs review"
    assert "Uploaded · Unprocessed" in [c.value for c in app.caption]
    extract.assert_called_once()
    extract.side_effect = ExtractionError("Try again later.")
    app.button[0].click().run()
    assert not app.exception and app.error[0].value == "Try again later."
    assert not app.json and app.get("image")
    assert extract.call_count == 2

    extract.side_effect = None
    app.button[0].click().run()
    assert app.json
    app.file_uploader[0].clear().run()
    assert not app.json and not app.warning
    assert app.button[0].disabled and extract.call_count == 3


def test_invalid_upload_disables_extraction(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    uploader = app.file_uploader[0]
    uploader.upload("broken.pdf", b"invalid", "application/pdf").run()
    assert app.error and app.button[0].disabled


def extracted_app(
    invoice: Invoice, monkeypatch: pytest.MonkeyPatch
) -> AppTest:
    monkeypatch.setenv("GEMINI_API_KEY", "synthetic-test-value")
    monkeypatch.setattr(
        "invoiceguard.extraction.extract_invoice", Mock(return_value=invoice)
    )
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    buffer = BytesIO()
    Image.new("RGB", (32, 32), "white").save(buffer, format="PNG")
    app.file_uploader[0].upload("test.png", buffer.getvalue(), "image/png")
    app.run()
    app.button[0].click().run()
    assert not app.exception
    return app


def test_confirmation_and_explicit_save(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    assert app.warning[0].value == "Needs review"
    app.checkbox[0].check().run()
    assert app.success[0].value == "Ready for approval"
    assert not history.check(invoice, invoice.invoice_date)
    app.button[1].click().run()
    app.run()
    assert app.button[1].disabled and not app.exception
    assert app.success and history.get(1).ready
    with pytest.raises(LookupError):
        history.get(2)
    app.button[0].click().run()
    assert not app.checkbox[0].value
    app.checkbox[0].check().run()
    assert not app.success and app.warning[0].value == "Needs review"
    assert "0007-A" in app.json[1].value
    app.button[1].click().run()
    assert not history.get(2).ready
    app.file_uploader[0].clear().run()
    assert "record_id" not in app.session_state
    assert not app.checkbox and not app.success


def test_inconsistent_invoice_stays_in_review(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    invoice.total = None
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    assert not app.success and app.warning[0].value == "Needs review"
    assert any("total" in item.value for item in app.text)
    app.button[1].click().run()
    assert not app.success and not history.get(1).ready
    assert history.get(1).findings[0].code == "missing_total"


def test_database_failure_blocks_readiness(
    invoice: Invoice, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        "invoiceguard.repository.Repository", lambda: Repository(tmp_path)
    )
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    assert not app.success and app.warning[0].value == "Needs review"
    app.button[1].click().run()
    assert app.error and not app.exception and not app.success
    assert "record_id" not in app.session_state
    assert str(tmp_path) not in app.error[0].value
