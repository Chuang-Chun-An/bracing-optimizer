import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
FOLDER = Path(__file__).parent
source = "openspec/changes/add-dxf-elevation-display-filter"
target = "openspec/changes/archive/2026-10-19-add-dxf-elevation-display-filter"
assert not (ROOT / source).exists()
assert (ROOT / target / ".openspec.yaml").is_file()
manifest = json.loads((FOLDER / "archive-before.json").read_text(encoding="utf8"))
for path, expected in manifest.items():
    relative = path.replace(source + "/", target + "/", 1) if path.startswith(source + "/") else path
    assert hashlib.sha256((ROOT / relative).read_bytes()).hexdigest() == expected, relative

before = (FOLDER / "archive-before/docs/DEVELOPMENT_HISTORY.md").read_text(encoding="utf8")
after = (ROOT / "docs/DEVELOPMENT_HISTORY.md").read_text(encoding="utf8")
key = "2026-10-19-add-dxf-elevation-display-filter"
entry = re.compile(r'<!-- codex-archive-log:entry-start key="' + key + r'" -->\n.*?'
    r'<!-- codex-archive-log:entry-end key="' + key + r'" -->\n\n', re.S)
assert len(entry.findall(after)) == 1
assert entry.sub("", after) == before, "History content outside the new entry changed"
result = {"archive": target, "files_verified": len(manifest), "all_hashes_match": True,
    "metadata_preserved": True, "active_change_absent": True,
    "history_status": "updated", "history_previous_content_preserved": True,
    "known_test_limitations_retained": "pre-existing mappingproxy error and missing fixture skip"}
(FOLDER / "archive-final-verification.json").write_text(json.dumps(result, indent=2), encoding="utf8")
print(json.dumps(result, indent=2))
