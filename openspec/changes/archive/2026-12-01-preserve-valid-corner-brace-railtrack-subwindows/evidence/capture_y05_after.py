"""Capture the B1 Y05 result without modifying the official DXF or fixtures."""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, fields, is_dataclass
from fractions import Fraction
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "after"
sys.path.insert(0, str(ROOT))


def plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {field.name: plain(getattr(value, field.name)) for field in fields(value)}
    if isinstance(value, dict):
        return {str(plain(key)): plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list, set, frozenset)):
        return [plain(item) for item in value]
    return repr(value)


def stable(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def write_gzip(path, payload):
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=9) as stream:
        json.dump(payload, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def main():
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
    from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    from dxf_import.review_workflow import DXFReviewWorkflow
    from tests.corner_brace_end_plate_samples import sample_corner_groups
    from tests.current_y05_corner_brace_baseline import load_current_y05_corner_brace_baseline
    from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH

    OUT.mkdir(parents=True, exist_ok=True)
    path = Y05_THIRD_FLOOR_DXF_PATH
    before_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    importer = DXFImporter(path).read()
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {
        layer: labels[label]
        for layer, label in default_layer_mapping_for_file(path).items()
        if layer in importer.layer_names
    }
    workflow = DXFReviewWorkflow(
        importer,
        path,
        support_design_enabled=True,
        support_design_version=2,
    )
    latest = {}
    original_record = _CornerBraceRecognitionOperation.record

    def record(operation, route):
        original_record(operation, route)
        latest[route.root] = route

    started = time.perf_counter()
    with patch.object(_CornerBraceRecognitionOperation, "record", record):
        workflow.recognize(mapping)
    elapsed = time.perf_counter() - started
    after_hash = hashlib.sha256(path.read_bytes()).hexdigest()
    if before_hash != after_hash:
        raise AssertionError("Official Y05 DXF changed during read-only capture")
    world = workflow.world_result
    if world is None:
        raise AssertionError("Y05 recognition produced no world result")

    roots = tuple(
        sorted(
            (group.key, group.root_handle, group.layer, tuple(group.handles))
            for group in sample_corner_groups(importer)
        )
    )
    diagnostics = tuple(
        asdict(message)
        for message in world.messages
        if message.role == "corner_brace" or message.code.startswith("CORNER_BRACE_")
    )
    ownership_debug = tuple(
        asdict(row) for row in world.entity_debug if row.status == "end_plate_ownership"
    )
    projection = plain({
        "source_sha256": before_hash,
        "mapping": mapping,
        "roots": roots,
        "counts": {
            "roots": len(roots),
            "structured_bodies": len(world.corner_brace_body_evidence),
            "formal_corner_braces": len(world.corner_braces),
            "relationship_assessments": len(world.corner_brace_relationship_assessments),
            "admission_evidence": len(world._corner_brace_admission_evidence),
            "contact_positions": len(world._corner_brace_contact_positions),
            "corner_diagnostics": len(diagnostics),
            "ownership_debug": len(ownership_debug),
        },
        "bodies": tuple(asdict(body) for body in world.corner_brace_body_evidence),
        "formal_corner_braces": tuple(asdict(body) for body in world.corner_braces),
        "relationship_assessments": tuple(
            asdict(item) for item in world.corner_brace_relationship_assessments
        ),
        "admission_evidence": tuple(
            asdict(item) for item in world._corner_brace_admission_evidence
        ),
        "contact_positions": tuple(
            {"body_signature": signature, "position": asdict(position)}
            for signature, position in world._corner_brace_contact_positions
        ),
        "diagnostics": diagnostics,
        "ownership_debug": ownership_debug,
    })
    expected = load_current_y05_corner_brace_baseline()

    expected_bodies = {item["signature"]: item for item in expected["bodies"]}
    actual_bodies = {item["signature"]: item for item in projection["bodies"]}
    expected_admissions = {
        item["body_signature"]: item for item in expected["admission_evidence"]
    }
    actual_admissions = {
        item["body_signature"]: item for item in projection["admission_evidence"]
    }
    new_body_signatures = sorted(set(actual_bodies) - set(expected_bodies))
    new_admission_signatures = sorted(set(actual_admissions) - set(expected_admissions))
    missing_bodies = sorted(set(expected_bodies) - set(actual_bodies))
    missing_admissions = sorted(set(expected_admissions) - set(actual_admissions))
    changed_bodies = sorted(
        signature for signature in set(expected_bodies) & set(actual_bodies)
        if expected_bodies[signature] != actual_bodies[signature]
    )
    changed_admissions = sorted(
        signature for signature in set(expected_admissions) & set(actual_admissions)
        if expected_admissions[signature] != actual_admissions[signature]
    )

    expected_diagnostics = Counter(stable(item) for item in expected["diagnostics"])
    actual_diagnostics = Counter(stable(item) for item in projection["diagnostics"])
    expected_debug = Counter(stable(item) for item in expected["ownership_debug"])
    actual_debug = Counter(stable(item) for item in projection["ownership_debug"])

    new_bodies_by_root = Counter(
        actual_bodies[signature]["group_key"] for signature in new_body_signatures
    )
    new_admissions_by_verdict = Counter(
        (
            actual_admissions[signature]["admitted"],
            tuple(actual_admissions[signature]["rejection_reasons"]),
        )
        for signature in new_admission_signatures
    )

    h350 = {}
    for handle in (
        "181D", "18AD", "15A5", "178D", "1941", "19D1", "19D2", "19D3",
        "18B0", "18B1", "18AE", "18AF", "19D4", "19D5", "19D6", "19D7",
    ):
        root = "corner_brace:" + handle
        route = latest[root]
        geometry = route.deferred.geometry
        h350[root] = {
            "route": route.route,
            "reasons": plain(route.reasons),
            "raw_count": len(route.bundle.raw) if route.bundle is not None else None,
            "physical_support_count": len(route.bundle.supports) if route.bundle is not None else None,
            "tracks": plain(geometry.tracks),
            "pairs": plain(geometry.pairs),
            "raw_bodies": plain(geometry.bodies),
            "admissions": plain(route.admissions),
            "stopped_candidates": len(route.stopped_candidates),
            "ownership": plain(route.computation.assessment) if route.computation is not None else None,
            "selected_bodies": plain(route.computation.selected_bodies) if route.computation is not None else [],
            "ambiguous": route.computation.ambiguous if route.computation is not None else None,
            "published_bodies": [
                body for body in projection["bodies"] if body["group_key"] == root
            ],
            "formal_corner_braces": [
                body for body in projection["formal_corner_braces"]
                if body.get("body_geometry_evidence", {}).get("group_key") == root
            ],
            "diagnostics": [
                item for item in projection["diagnostics"]
                if handle in item["source_handles"]
            ],
        }

    summary = {
        "source_sha256": before_hash,
        "read_only_hash_preserved": before_hash == after_hash,
        "elapsed_seconds": elapsed,
        "counts": projection["counts"],
        "baseline_counts": expected["counts"],
        "old_bodies_missing": missing_bodies,
        "old_bodies_changed": changed_bodies,
        "old_admissions_missing": missing_admissions,
        "old_admissions_changed": changed_admissions,
        "new_body_count": len(new_body_signatures),
        "new_bodies_by_root": dict(sorted(new_bodies_by_root.items())),
        "new_admission_count": len(new_admission_signatures),
        "new_admissions_by_verdict": [
            {
                "admitted": key[0],
                "rejection_reasons": list(key[1]),
                "count": count,
            }
            for key, count in sorted(new_admissions_by_verdict.items(), key=lambda item: stable(item[0]))
        ],
        "formal_corner_braces_exact": projection["formal_corner_braces"] == expected["formal_corner_braces"],
        "relationship_assessments_exact": projection["relationship_assessments"] == expected["relationship_assessments"],
        "contact_positions_exact": projection["contact_positions"] == expected["contact_positions"],
        "diagnostics_removed": [json.loads(row) for row in sorted((expected_diagnostics-actual_diagnostics).elements())],
        "diagnostics_added": [json.loads(row) for row in sorted((actual_diagnostics-expected_diagnostics).elements())],
        "ownership_debug_removed": [json.loads(row) for row in sorted((expected_debug-actual_debug).elements())],
        "ownership_debug_added": [json.loads(row) for row in sorted((actual_debug-expected_debug).elements())],
    }
    write_gzip(OUT / "y05-after-projection.json.gz", projection)
    write_gzip(OUT / "y05-h350-after-ledger.json.gz", h350)
    (OUT / "y05-after-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(json.dumps({
        "elapsed_seconds": elapsed,
        "counts": projection["counts"],
        "old_bodies_missing": len(missing_bodies),
        "old_bodies_changed": len(changed_bodies),
        "old_admissions_missing": len(missing_admissions),
        "old_admissions_changed": len(changed_admissions),
        "new_bodies_by_root": dict(sorted(new_bodies_by_root.items())),
        "new_admissions_by_verdict": summary["new_admissions_by_verdict"],
        "formal_exact": summary["formal_corner_braces_exact"],
        "relationships_exact": summary["relationship_assessments_exact"],
        "positions_exact": summary["contact_positions_exact"],
        "diagnostic_delta": [len(summary["diagnostics_removed"]), len(summary["diagnostics_added"])],
        "ownership_debug_delta": [len(summary["ownership_debug_removed"]), len(summary["ownership_debug_added"])],
    }, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
