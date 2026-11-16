"""Preserve local reference targets when packaging this change for archive."""
from pathlib import Path
import os
import re

root = Path(__file__).resolve().parents[2]
source = root / "openspec/changes/suspend-design-zone-preview-annotations"
destination = root / "openspec/changes/archive/2026-11-10-suspend-design-zone-preview-annotations"
assert source.is_dir() and not destination.exists()
assert source.resolve().is_relative_to(root) and destination.resolve().is_relative_to(root)
count = 0
for file in source.rglob("*.md"):
    future = destination / file.relative_to(source)
    content = file.read_text(encoding="utf-8")
    def replace(match):
        global count
        target = match.group(2)
        if ":" in target or target.startswith(("#", "/")):
            return match.group(0)
        path_part, separator, anchor = target.partition("#")
        resolved = (file.parent / path_part).resolve()
        assert resolved.exists(), (file, target)
        if resolved.is_relative_to(source):
            return match.group(0)
        rebased = Path(os.path.relpath(resolved, future.parent)).as_posix()
        count += 1
        return match.group(1) + rebased + (separator + anchor if separator else "") + ")"
    updated = re.sub(r"(\[[^\]\n]*\]\()([^\)\n]+)\)", replace, content)
    if updated != content:
        file.write_text(updated, encoding="utf-8")
print(f"Rebased {count} external local links for archive placement")
