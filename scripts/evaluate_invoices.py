"""Run from the repository root with python -m scripts.evaluate_invoices."""

import argparse
import json
import logging
from datetime import date, datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import Any

from invoiceguard.config import gemini_api_key, gemini_model
from invoiceguard.extraction import ExtractionError, extract_invoice
from invoiceguard.models import Invoice
from invoiceguard.repository import Repository
from invoiceguard.validation import ready_for_approval

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples"
DOCS = ROOT / "docs"
Record = dict[str, Any]


def load_cases() -> tuple[date, list[Record]]:
    dataset = json.loads((SAMPLES / "expected.json").read_text("utf-8"))
    cases = dataset["cases"]
    if [case["id"] for case in cases] != [f"INV-{i:02}" for i in range(1, 9)]:
        raise ValueError("Expected INV-01 through INV-08 in order")
    for case in cases:
        scans = {"INV-02", "INV-03", "INV-07"}
        extension = "png" if case["id"] in scans else "pdf"
        if case["file"] != f"{case['id']}.{extension}":
            raise ValueError("Unexpected sample filename")
        Invoice.model_validate_json(json.dumps(case["expected"]))
    return date.fromisoformat(dataset["as_of"]), cases


def differences(expected: Any, actual: Any, path: str = "") -> list[Record]:
    """Compare validated JSON exactly, including scale, nulls and row order."""
    changes = []
    if isinstance(expected, dict) and isinstance(actual, dict):
        for key in expected:
            field = f"{path}.{key}" if path else key
            changes.extend(differences(expected[key], actual[key], field))
    elif isinstance(expected, list) and isinstance(actual, list):
        for i in range(max(len(expected), len(actual))):
            changes.extend(differences(
                expected[i] if i < len(expected) else "<absent row>",
                actual[i] if i < len(actual) else "<absent row>",
                f"{path}[{i}]",
            ))
    elif expected != actual:
        changes.append({"field": path, "expected": expected, "actual": actual})
    return changes


def check(
    history: Repository, invoice: Invoice, today: date, case: Record
) -> Record:
    findings = history.check(invoice, today)
    observed = []
    for finding in findings:
        item = finding.model_dump(include={"code", "field", "severity"})
        if finding.match:
            item["matched_case"] = f"INV-{finding.match.record_id:02}"
        observed.append(item)
    status = (
        "Ready for approval" if ready_for_approval(findings, True)
        else "Needs review"
    )
    return {
        "findings": observed,
        "status_if_confirmed": status,
        "matches_expected": (
            observed == case["expected_findings"]
            and status == case["expected_status_if_confirmed"]
        ),
    }


def failure_kind(exc: ExtractionError) -> str:
    """Map application errors to fixed, credential-free labels."""
    message = str(exc).casefold()
    for hint, kind in (
        ("quota", "quota_or_rate_limit"),
        ("permissions", "credentials_or_permissions"),
        ("connection", "network_error"),
        ("unavailable", "model_or_service_unavailable"),
        ("incomplete", "incomplete_response"),
        ("empty", "empty_response"),
        ("invalid json", "invalid_json"),
        ("schema", "schema_error"),
        ("rejected", "request_rejected"),
    ):
        if hint in message:
            return kind
    return "extraction_error"


def request_sample(case: Record, result: Record) -> Invoice | None:
    path = SAMPLES / "invoices" / case["file"]
    mime = "image/png" if path.suffix == ".png" else "application/pdf"
    data = path.read_bytes()
    start = perf_counter()
    try:
        invoice = extract_invoice(data, mime)
    except ExtractionError as exc:
        result.update(state="failed", error=failure_kind(exc))
        return None
    except Exception:
        # SDK exceptions can include request headers and document content.
        result.update(state="failed", error="unexpected_extraction_failure")
        return None
    finally:
        result["elapsed_seconds"] = round(perf_counter() - start, 4)
    result["state"] = "extracted"
    return invoice


def evaluate(*, live: bool = False) -> Record:
    today, cases = load_cases()
    started = datetime.now(timezone.utc)
    clock = perf_counter()
    blocked = None
    key = gemini_api_key() if live else None
    if live and not key:
        blocked = "missing_credentials"
    model = gemini_model() if live else None
    if key and model and key in model:
        blocked = "invalid_model_configuration"
        model = None

    report: Record = {
        "mode": "live" if live else "offline",
        "started_utc": started.isoformat(),
        "as_of": today.isoformat(),
        "model": model,
        "confirmation": "Simulated for rule comparison only",
        "human_confirmed": False,
        "cases": [],
    }
    with TemporaryDirectory(prefix="invoiceguard-evaluation-") as temp:
        history = Repository(Path(temp) / "isolated.sqlite3")
        history.initialize()
        for case in cases:
            truth = Invoice.model_validate_json(json.dumps(case["expected"]))
            result = {
                **case, "state": "untested", "actual": None,
                "discrepancies": None, "rules_on_extraction": None,
                "elapsed_seconds": None, "error": None,
                "rules_on_truth": check(history, truth, today, case),
            }
            actual = None
            if blocked:
                result.update(state="blocked", error=blocked)
            elif live:
                actual = request_sample(case, result)
                if actual and key and key in actual.model_dump_json():
                    result.update(state="failed", error="unsafe_response")
                    actual = None
                if result["error"] in (
                    "quota_or_rate_limit", "credentials_or_permissions",
                ):
                    blocked = "stopped_after_" + result["error"]
            if actual is not None:
                result["actual"] = actual.model_dump(mode="json")
                result["discrepancies"] = differences(
                    case["expected"], result["actual"]
                )
                result["rules_on_extraction"] = check(
                    history, actual, today, case
                )
            report["cases"].append(result)
            if case["id"] == "INV-01":
                # Compare the original response BEFORE adding anything to SQL.
                seed = history.save(actual or truth, truth, False)
                if actual is None:
                    source = "Ground truth only. No usable baseline response."
                elif result["discrepancies"]:
                    source = "Corrected to ground truth for matching only."
                else:
                    source = "Extraction matched the independent baseline."
                report["baseline"] = {
                    "record_id": seed.record_id, "source": source,
                    "corrections": result["discrepancies"] or [],
                }
    report["elapsed_seconds"] = round(perf_counter() - clock, 4)
    return report


