"""Check approved spec synchronization and archive file preservation."""

import hashlib
import json
import re
import sys
from pathlib import Path

from sync_archive_specs import MAIN, ROOT, requirements


archived = "--archived" in sys.argv
active = ROOT / "openspec/changes/add-single-support-reoptimization"
archive = ROOT / "openspec/changes/archive/2026-10-18-add-single-support-reoptimization"
change = archive if archived else active
assert change.resolve().is_relative_to(ROOT.resolve())
assert change.is_dir()
report = {}
for capability in ("single-support-reoptimization", "support-adjacency"):
    delta = (change / "specs" / capability / "spec.md").read_text(encoding="utf-8")
    current = (MAIN / capability / "spec.md").read_text(encoding="utf-8")
    additions = requirements(delta)
    actual = requirements(current)
    for name, block in additions.items():
        assert actual[name] == block
    preserved = 0
    if capability == "support-adjacency":
        baseline = Path(__file__).with_name("support_adjacency_before_archive_sync.md").read_text(encoding="utf-8")
        original = requirements(baseline)
        for name, block in original.items():
            assert actual[name] == block
        preserved = len(original)
        assert current.split("## Purpose", 1)[1].split("## Requirements", 1)[0] == baseline.split("## Purpose", 1)[1].split("## Requirements", 1)[0]
    assert len(actual) == len(additions) + preserved
    assert not re.search(r"^## (ADDED|MODIFIED|REMOVED|RENAMED) Requirements$", current, re.M)
    report[capability] = {"matched": len(additions), "preserved": preserved}

tasks = (change / "tasks.md").read_text(encoding="utf-8")
markers = re.findall(r"^\s*-\s*\[([^\]]*)\]", tasks, re.M)
assert len(markers) == 24 and all(marker.strip().lower() == "x" for marker in markers)
manifest = {
    str(path.relative_to(change)): hashlib.sha256(path.read_bytes()).hexdigest()
    for path in change.rglob("*") if path.is_file()
}
manifest_path = Path(__file__).with_name("archive_file_manifest.json")
if archived:
    assert not active.exists()
    assert manifest == json.loads(manifest_path.read_text(encoding="utf-8"))
else:
    assert not archive.exists()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
assert ".openspec.yaml" in manifest
print(json.dumps({"archived": archived, "tasks_complete": len(markers), "specs": report, "files_verified": len(manifest)}, ensure_ascii=True))
