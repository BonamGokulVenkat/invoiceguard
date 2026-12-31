"""Exercise the verification runner offline with entirely synthetic inputs."""

import json
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from PIL import Image

from invoiceguard.extraction import ExtractionError
from invoiceguard.models import Invoice, LineItem
from scripts import evaluate_invoices as runner


@pytest.fixture(autouse=True)
def extraction(monkeypatch: pytest.MonkeyPatch) -> Mock:
    fake = Mock(side_effect=AssertionError("Unexpected extraction"))
    monkeypatch.setattr(runner, "extract_invoice", fake)
    monkeypatch.setattr(runner, "gemini_api_key", lambda: "dummy-test-token")
    monkeypatch.setattr(runner, "gemini_model", lambda: "mock-flash")
    return fake


def expected_invoices() -> list[Invoice]:
    _, cases = runner.load_cases()
    return [
        Invoice.model_validate_json(json.dumps(case["expected"]))
        for case in cases
    ]


def test_dataset_and_visible_values() -> None:
    today, cases = runner.load_cases()
    directory = runner.SAMPLES / "invoices"
    assert {f.name for f in directory.iterdir()} == {c["file"] for c in cases}
    for case in cases:
        data = case["expected"]
        assert set(data) == set(Invoice.model_fields)
        assert len(data["line_items"]) >= 2
        for item in data["line_items"]:
            assert set(item) == set(LineItem.model_fields)
        path = directory / case["file"]
        if path.suffix == ".pdf":
            assert path.read_bytes().startswith(b"%PDF-")
            assert path.read_bytes().rstrip().endswith(b"%%EOF")
        else:
            with Image.open(path) as scanned:
                assert scanned.format == "PNG"
                scanned.verify()
    original, scan, duplicate, similar, bad, absent, blurry, note = (
        expected_invoices()
    )
    assert original == duplicate and original.invoice_number.startswith("0")
    assert original == similar.model_copy(update={
        "invoice_number": original.invoice_number
    })
    assert original.invoice_number != similar.invoice_number
    assert scan.invoice_number == "002091"
    assert str(scan.tax) == "0.00" and scan.discount is None
    assert str(bad.total) == "82.64"
    assert str(bad.subtotal + bad.tax) == "62.64"
    assert absent.invoice_number is None and blurry.invoice_number is None
    assert note.due_date < note.invoice_date <= today
    assert str(note.total) == "51.84"


def test_generator_repeats_offline(tmp_path: Path) -> None:
    pytest.importorskip("reportlab", reason="Optional sample generator")
    from scripts.generate_samples import generate

    generate(tmp_path)
    files = {f.name: f.read_bytes() for f in tmp_path.iterdir()}
    assert set(files) == {c["file"] for c in runner.load_cases()[1]}
    generate(tmp_path)
    for name, first in files.items():
        assert (tmp_path / name).read_bytes() == first


