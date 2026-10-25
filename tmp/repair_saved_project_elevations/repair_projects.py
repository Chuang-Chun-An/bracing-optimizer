"""One-time repair of the two explicitly authorized saved projects and samples.

Scope: current row contract plus user-confirmed first-floor datum of 0 mm.
Preserve geometry, settings, DXF state/assets, and saved results. Back up exact
original bytes; validate all staged files before replacing any project file.
This does not change the application's legacy-file compatibility policy.
"""

from __future__ import annotations

import copy
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

from bootstrap import build_project_service
from bracing_optimizer.application.member_elevations import ID_FIELDS
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.domain.support_required_joints import empty_required_joint_data
from bracing_optimizer.infrastructure.project_persistence import DxfStatus, ProjectSerializer


ROOT = Path(__file__).resolve().parents[2]
CASE_NAMES = ("Y05車站第一層支撐", "Y29車站第一層支撐")
DATUM_MM = 0  # User confirmed both first floors as the relative datum.


def repaired_payload(original: dict) -> dict:
    payload = copy.deepcopy(original)
    assert payload["schema_version"] in (3, 4)
    assert payload["dxf_workflow_status"] == "COMPLETED"
    assert payload["result"] is None, "Do not silently migrate saved solver results."
    payload["schema_version"] = 4
    for row in payload["input_data"]["struts"]:
        if "TargetJackRegion" in row:
            assert not {"JackCount", "TargetJackRegions", "RequiredJoints"} & row.keys()
            region = row.pop("TargetJackRegion")
            assert type(region) is int and region > 0
            row["JackCount"] = 1
            row["TargetJackRegions"] = [region]
            row["RequiredJoints"] = empty_required_joint_data()
    assert "member_elevations" not in payload
    payload["member_elevations"] = {
        "format_version": 1,
        **{
            table: {row[field]: DATUM_MM for row in payload["input_data"][table]}
            for table, field in ID_FIELDS.items()
        },
    }
    return payload


def main() -> None:
    backup = Path(__file__).resolve().parent / ("backup_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
    backup.mkdir()
    service = build_project_service()
    staged = []
    for directory in ("project_cases", "assets/project_cases"):
        for name in CASE_NAMES:
            path = ROOT / directory / name / "project.json"
            original_bytes = path.read_bytes()
            original = json.loads(original_bytes)
            payload = repaired_payload(original)
            ProjectSerializer.validate_for_load(payload)
            data = service.hydrate_project(payload).project_data
            report = ProjectDataValidator().validate(data)
            assert report.valid, report.errors
            newline = "\r\n" if b"\r\n" in original_bytes else "\n"
            text = json.dumps(payload, ensure_ascii=False, indent=2)
            if original_bytes.endswith(b"\n"):
                text += "\n"
            encoded = text.replace("\n", newline).encode("utf-8")
            saved_original = backup / directory / name / "project.json"
            saved_original.parent.mkdir(parents=True)
            saved_original.write_bytes(original_bytes)
            temporary = path.with_name("project.json.elevation-repair.tmp")
            assert not temporary.exists()
            temporary.write_bytes(encoded)
            assert json.loads(temporary.read_bytes()) == payload
            ProjectSerializer.validate_for_load(json.loads(temporary.read_bytes()))
            source = path.parent / "source/source.dxf"
            source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
            staged.append((path, temporary, original_bytes, payload, source_hash))

    replaced = []
    try:
        for path, temporary, original_bytes, payload, source_hash in staged:
            assert path.read_bytes() == original_bytes, "Project changed during repair."
            os.replace(temporary, path)
            replaced.append((path, original_bytes))
            loaded = service.load_project(path)
            assert loaded.payload == payload
            assert loaded.dxf_status_report.status == DxfStatus.READY
            assert ProjectDataValidator().validate(loaded.hydrated_project.project_data).valid
            assert hashlib.sha256((path.parent / "source/source.dxf").read_bytes()).hexdigest() == source_hash
            print(f"OK {path.relative_to(ROOT)}: " + ", ".join(
                f"{table}={len(payload['member_elevations'][table])}"
                for table in ID_FIELDS
            ), flush=True)
    except BaseException:
        for path, original_bytes in reversed(replaced):
            path.write_bytes(original_bytes)
        raise
    finally:
        for _, temporary, _, _, _ in staged:
            temporary.unlink(missing_ok=True)
    print(f"BACKUP {backup.relative_to(ROOT)}", flush=True)


if __name__ == "__main__":
    main()
