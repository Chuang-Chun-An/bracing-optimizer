"""Freeze approved prospective expectations in a test-only inline module.

This one-time evidence tool reads planning output. The generated test module
does not read change evidence, alter a saved reference, or derive expectations
from the implementation under test.
"""
from pathlib import Path
import gzip
import hashlib
import json
import pprint

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent


def load(path):
    if path.suffix == ".gz":
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            return json.load(stream)
    return json.loads(path.read_text(encoding="utf-8"))


def digest(value):
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()


before = load(EVIDENCE / "before/y05-third-projection.json.gz")
planned = load(EVIDENCE / "planned/y05-prospective-projection.json")
units = {row["root"]: row for row in load(
    EVIDENCE / "planned/y05-prospective-unit-ledger.json")}
old_signatures = {row["body_geometry_evidence"]["signature"]
                  for row in before["formal_corner_braces"]}
contacts = dict(planned["contact_positions"])
expected = {}
for formal in planned["formal_corner_braces"]:
    body = formal["body_geometry_evidence"]
    signature = body["signature"]
    if signature in old_signatures:
        continue
    root = body["group_key"]
    unit = units[root]
    assert len(unit["winners"]) == 1
    relationship = dict(formal["relationship_assessment"])
    assert relationship.pop("body_signature") == signature
    ownership = unit["active_ownership"]
    expected[root] = {
        "physical_signature": signature,
        "core_signature": unit["winners"][0],
        "formal_id": formal["id"],
        "source_handles": body["source_handles"],
        "width_mm": body["rail_separation_mm"],
        "body_midline": body["midline"],
        "formal_axis": [formal["world_start"], formal["world_end"]],
        "relationship": relationship,
        "contact_position": contacts[signature],
        "complete_formal_sha256": digest(formal),
        "contour_count": ownership["contour_count"],
        "anchored_outline_count": len(ownership["outlines"]),
        "ownership_components": ownership["components"],
    }
assert len(expected) == 16
values = {
    "EXPECTED_FORMAL_ROOT_ORDER": tuple(
        row["body_geometry_evidence"]["group_key"]
        for row in planned["formal_corner_braces"]),
    "EXPECTED_B1_BODY_TUPLE_SHA256": digest(before["bodies"]),
    "EXPECTED_B1_ADMISSION_FACTS_SHA256": digest(sorted(
        before["admission_evidence"], key=lambda row: row["body_signature"])),
    "EXPECTED_ADMISSION_ORDER_SHA256": digest([
        row["body_signature"] for row in planned["admissions"]]),
    "EXPECTED_NEW_FORMALS": expected,
}
header = '''"""Approved B2 prospective expectations, independent of runtime evidence.

The 16 engineering rows were frozen from the pre-implementation Stage A
prospective proof. The B1 digests preserve all 602 original Body and admission
facts; the historical 509-row fixture remains unchanged. Display ordering is
explicit so adding 16 formals does not hide unrelated ID or geometry changes.
No product code imports this test-only ledger.
"""
import hashlib
import json


def projection_sha256(value):
    """Hash the complete ordered JSON value, including every engineering field."""
    return hashlib.sha256(json.dumps(
        value, ensure_ascii=True, sort_keys=True, separators=(",", ":"),
    ).encode("utf-8")).hexdigest()


'''
text = header + "\n\n".join(
    name + " = " + pprint.pformat(value, sort_dicts=False, width=110)
    for name, value in values.items()
) + "\n"
target = ROOT / "tests/corner_brace_body_selection_expected.py"
target.write_text(text, encoding="utf-8")
manifest = {
    "basis": "approved Stage A pre-implementation prospective proof, never current output",
    "runtime_evidence_dependency": False,
    "preserved_historical_fixture": "tests/fixtures/corner_brace_current_y05/third-floor-baseline.json.gz",
    "old_formals_preserved": 60,
    "new_formals": 16,
    "body_facts_preserved": 602,
    "stopped_admissions_preserved": 387,
    "display_mapping_exception": ["formal.id", "formal.candidate_points[].component_id", "ownership_debug.output_ids"],
    "input_sha256": {
        str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (
            EVIDENCE / "before/y05-third-projection.json.gz",
            EVIDENCE / "planned/y05-prospective-projection.json",
            EVIDENCE / "planned/y05-prospective-unit-ledger.json",
        )
    },
    "generated_test_helper_sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
}
(EVIDENCE / "tests/stage-g-y05-oracle-contract-update.json").write_text(
    json.dumps(manifest, indent=2, ensure_ascii=True) + "\n", encoding="utf-8")
print(json.dumps({"target": str(target), "new_formals": len(expected),
                  "bytes": target.stat().st_size}, ensure_ascii=True))