def test_default_runs_rules_only(
    extraction: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(runner, "gemini_api_key", lambda: pytest.fail("key"))
    report = runner.evaluate()
    extraction.assert_not_called()
    assert not list(tmp_path.iterdir())
    assert report["human_confirmed"] is False
    for case in report["cases"]:
        assert case["rules_on_truth"]["matches_expected"]
        assert case["state"] == "untested"
        assert case["actual"] is None and case["discrepancies"] is None
        assert case["rules_on_extraction"] is None
        assert case["elapsed_seconds"] is None


def test_differences_cover_lines_and_nulls() -> None:
    first = expected_invoices()[0].model_dump(mode="json")
    actual = json.loads(json.dumps(first))
    actual.update(invoice_number="47-A", tax=None)
    actual["line_items"][0]["quantity"] = "3.00"
    actual["line_items"].pop()
    changes = runner.differences(first, actual)
    assert {item["field"] for item in changes} == {
        "line_items[0].quantity", "line_items[2]", "invoice_number", "tax",
    }
    assert runner.differences(None, "0.00")
    assert runner.differences(first["line_items"], None)
    assert runner.differences([], first["line_items"])


def test_mocked_live_report_and_corrected_baseline(
    extraction: Mock, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    invoices = expected_invoices()
    invoices[0].invoice_number = "47-A"
    invoices[4].total = invoices[4].subtotal + invoices[4].tax
    extraction.side_effect = invoices
    monkeypatch.setattr(runner, "DOCS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["evaluate_invoices", "--live"])
    assert runner.main() == 1
    results = json.loads((tmp_path / "verification-results.json").read_text())
    log = (tmp_path / "verification-log.md").read_text(encoding="utf-8")
    assert extraction.call_count == 8
    for call, case in zip(extraction.call_args_list, results["cases"]):
        source = runner.SAMPLES / "invoices" / case["file"]
        assert call.args[0] == source.read_bytes()
        assert call.args[1] in {"image/png", "application/pdf"}
        assert case["elapsed_seconds"] >= 0
        assert case["rules_on_truth"]["matches_expected"]
    first, _, exact, possible, wrong, _, _, _ = results["cases"]
    assert first["actual"]["invoice_number"] == "47-A"
    assert first["discrepancies"] == results["baseline"]["corrections"]
    assert first["rules_on_extraction"]["matches_expected"]
    assert exact["rules_on_extraction"]["matches_expected"]
    assert possible["rules_on_extraction"]["matches_expected"]
    assert wrong["discrepancies"][0]["actual"] == "62.64"
    assert not wrong["rules_on_extraction"]["matches_expected"]
    assert "Corrected" in log and "Human" in log
    assert "dummy-test-token" not in json.dumps(results) + log


def test_quota_stops_calls_and_preserves_rule_evidence(
    extraction: Mock, capsys: pytest.CaptureFixture
) -> None:
    extraction.side_effect = [
        ExtractionError("Gemini returned invalid JSON. Retry."),
        ExtractionError("Gemini quota reached. dummy-test-token"),
    ]
    report = runner.evaluate(live=True)
    assert extraction.call_count == 2
    rows = report["cases"]
    assert rows[0]["error"] == "invalid_json"
    assert rows[1]["error"] == "quota_or_rate_limit"
    assert "Ground truth only" in report["baseline"]["source"]
    for row in rows[2:]:
        assert row["state"] == "blocked" and row["elapsed_seconds"] is None
        assert row["rules_on_extraction"] is None
        assert row["rules_on_truth"]["matches_expected"]
    log = runner.verification_log(report)
    evidence = log + json.dumps(report) + capsys.readouterr().out
    assert "dummy-test-token" not in evidence


def test_missing_key_blocks_all(
    extraction: Mock, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(runner, "gemini_api_key", lambda: None)
    report = runner.evaluate(live=True)
    assert all(r["error"] == "missing_credentials" for r in report["cases"])
    extraction.assert_not_called()


def test_cli_offline_and_partial_failure(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, extraction: Mock
) -> None:
    monkeypatch.setattr(runner, "DOCS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["evaluate_invoices"])
    assert runner.main() == 0
    extraction.assert_not_called()
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(sys, "argv", ["evaluate_invoices", "--liv"])
    with pytest.raises(SystemExit):
        runner.main()
    extraction.assert_not_called()
    monkeypatch.setattr(sys, "argv", ["evaluate_invoices", "--live"])
    extraction.side_effect = [
        OSError("private-header dummy-test-token"),
        *expected_invoices()[1:],
    ]
    assert runner.main() == 2
    raw = (tmp_path / "verification-results.json").read_text("utf-8")
    assert "private-header" not in raw and "dummy-test-token" not in raw
    results = json.loads(raw)
    assert results["cases"][0]["state"] == "failed"
    assert results["cases"][0]["rules_on_extraction"] is None
    assert results["cases"][2]["rules_on_extraction"]["matches_expected"]
    assert results["cases"][3]["rules_on_extraction"]["matches_expected"]


def test_isolated_fake_perfect_run(extraction: Mock) -> None:
    extraction.side_effect = expected_invoices()
    report = runner.evaluate(live=True)
    for row in report["cases"]:
        assert row["discrepancies"] == []
        assert row["rules_on_extraction"]["matches_expected"]
        assert row["actual"] == row["expected"]
    assert report["baseline"]["corrections"] == []
    assert report["human_confirmed"] is False
