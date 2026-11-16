from pathlib import Path
import re

root = Path(__file__).resolve().parents[2]
name = "2026-11-10-suspend-design-zone-preview-annotations"
archive = root / "openspec/changes/archive" / name
main = root / "openspec/specs/design-zone-preview-annotations/spec.md"
delta = (archive / "specs/design-zone-preview-annotations/spec.md").read_text(encoding="utf-8")
added = delta.split("## ADDED Requirements\n", 1)[1].split("## REMOVED Requirements\n", 1)[0].strip()
assert main.read_text(encoding="utf-8").split("## Requirements\n", 1)[1].strip() == added
for file in [*archive.rglob("*.md"), main]:
    for target in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
        if ":" not in target and not target.startswith("#"):
            assert (file.parent / target.split("#", 1)[0]).exists(), (file, target)
assert (archive / ".openspec.yaml").is_file()
assert not (root / "openspec/changes/suspend-design-zone-preview-annotations").exists()
history = (root / "docs/DEVELOPMENT_HISTORY.md").read_text(encoding="utf-8")
assert history.count(f'entry-start key="{name}"') == 1
print("Archive, exact spec match, local links, metadata, and unique history entry: PASS")
