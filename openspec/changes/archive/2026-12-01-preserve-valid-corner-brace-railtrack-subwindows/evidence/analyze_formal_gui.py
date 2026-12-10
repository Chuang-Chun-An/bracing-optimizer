from __future__ import annotations

import json
import re
from pathlib import Path


CHANGE = Path(__file__).resolve().parent
FORMAL = CHANGE / "formal-gui"
AFTER = CHANGE / "after"


def _read_formal_log() -> str:
    return (FORMAL / "full-suite-formal-environment.txt").read_text(
        encoding="utf-16"
    )


def _join_wrapped(value: str) -> str:
    return re.sub(r"\r?\n", "", value).strip()


def _failure_blocks(text: str) -> list[dict[str, str]]:
    marker = r"={70,}\r?\n"
    block_pattern = re.compile(
        marker
        + r"(FAIL|ERROR):\s+(.*?)\r?\n-{70,}\r?\n"
        + r"(.*?)(?="
        + marker
        + r"|\r?\n-{70,}\r?\nRan\s+\d+\s+tests)",
        re.DOTALL,
    )
    blocks = []
    for kind, raw_header, body in block_pattern.findall(text):
        header = _join_wrapped(raw_header)
        identity_match = re.search(r"\((test_[^)]+)\)", header)
        identity = identity_match.group(1) if identity_match else header
        trace_lines = [line.strip() for line in body.splitlines() if line.strip()]
        exception = trace_lines[-1] if trace_lines else ""
        blocks.append(
            {
                "kind": kind,
                "header": header,
                "identity": identity,
                "exception": exception,
            }
        )
    return blocks


def main() -> None:
    text = _read_formal_log()
    blocks = _failure_blocks(text)
    previous = json.loads(
        (AFTER / "full-test-suite-failure-summary.json").read_text(encoding="utf-8")
    )["blocks"]
    previous_identities = {
        match.group(1)
        for block in previous
        if (match := re.search(r"\((test_[^)]+)\)", block["test"]))
    }
    payload = {
        "failure_entries": len(blocks),
        "previous_failure_identity_count": len(previous_identities),
        "blocks": [
            {
                **block,
                "present_in_previous_full_run": block["identity"]
                in previous_identities,
            }
            for block in blocks
        ],
    }
    (FORMAL / "formal-failure-blocks.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=True, indent=2))


if __name__ == "__main__":
    main()
