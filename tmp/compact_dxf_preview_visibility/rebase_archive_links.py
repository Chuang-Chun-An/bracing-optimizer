"""Keep archived reading-navigation links pointing at their original targets."""
from pathlib import Path
import json
import os
import re

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "openspec/changes/compact-dxf-preview-visibility"
ARCHIVE = ROOT / "openspec/changes/archive/2026-10-14-compact-dxf-preview-visibility"
assert ARCHIVE.is_dir() and not OLD.exists()
changed = []
checked = 0
for path in ARCHIVE.rglob("*.md"):
    old_path = OLD / path.relative_to(ARCHIVE)
    original = path.read_text(encoding="utf-8")

    def rebase(match: re.Match[str]) -> str:
        global checked
        href = match.group(1)
        if href.startswith("#") or re.match(r"^[a-zA-Z]+:", href):
            return match.group(0)
        target, marker, anchor = href.partition("#")
        resolved = (old_path.parent / target).resolve()
        if resolved.is_relative_to(OLD):
            resolved = ARCHIVE / resolved.relative_to(OLD)
        assert resolved.exists(), (path, href, resolved)
        checked += 1
        replacement = Path(os.path.relpath(resolved, path.parent)).as_posix()
        if marker:
            replacement += marker + anchor
        return "](" + replacement + ")"

    updated = re.sub(r"\]\(([^)]+)\)", rebase, original)
    if updated != original:
        path.write_text(updated, encoding="utf-8", newline="\n")
        changed.append(path.relative_to(ARCHIVE).as_posix())
print(json.dumps({"links_checked": checked, "rebased_files": changed}))
