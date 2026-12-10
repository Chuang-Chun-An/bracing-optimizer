"""Compare real unittest failure blocks with archived formal-GUI evidence.

Test identities normalize only the optional discovery ``tests.`` prefix.
An identity match alone never proves that a current failure is pre-existing.
The first actual project failure location and exception must also agree.
This tool reads logs only; it does not execute or suppress a test.
"""
from __future__ import annotations

import argparse
from collections import Counter
import csv
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
ARCHIVE = ROOT / "openspec/changes/archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/formal-gui"


def read_text(path):
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return raw.decode(encoding, errors="replace").replace("\r\n", "\n")


def identity(value):
    return value.removeprefix("tests.")


def blocks(text):
    pattern = (r"^={20,}\n(FAIL|ERROR): (.*?)\n-{20,}\n(.*?)"
               r"(?=\n={20,}\n|\n-{20,}\nRan \d|\Z)")
    result = []
    for kind, wrapped_header, body in re.findall(pattern, text, re.MULTILINE | re.DOTALL):
        # Archived PowerShell output physically wrapped long headers/frames.
        header = "".join(wrapped_header.splitlines())
        match = re.search(r"\((test[^()]*)\)", header)
        if not match:
            raise ValueError("Unrecognized unittest header: " + header)
        test_id = identity(match.group(1))
        subtest = header[match.end():].strip()
        frames = re.findall(
            r'  File "([^"]+)", line (\d+), in ([^\n]+)(?:\n([A-Za-z_][A-Za-z_0-9]*))?',
            body,
        )
        project_frames = []
        for filename, line, function, continuation in frames:
            filename = "".join(filename.splitlines()).replace("\\", "/")
            if "/support_distribution_uv/" not in filename:
                continue
            relative = filename.split("/support_distribution_uv/", 1)[1]
            # Function-name continuation is unindented in the wrapped log;
            # the next code source line always has indentation.
            project_frames.append({"file": relative, "line": int(line),
                                   "function": function + continuation})
        exceptions = list(re.finditer(
            r"^([A-Za-z_][\w.]*(?:Error|Exception|Failure|Warning))(?::[^\n]*)?$", body, re.MULTILINE,
        ))
        exception = exceptions[-1] if exceptions else None
        exception_type = exception.group(1) if exception else "<unparsed>"
        message = body[exception.end(1):].lstrip(":").strip() if exception else ""
        point = project_frames[-1] if project_frames else None
        result.append({
            "kind": kind, "test_identity": test_id, "subtest": subtest,
            "header": header, "first_project_failure_point": point,
            "exception_type": exception_type, "exception_message": message.strip(),
            "body": body,
        })
    return result


def same_point(before, after):
    # This is deliberately strict. A shifted line may still be historical, but
    # it needs explicit review instead of an automatic pre-existing label.
    a, b = before["first_project_failure_point"], after["first_project_failure_point"]
    return bool(a and b and a == b)


def main(args):
    log = Path(args.log)
    if not log.is_absolute():
        log = ROOT / log
    current_text = read_text(log)
    complete = bool(re.search(r"^Ran \d+ tests? in [\d.]+s$", current_text, re.MULTILINE))
    if not complete and not args.allow_incomplete:
        raise SystemExit("Suite summary is not present; refusing to triage an incomplete run.")
    old_log = ARCHIVE / "full-suite-formal-environment.txt"
    previous = blocks(read_text(old_log))
    if len(previous) != 40:
        raise ValueError("Expected 40 archived formal-GUI failure/error blocks, got " + str(len(previous)))
    old_rows = list(csv.DictReader(io.StringIO(read_text(ARCHIVE / "remaining-failures-triage.csv"))))
    old_classes = {}
    for row in old_rows:
        old_classes.setdefault(identity(row["test_identity"]), set()).add(row["classification"])
    old_by_key = {(row["kind"], row["test_identity"], row["subtest"]): row for row in previous}
    if len(old_by_key) != 40:
        raise ValueError("Archived block keys are not unique")
    current = blocks(current_text)
    ledger = []
    review_ids = set()
    for row in current:
        key = row["kind"], row["test_identity"], row["subtest"]
        old = old_by_key.get(key)
        point_match = bool(old and same_point(old, row))
        exception_match = bool(old and (
            old["exception_type"], old["exception_message"]
        ) == (row["exception_type"], row["exception_message"]))
        confirmed = point_match and exception_match and row["exception_type"] != "<unparsed>"
        classification = ("historical_same_failure_point_and_exception" if confirmed else
                          "historical_identity_requires_review" if old else "new_or_newly_exposed_requires_review")
        if not confirmed:
            review_ids.add("tests." + row["test_identity"])
        ledger.append({
            "kind": row["kind"], "test_identity": row["test_identity"], "subtest": row["subtest"],
            "classification": classification,
            "archived_classification": " | ".join(sorted(old_classes.get(row["test_identity"], ()))),
            "archived_identity_and_subtest_match": bool(old),
            "first_failure_point_match": point_match, "exception_match": exception_match,
            "current_first_failure_point": json.dumps(row["first_project_failure_point"], sort_keys=True),
            "archived_first_failure_point": json.dumps(old["first_project_failure_point"] if old else None, sort_keys=True),
            "current_exception": row["exception_type"] + ": " + row["exception_message"],
            "archived_exception": old["exception_type"] + ": " + old["exception_message"] if old else "",
            "evidence": str(old_log.relative_to(ROOT)) if confirmed else "explicit isolation/review still required",
        })
    destination = EVIDENCE / "tests" / args.label
    destination.mkdir(parents=True, exist_ok=False)
    with (destination / "remaining-failures-comparison.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(ledger[0]) if ledger else ["kind", "test_identity", "classification"])
        writer.writeheader()
        writer.writerows(ledger)
    (destination / "requires-isolation-test-identities.txt").write_text(
        "\n".join(sorted(review_ids)) + ("\n" if review_ids else ""), encoding="utf-8")
    summary = {
        "complete_suite_summary_present": complete,
        "archived_failure_error_blocks": len(previous), "current_failure_error_blocks": len(current),
        "current_unique_failed_or_error_methods": len({r["test_identity"] for r in current}),
        "classifications": dict(Counter(r["classification"] for r in ledger)),
        "requires_isolation_unique_methods": len(review_ids),
        "not_a_B2_regression_verdict": True,
        "rule": "Only identical test/subtest, project file/line/function and complete exception tail is a confirmed historical match; all other differences require evidence.",
        "log_sha256": {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                       for path in (log, old_log, ARCHIVE / "remaining-failures-triage.csv")},
    }
    (destination / "comparison-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default=str(EVIDENCE / "tests/full-suite-formal.txt"))
    parser.add_argument("--label", required=True)
    parser.add_argument("--allow-incomplete", action="store_true")
    main(parser.parse_args())
