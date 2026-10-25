"""Reconcile externally updated source evidence; preserve diagram semantics."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

base = Path(__file__).resolve().parent
root = base.parents[1]
snapshot = base / "source-snapshot"
changed = "dxf_import/dialog.py"
manifest = json.loads((base / "snapshot-manifest.json").read_text(encoding="utf-8"))
old_revision = manifest["snapshot_revision"]
shutil.copyfile(root / changed, snapshot / changed)
subprocess.run(["git", "add", "--", changed], cwd=snapshot, check=True)
subprocess.run(["git", "-c", "user.name=Archify Evidence", "-c", "user.email=archify-evidence@localhost",
                "-c", "commit.gpgsign=false", "commit", "--quiet", "-m", "Reconcile preview visibility source update"], cwd=snapshot, check=True)
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=snapshot).decode().strip()


def refresh(value):
    if isinstance(value, dict):
        if value.get("path") == changed and value.get("line", 0) > 1962:
            value["line"] += 33
            value["end_line"] += 33
        return {k: refresh(v) for k, v in value.items()}
    if isinstance(value, list):
        return [refresh(v) for v in value]
    if isinstance(value, str):
        return value.replace(old_revision, revision).replace("dialog.py:8282–8331", "dialog.py:8315–8364")
    return value


for name in ("candidate.json", "evidence.json"):
    data = refresh(json.loads((base / name).read_text(encoding="utf-8")))
    if name == "candidate.json":
        data["meta"]["repository"]["revision"] = revision
    (base / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
for f in manifest["files"]:
    if f["path"] == changed:
        f["sha256"] = hashlib.sha256((root / changed).read_bytes()).hexdigest()
manifest["snapshot_revision"] = revision
manifest["reconciliation"] = "DXF Dialog gained 33 preview visibility UI lines during analysis; topology unchanged; downstream evidence line ranges updated."
(base / "snapshot-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(revision)
