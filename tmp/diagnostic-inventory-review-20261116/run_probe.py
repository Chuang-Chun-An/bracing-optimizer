"""Temporary read-only review runner; never a production or test change."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SCOPES = [
    "dxf_import", "bracing_optimizer", "tests", "docs", "openspec",
    ".agents/skills", "tools", "README.md", "AGENTS.md", "main.py",
    "pyproject.toml", "uv.lock",
]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
sys.dont_write_bytecode = True


def snapshot() -> dict[str, str]:
    files = subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z", "--", *SCOPES],
        cwd=ROOT,
    ).decode("utf-8").split("\0")
    return {
        name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        for name in sorted(set(files)) if name and (ROOT / name).is_file()
    }


def save(name: str, value: object) -> None:
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def run(group: str, names: list[str]) -> int:
    suite = unittest.defaultTestLoader.loadTestsFromNames(names)
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    log = stream.getvalue()
    (OUT / f"{group}.log").write_text(log, encoding="utf-8")
    summary = {
        "command": [sys.executable, "-B", str(Path(__file__).resolve()), group, *names],
        "test_names": names,
        "tests_run": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failures": [{"test": test.id(), "traceback": trace} for test, trace in result.failures],
        "errors": [{"test": test.id(), "traceback": trace} for test, trace in result.errors],
        "skipped": [{"test": test.id(), "reason": reason} for test, reason in result.skipped],
        "returncode": 0 if result.wasSuccessful() else 1,
    }
    save(f"{group}.json", summary)
    print(json.dumps({k: v for k, v in summary.items() if k != "command"}, ensure_ascii=True))
    return summary["returncode"]


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("group")
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    if args.group == "snapshot-before":
        before = snapshot()
        save("scope-before.json", before)
        print(json.dumps({"protected_files": len(before)}))
    elif args.group == "snapshot-after":
        before = json.loads((OUT / "scope-before.json").read_text(encoding="utf-8"))
        after = snapshot()
        changed = [name for name in before if after.get(name) != before[name]]
        added = sorted(after.keys() - before.keys())
        save("scope-after.json", after)
        save("scope-check.json", {"before_count": len(before), "after_count": len(after), "changed_or_missing": changed, "added": added})
        print(json.dumps({"protected_files": len(after), "changed_or_missing": changed, "added": added}))
        raise SystemExit(bool(changed or added))
    else:
        raise SystemExit(run(args.group, args.names))
