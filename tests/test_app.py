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
    app.button(key="save").click().run()
    app.run()
    assert app.button(key="save").disabled and not app.exception
    assert app.success and history.get(1).ready
    with pytest.raises(LookupError):
        history.get(2)
    app.button[0].click().run()
    assert not app.checkbox[0].value
    app.checkbox[0].check().run()
    assert not app.success and app.warning[0].value == "Needs review"
    matches = next(t.value for t in app.dataframe if "Match" in t.value)
    assert matches["Invoice number"].tolist() == ["0007-A"]
    app.button(key="save").click().run()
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
    app.button(key="save").click().run()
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
    assert app.button(key="save").disabled
    assert app.error and not app.exception and not app.success
    assert "record_id" not in app.session_state
    assert str(tmp_path) not in app.error[0].value


def edit(app: AppTest, name: str, value: str) -> None:
    version = app.session_state["version"]
    app.text_input(key=f"{name}_{version}").set_value(value).run()
    assert not app.exception


def test_corrections_and_update(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    app.button(key="save").click().run()
    edit(app, "total", "27.75")
    assert not app.success and not app.checkbox[0].value
    assert any("total_mismatch" in x.value for x in app.text)
    assert app.button(key="extract").disabled
    assert app.file_uploader[0].disabled
    edit(app, "tax", "3.50")
    edit(app, "invoice_number", "00000098")
    assert not app.success
    assert not any("total_mismatch" in x.value for x in app.text)
    app.checkbox[0].check().run()
    assert app.success and not app.button(key="save").disabled
    app.button(key="save").click().run()
    app.run()
    assert app.success and app.button(key="save").disabled
    assert len(history.list_reviews()) == 1
    review = history.get(1)
    assert review.extracted == invoice and review.ready
    assert review.reviewed.invoice_number == "00000098"
    assert str(review.reviewed.total) == "27.75"
    app.session_state["section"] = "Review History"
    app.run()
    table = next(t.value for t in app.dataframe if "Review status" in t.value)
    assert table.iloc[0]["Invoice number"] == "00000098"
    assert table.iloc[0]["Review status"] == "Ready for approval"
    assert table.iloc[0]["Total"] == "27.75"
    assert table.iloc[0]["Record ID"] == 1


def test_invalid_draft_survives_reruns(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    edit(app, "invoice_date", "2025-02-30")
    edit(app, "discount", "1,50")
    app.run()
    assert not app.checkbox[0].value and not app.success
    assert app.warning[0].value == "Needs review"
    assert app.button(key="save").disabled
    assert app.session_state["draft"]["discount"] == "1,50"
    assert any("YYYY-MM-DD" in e.value for e in app.error)
    assert any("decimal" in e.value for e in app.error)
    assert not history.list_reviews()
    app.button(key="reset").click().run()
    assert not app.exception and not app.error
    assert app.session_state["draft"] == invoice.model_dump(mode="json")
    assert not app.checkbox[0].value
    edit(app, "vendor_name", "   ")
    edit(app, "total", "")
    assert not app.success and not app.button(key="save").disabled
    app.button(key="save").click().run()
    assert history.get(1).reviewed.total is None
    assert history.get(1).reviewed.vendor_name is None
    assert not history.get(1).ready


def test_identity_edit_and_self_exclusion(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    prior = invoice.model_copy(update={"vendor_name": "Synthetic Other"})
    history.save(prior, prior, True)
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    app.button(key="save").click().run()
    assert app.success and history.get(2).ready
    edit(app, "vendor_name", " synthetic OTHER ")
    assert not app.checkbox[0].value and not app.success
    table = next(t.value for t in app.dataframe if "Match" in t.value)
    assert table["Record ID"].tolist() == [1]
    assert table["Match"].tolist() == ["Exact"]
    edit(app, "invoice_number", "0008")
    table = next(t.value for t in app.dataframe if "Match" in t.value)
    assert table["Match"].tolist() == ["Potential"]
    edit(app, "vendor_name", invoice.vendor_name)
    assert not any("Match" in t.value for t in app.dataframe)
    assert not app.success
    app.checkbox[0].check().run()
    app.button(key="save").click().run()
    assert history.get(2).ready and len(history.list_reviews()) == 2


def test_line_edits_and_reset(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    key = app.data_editor[0].key
    app.session_state[key] = {
        "edited_rows": {0: {"line_amount": "19.00"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    assert not app.checkbox[0].value and not app.success
    assert any("line_mismatch" in t.value for t in app.text)
    app.run()
    rows = app.session_state["draft"]["line_items"]
    assert rows[0]["line_amount"] == "19.00"
    app.session_state[key] = {
        "edited_rows": {0: {"line_amount": "15.00"}},
        "added_rows": [{"description": "Other synthetic item"}],
        "deleted_rows": [1],
    }
    app.run()
    assert not app.success and not app.exception
    assert app.session_state["draft"]["line_items"][1]["quantity"] is None
    assert any("missing_line_value" in t.value for t in app.text)
    app.button(key="reset").click().run()
    assert app.session_state["draft"] == invoice.model_dump(mode="json")
    assert not app.checkbox[0].value and not history.list_reviews()


def test_new_line_preserves_decimal_text(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    invoice.line_items = None
    app = extracted_app(invoice, monkeypatch)
    key = app.data_editor[0].key
    row = {
        "description": "Test item",
        "quantity": "2.5",
        "unit_price": "10.00000000000000001",
        "line_amount": "25.00",
    }
    app.session_state[key] = {
        "edited_rows": {}, "added_rows": [row], "deleted_rows": []
    }
    app.run()
    assert not app.exception and not app.error
    app.checkbox[0].check().run()
    assert app.success
    app.button(key="save").click().run()
    review = history.get(1)
    assert review.extracted.line_items is None
    assert review.reviewed.line_items
    assert str(review.reviewed.line_items[0].unit_price) == row["unit_price"]


def test_edits_and_navigation_do_not_reextract(
    invoice: Invoice, monkeypatch: pytest.MonkeyPatch, history: Repository
) -> None:
    app = extracted_app(invoice, monkeypatch)
    extract = Mock(side_effect=ExtractionError("Synthetic service outage"))
    monkeypatch.setattr("invoiceguard.extraction.extract_invoice", extract)
    edit(app, "invoice_number", "000000")
    app.checkbox[0].check().run()
    app.session_state["section"] = "Review History"
    app.run()
    app.session_state["section"] = "Invoice Review"
    app.run()
    assert app.session_state["draft"]["invoice_number"] == "000000"
    assert app.success and app.checkbox[0].value
    app.button(key="save").click().run()
    assert history.get(1).reviewed.invoice_number == "000000"
    assert not app.exception
    extract.assert_not_called()
    app.button(key="extract").click().run()
    app.run()
    extract.assert_called_once()
    assert app.session_state["record_id"] == 1
    assert app.session_state["draft"]["invoice_number"] == "000000"


def test_bad_cell_clears_ready_and_blocks_save(
    invoice: Invoice, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    key = app.data_editor[0].key
    app.session_state[key] = {
        "edited_rows": {1: {"unit_price": "5..00"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    assert app.error and "Line 2" in app.error[0].value
    assert "Unit price" in app.error[0].value
    assert app.button(key="save").disabled
    assert not app.checkbox[0].value and not app.success
    edit(app, "vendor_name", "Synthetic Oak")
    assert app.session_state["draft"]["line_items"][1]["unit_price"] == "5..00"
    app.session_state[key] = {
        "edited_rows": {1: {"unit_price": "5.00"}},
        "added_rows": [],
        "deleted_rows": [],
    }
    app.run()
    assert not app.exception and not app.error and not app.success
    assert not app.button(key="save").disabled


def test_match_created_before_save_blocks_approval(
    invoice: Invoice, history: Repository, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    app.checkbox[0].check().run()
    assert app.success
    history.save(invoice, invoice, False)
    app.button(key="save").click().run()
    assert not app.success and not history.get(2).ready
    assert history.get(2).findings[0].code == "exact_duplicate"
    assert len(history.list_reviews()) == 2


@pytest.mark.parametrize("size", [(720, 5400), (720, 960), (160, 240)])
def test_preview_modes_keep_original(
    size: tuple[int, int], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    buffer = BytesIO()
    Image.new("RGB", size, "white").save(buffer, format="PNG")
    original = buffer.getvalue()
    display = Mock()
    download = Mock()
    monkeypatch.setattr("streamlit.image", display)
    monkeypatch.setattr("streamlit.download_button", download)
    app = AppTest.from_file("../app.py", default_timeout=15).run()
    app.file_uploader[0].upload("sample.png", original, "image/png").run()
    assert not app.exception
    assert app.segmented_control[0].value == "Fit page"
    page_size = display.call_args.args[0].size
    width, height = page_size
    assert height == min(570, size[1])
    assert width == pytest.approx(size[0] * height / size[1], abs=1)
    app.segmented_control[0].select("Fit width").run()
    assert not app.exception
    assert display.call_args.args[0].size == size
    assert display.call_args.kwargs["width"] == "content"
    assert download.call_args.kwargs["data"] == original
    app.segmented_control[0].select("Fit page").run()
    assert display.call_args.args[0].size == page_size


def test_preview_switch_keeps_draft_and_confirmation(
    invoice: Invoice, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = extracted_app(invoice, monkeypatch)
    calls = Mock()
    monkeypatch.setattr("invoiceguard.extraction.extract_invoice", calls)
    edit(app, "invoice_number", "001204")
    app.checkbox[0].check().run()
    app.segmented_control[0].select("Fit width").run()
    assert not app.exception
    assert app.session_state["draft"]["invoice_number"] == "001204"
    assert app.session_state["result"] == invoice
    assert app.checkbox[0].value and app.success
    calls.assert_not_called()
