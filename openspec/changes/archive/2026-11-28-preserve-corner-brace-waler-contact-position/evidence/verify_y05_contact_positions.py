"""Fresh, read-only Y05 verification for this change; writes evidence only."""

from __future__ import annotations

from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import sys
import time


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def close(first, second, tolerance=1e-6):
    if isinstance(first, (int, float)) and isinstance(second, (int, float)):
        return math.isclose(float(first), float(second), abs_tol=tolerance, rel_tol=0.0)
    if isinstance(first, (list, tuple)) and isinstance(second, (list, tuple)):
        return len(first) == len(second) and all(close(a, b, tolerance) for a, b in zip(first, second))
    return first == second


def main():
    from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    from dxf_import.review_workflow import DXFReviewWorkflow
    from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH

    path = Y05_THIRD_FLOOR_DXF_PATH
    source_sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
    prior_path = ROOT / "tmp/y05-corner-brace-root-cause-20261127/y05-h300-identity-flow.json"
    prior = json.loads(prior_path.read_text(encoding="utf-8"))
    if source_sha256 != prior["source_sha256"]:
        raise RuntimeError("Y05 source changed after the approved root-cause baseline")
    prior_by_root = {row["root"]: row for row in prior["all_cases"]}

    importer = DXFImporter(path).read()
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {
        layer: labels[label]
        for layer, label in default_layer_mapping_for_file(path).items()
        if layer in importer.layer_names
    }
    workflow = DXFReviewWorkflow(
        importer, path, support_design_enabled=True, support_design_version=2,
    )
    started = time.perf_counter()
    workflow.recognize(mapping)
    elapsed = time.perf_counter() - started
    world = workflow.world_result
    if world is None:
        raise RuntimeError("Fresh recognition did not produce a world result")

    admissions = {row.body_signature: row for row in world._corner_brace_admission_evidence}
    positions = dict(world._corner_brace_contact_positions)
    current_walers_by_subject = {
        waler.split_subject.identity: waler
        for waler in world.walers
        if waler.split_subject is not None
    }
    rows = []
    for corner in world.corner_braces:
        body = corner.body_geometry_evidence
        relationship = corner.relationship_assessment
        if body is None or relationship is None or body.group_key not in prior_by_root:
            continue
        prior_row = prior_by_root[body.group_key]
        admission = admissions.get(body.signature)
        position = positions.get(body.signature)
        previous_admission = prior_row["admission"]
        previous_body = prior_row["body"]
        exact_previous_waler = next(
            item for item in prior_row["current_waler_members"]
            if item["is_exact_admission_member"]
        )
        previous_strut = prior_row["current_strut_members"][0]
        current_exact_waler = current_walers_by_subject.get(
            exact_previous_waler["durable_subject"]
        )
        contributor = (
            position.contributors[0]
            if position is not None and len(position.contributors) == 1
            else None
        )
        rows.append({
            "root": body.group_key,
            "corner_brace_id": corner.id,
            "body_signature": body.signature,
            "width_mm": body.rail_separation_mm,
            "midline": body.midline,
            "selected_support_ids": body.selected_track_ids,
            "terminal_plate_evidence": body.terminal_plate_evidence,
            "visible_lengths_mm": admission.visible_lengths_mm if admission else None,
            "waler_position": position.point if position else None,
            "waler_contributors": [
                {
                    "source_handles": item.source_handles,
                    "subject": item.subject.identity if item.subject is not None else None,
                    "line": item.line,
                    "scope_key": item.scope_key,
                }
                for item in (position.contributors if position else ())
            ],
            "assessment_waler_source_handles": relationship.waler_source_handles,
            "assessment_waler_subject": (
                relationship.waler_subject.identity
                if relationship.waler_subject is not None else None
            ),
            "current_exact_waler_id": (
                current_exact_waler.id if current_exact_waler is not None else None
            ),
            "strut_source_handles": relationship.strut_source_handles,
            "finite_intersections": relationship.finite_intersections,
            "checks": {
                "width_same": close(body.rail_separation_mm, previous_body["rail_separation_mm"]),
                "midline_same": close(body.midline, previous_body["midline"]),
                "selected_supports_same": tuple(body.selected_track_ids)
                    == tuple(previous_admission["selected_support_ids"]),
                "visible_lengths_same": admission is not None and close(
                    admission.visible_lengths_mm, previous_admission["visible_lengths_mm"]
                ),
                "waler_position_same": position is not None and close(
                    position.point, previous_admission["finite_intersections"][0]
                ),
                "single_contributor": contributor is not None,
                "waler_subject_same": contributor is not None
                    and contributor.subject is not None
                    and contributor.subject.identity == exact_previous_waler["durable_subject"],
                "assessment_waler_subject_same": relationship.waler_subject is not None
                    and relationship.waler_subject.identity
                        == exact_previous_waler["durable_subject"],
                "current_waler_subject_exists": current_exact_waler is not None,
                "strut_identity_same": tuple(relationship.strut_source_handles)
                    == tuple(previous_strut["source_identity"]),
                "formal_relationship": relationship.hard_valid,
            },
        })

    h300_roots = set(prior_by_root)
    current_relationship_failures = tuple(
        message for message in world.messages
        if message.code == "CORNER_BRACE_RELATIONSHIP_UNRESOLVED"
        and "reason=current_active_relationship_changed" in message.message
        and any(f"corner_brace:{handle}" in h300_roots for handle in message.source_handles)
    )
    all_current_relationship_failures = tuple(
        message for message in world.messages
        if message.code == "CORNER_BRACE_RELATIONSHIP_UNRESOLVED"
        and "reason=current_active_relationship_changed" in message.message
    )
    check_counts = Counter(
        name for row in rows for name, passed in row["checks"].items() if passed
    )
    message_counts = Counter(message.code for message in world.messages)
    payload = {
        "source": str(path.relative_to(ROOT)),
        "source_sha256": source_sha256,
        "mapping": mapping,
        "elapsed_seconds": elapsed,
        "world_counts": {
            "formal_corner_braces": len(world.corner_braces),
            "structured_bodies": len(world.corner_brace_body_evidence),
            "relationship_assessments": len(world.corner_brace_relationship_assessments),
            "admission_evidence": len(world._corner_brace_admission_evidence),
            "contact_positions": len(world._corner_brace_contact_positions),
        },
        "h300": {
            "expected_roots": len(h300_roots),
            "formal_rows": len(rows),
            "check_counts": dict(sorted(check_counts.items())),
            "current_relationship_failure_count": len(current_relationship_failures),
            "all_current_relationship_failure_count": len(all_current_relationship_failures),
        },
        "message_counts": dict(sorted(message_counts.items())),
        "rows": sorted(rows, key=lambda row: row["root"]),
    }
    target = OUT / "y05-contact-position-verification.json"
    target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "output": str(target.relative_to(ROOT)),
        "elapsed_seconds": elapsed,
        "world_counts": payload["world_counts"],
        "h300": payload["h300"],
        "message_counts": payload["message_counts"],
    }, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
