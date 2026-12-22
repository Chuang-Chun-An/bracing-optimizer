"""Strict engineering snapshot comparison across the inert G4 audit delta.

Only the two explicitly added fields on BodyDisposition records are removed
for the pre-delta comparison. No exception is added to the performance
candidate-control check, and no engineering field or guard is ignored here.
"""
import argparse
from copy import deepcopy
import gzip
import hashlib
import json
from pathlib import Path

EVIDENCE = Path(__file__).resolve().parent
NEW_FIELDS = {"selected_source_ids", "source_audit"}
WORLD_FIELD = "_corner_brace_body_dispositions"


def load(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def differences(a, b):
    return sorted(key for key in set(a) | set(b) if not exact(a.get(key), b.get(key)))


def exact(a, b):
    # JSON spelling distinguishes signed zero while preserving ordered arrays.
    return json.dumps(a, sort_keys=True, ensure_ascii=True, separators=(",", ":")) == json.dumps(
        b, sort_keys=True, ensure_ascii=True, separators=(",", ":"))


def main(args):
    normal = EVIDENCE / "performance" / args.normal
    before = EVIDENCE / "after-final"
    old_world = load(before / "y05-third-world.json.gz")
    actual_world = load(normal / "world.json.gz")
    old_dispositions = old_world[WORLD_FIELD]
    actual_dispositions = actual_world[WORLD_FIELD]
    stripped = deepcopy(actual_world)
    audit_errors = []
    for index, row in enumerate(stripped[WORLD_FIELD]):
        for name in NEW_FIELDS:
            if name not in row:
                audit_errors.append([index, "missing_explicit_new_field", name])
        source_audit = row.get("source_audit")
        if not isinstance(source_audit, dict) or source_audit.get("root_key") != row["root_key"]:
            audit_errors.append([index, "missing_or_wrong_root_source_audit"])
        else:
            raw_refs = source_audit["raw_source_refs"]
            raw_indices = {raw["raw_index"] for raw in raw_refs}
            if raw_indices != set(range(len(raw_refs))):
                audit_errors.append([index, "raw_indices_are_not_original_finite_order"])
            source_indices = dict(source_audit["source_raw_indices"])
            if any(not set(indices) <= raw_indices for indices in source_indices.values()):
                audit_errors.append([index, "source_references_unknown_raw_index"])
            if any(not set(side) <= set(source_indices) for side in row.get("selected_source_ids", ())):
                audit_errors.append([index, "selected_source_missing_from_root_audit"])
            units = {unit["unit_key"]: unit for unit in source_audit["units"]}
            if not set(row["unit_keys"]) <= set(units):
                audit_errors.append([index, "body_unit_key_missing_from_root_audit"])
            for unit in units.values():
                if not set(unit["source_ids"]) <= set(source_indices) or not set(unit["raw_indices"]) <= raw_indices:
                    audit_errors.append([index, "unit_extent_outside_original_root_indices"])
        for name in NEW_FIELDS:
            row.pop(name, None)
    old_contains_new_fields = any(NEW_FIELDS & set(row) for row in old_dispositions)
    projection = load(normal / "projection.json.gz")
    reference_projection = load(before / "y05-third-projection.json.gz")
    review = load(normal / "review.json.gz")
    reference_review = load(before / "y05-third-review.json.gz")
    report = {
        "comparison": "post-G4 actual unobserved pipeline vs accepted pre-G4 after-final engineering snapshot",
        "normal_label": args.normal,
        "allowed_new_fields_only": [WORLD_FIELD + "[]." + name for name in sorted(NEW_FIELDS)],
        "pre_delta_reference_has_no_new_fields": not old_contains_new_fields,
        "disposition_counts": [len(old_dispositions), len(actual_dispositions)],
        "all_fields_exact": exact(projection, reference_projection),
        "field_count": len(projection),
        "projection_keys": sorted(projection),
        "projection_keys_equal": set(projection) == set(reference_projection),
        "projection_missing_fields": sorted(set(reference_projection) - set(projection)),
        "projection_extra_fields": sorted(set(projection) - set(reference_projection)),
        "correction_note": "An earlier derived label said 12 fields; direct inspection confirms all four captured projections have 11 top-level fields. Only the count/label is corrected; no capture or comparison scope changed.",
        "projection_differences": differences(reference_projection, projection),
        "all_original_world_fields_exact_after_explicit_new_field_removal": exact(stripped, old_world),
        "remaining_world_differences": differences(old_world, stripped),
        "private_guard_exact": exact(old_world.get("_corner_brace_review_guard"), actual_world.get("_corner_brace_review_guard")),
        "review_exact": exact(review, reference_review),
        "new_source_audit_structural_errors": audit_errors,
        "candidate_control_ignore_policy_changed": False,
    }
    if args.instrumented:
        instrumented = EVIDENCE / "performance" / args.instrumented
        report["instrumented_label"] = args.instrumented
        report["instrumented_vs_normal"] = {
            name: exact(load(instrumented / (name + ".json.gz")), load(normal / (name + ".json.gz")))
            for name in ("projection", "world", "review")
        }
    report["passed"] = (
        not old_contains_new_fields
        and len(old_dispositions) == len(actual_dispositions)
        and report["all_fields_exact"]
        and report["all_original_world_fields_exact_after_explicit_new_field_removal"]
        and report["review_exact"]
        and not audit_errors
        and all(report.get("instrumented_vs_normal", {}).values())
    )
    report["input_sha256"] = {
        str(path.relative_to(EVIDENCE)): hashlib.sha256(path.read_bytes()).hexdigest()
        for directory, names in ((normal, ("projection", "world", "review")),
                                 (before, ("y05-third-projection", "y05-third-world", "y05-third-review")))
        for name in names for path in [directory / (name + ".json.gz")]
    }
    target = EVIDENCE / "performance/metadata-delta-behavior-comparison.json"
    target.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in report.items() if key != "input_sha256"}))
    if not report["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--normal", default="normal-b2-01")
    parser.add_argument("--instrumented")
    main(parser.parse_args())