def rule_summary(rule: Record) -> str:
    codes = ", ".join(f["code"] for f in rule["findings"]) or "clear"
    return f"{codes} / {rule['status_if_confirmed']}"


def verification_log(report: Record) -> str:
    results = report["cases"]
    completed = [r for r in results if r["state"] == "extracted"]
    matched = sum(r["discrepancies"] == [] for r in completed)
    rules_ok = sum(r["rules_on_truth"]["matches_expected"] for r in results)
    coverage = (
        f"{matched} of {len(completed)} usable responses matched exactly."
        if completed else "No usable responses. Accuracy is unmeasured."
    )
    lines = [
        "# InvoiceGuard verification log", "",
        f"Live evaluation started {report['started_utc']}. "
        f"Elapsed time {report['elapsed_seconds']} seconds.",
        f"Rule date {report['as_of']}. Confirmation was simulated. "
        "Human comparison is pending.", "",
        f"{coverage} {len(results)} cases in the dataset. "
        f"Rules on ground truth matched {rules_ok} of {len(results)} cases.",
        "",
        "Only INV-01 was staged in temporary SQLite after its own check. "
        + report["baseline"]["source"],
        "The JSON artifact retains the uncorrected validated responses. "
        "Manual review must verify any differences against the source files.",
        "",
        "| Case | Extraction | Expected | Rules on truth | "
        "Rules on extraction | Seconds |",
        "|---|---|---|---|---|---|",
    ]
    for row in results:
        expected = rule_summary({
            "findings": row["expected_findings"],
            "status_if_confirmed": row["expected_status_if_confirmed"],
        })
        actual = row["rules_on_extraction"]
        state = row["state"]
        if row["error"]:
            state += " / " + row["error"]
        elif row["discrepancies"] is not None:
            state = "Exact" if not row["discrepancies"] else "Differs"
        elapsed = row["elapsed_seconds"]
        lines.append(
            f"| {row['id']} | {state} | {expected} | "
            f"{rule_summary(row['rules_on_truth'])} | "
            f"{rule_summary(actual) if actual else 'Untested'} | "
            f"{elapsed if elapsed is not None else '—'} |"
        )
    lines.extend(["", "## Field discrepancies", ""])
    for row in completed:
        for diff in row["discrepancies"]:
            lines.append(
                f"- {row['id']} · `{diff['field']}` differs. "
                "See the expected and actual values in the JSON artifact."
            )
    if not any(r["discrepancies"] for r in completed):
        lines.append(
            "No differences among available responses." if completed
            else "No responses were available for comparison."
        )
    lines.extend([
        "", "## Clerk comparison", "",
        "Pending. Compare each original with the JSON and record the case, "
        "observed value, correction, rule impact and reviewer date.",
    ])
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument(
        "--live", action="store_true",
        help="Send the eight synthetic samples to Gemini and write reports.",
    )
    live = parser.parse_args().live
    previous = logging.root.manager.disable
    try:
        if live:
            logging.disable(logging.CRITICAL)
        report = evaluate(live=live)
    finally:
        logging.disable(previous)
    rows = report["cases"]
    for row in rows:
        passed = row["rules_on_truth"]["matches_expected"]
        print(row["id"], "rules OK" if passed else "rule mismatch",
              row["error"] or row["state"])
    rules_failed = any(
        not r["rules_on_truth"]["matches_expected"] for r in rows
    )
    if not live:
        print("Offline only. Use --live for extraction.")
        return int(rules_failed)
    DOCS.mkdir(exist_ok=True)
    (DOCS / "verification-results.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )
    (DOCS / "verification-log.md").write_text(
        verification_log(report), encoding="utf-8"
    )
    if any(row["error"] for row in rows):
        return 2
    return int(rules_failed or any(
        row["discrepancies"]
        or not row["rules_on_extraction"]["matches_expected"]
        for row in rows
    ))


if __name__ == "__main__":
    raise SystemExit(main())
