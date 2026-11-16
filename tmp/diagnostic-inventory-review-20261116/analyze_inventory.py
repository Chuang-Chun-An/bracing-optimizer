"""Read-only AST census and runtime observations for this review only."""
from __future__ import annotations

import ast
from dataclasses import asdict, fields
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
sys.dont_write_bytecode = True

import test_dxf_review_items as review
import dxf_import.validation as validation
from dxf_import.models import DXFImportResult, GeometryTolerances
from dxf_import.waler_contact_face import WALER_CONTACT_GEOMETRY_POLICY

TOKEN = "WALER_CONTACT_GEOMETRY_POLICY"
FIELD = "waler_contact_geometry_policy"


def save(name: str, value: object) -> None:
    (OUT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def export_value_nodes(tree: ast.AST) -> set[ast.AST]:
    """Census export-name literal locations; does not change the real scanner."""
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            result.update(ast.walk(node.value))
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
            result.update(ast.walk(node.value))
    return result


producer_codes = review._producer_diagnostic_codes()
catalogue = validation.DXF_REVIEW_DIAGNOSTIC_CODES
categories = [validation.PRESERVE_MESSAGE_CODES, validation.FORMATTER_DESCRIPTION_CODES, validation.FALLBACK_DESCRIPTION_CODES]
overlap = (categories[0] & categories[1]) | (categories[0] & categories[2]) | (categories[1] & categories[2])
literal_calls: set[str] = set()
outside_export: set[str] = set()
export_occurrences = []
token_occurrences = []
special = {"dxf_import/validation.py", "dxf_import/support_pairing.py"}
per_file = []
for relative in review._DIAGNOSTIC_PRODUCER_PATHS:
    source = (ROOT / relative).read_text(encoding="utf-8")
    tree = ast.parse(source)
    export_nodes = export_value_nodes(tree)
    direct = review._literal_validation_message_codes(tree)
    literal_calls.update(direct)
    lexical = set()
    non_export = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
            continue
        if node.value == TOKEN:
            token_occurrences.append({"path": relative, "line": node.lineno, "ast_type": type(node).__name__, "in_export_names": node in export_nodes})
        if not (review._DIAGNOSTIC_LITERAL_PATTERN.fullmatch(node.value) and "_" in node.value and not node.value.endswith("_")):
            continue
        lexical.add(node.value)
        if node in export_nodes:
            export_occurrences.append({"path": relative, "line": node.lineno, "value": node.value})
        else:
            non_export.add(node.value)
    outside_export.update(direct if relative in special else non_export)
    per_file.append({"path": relative, "mode": "literal ValidationMessage code argument" if relative in special else "all uppercase string constants", "lexical_distinct": len(lexical), "direct_literal_ValidationMessage_codes": sorted(direct)})

roles = review._importer_engineering_roles(ast.parse((ROOT / "dxf_import/importer.py").read_text(encoding="utf-8")))
generated = {f"{role.upper()}_RECOGNITION_FAILED" for role in roles} | {f"{role.upper()}_CENTERLINE_FAILED" for role in roles if role != "waler"}
outside_export.update(generated)
outside_export -= review._NON_MESSAGE_UPPERCASE_LITERALS

try:
    validation.assert_problem_code_catalog_complete(tuple(producer_codes))
except ValueError as exc:
    actual_assertion = str(exc)
else:
    actual_assertion = None
validation.assert_problem_code_catalog_complete(tuple(catalogue))

sample = review._result()
debug = sample.to_debug_dict()
summary = sample.summary()
result_field = next(f for f in fields(DXFImportResult) if f.name == FIELD)
runtime = {
    "symbol_type": type(WALER_CONTACT_GEOMETRY_POLICY).__name__,
    "value": WALER_CONTACT_GEOMETRY_POLICY,
    "element_types": [type(x).__name__ for x in WALER_CONTACT_GEOMETRY_POLICY],
    "matches_diagnostic_regex": bool(review._DIAGNOSTIC_LITERAL_PATTERN.fullmatch(str(WALER_CONTACT_GEOMETRY_POLICY))),
    "value_string_matches_diagnostic_regex": bool(review._DIAGNOSTIC_LITERAL_PATTERN.fullmatch(WALER_CONTACT_GEOMETRY_POLICY[0])),
    "default_result_field": getattr(sample, FIELD),
    "field_repr": result_field.repr,
    "field_compare": result_field.compare,
    "field_in_canonical_debug_serialization": FIELD in debug,
    "field_in_summary": FIELD in summary,
    "field_in_generic_dataclasses_asdict": FIELD in asdict(sample),
    "symbol_or_value_in_debug_json": any(x in json.dumps(debug, ensure_ascii=False) for x in (TOKEN, FIELD, WALER_CONTACT_GEOMETRY_POLICY[0])),
}

refs = []
files = sorted(set([*ROOT.joinpath("dxf_import").rglob("*.py"), *ROOT.joinpath("bracing_optimizer").rglob("*.py"), *ROOT.joinpath("tests").rglob("*.py"), *ROOT.joinpath("tools").rglob("*.py"), ROOT / "main.py"]))
for path in files:
    source = path.read_text(encoding="utf-8-sig")
    if not any(x in source for x in (TOKEN, FIELD, WALER_CONTACT_GEOMETRY_POLICY[0])):
        continue
    lines = source.splitlines()
    tree = ast.parse(source)
    names = []
    for node in ast.walk(tree):
        match = (
            isinstance(node, ast.Name) and node.id in {TOKEN, FIELD}
            or isinstance(node, ast.Attribute) and node.attr in {TOKEN, FIELD}
            or isinstance(node, ast.Constant) and node.value in {TOKEN, FIELD, WALER_CONTACT_GEOMETRY_POLICY[0]}
            or isinstance(node, ast.alias) and node.name == TOKEN
            or isinstance(node, ast.keyword) and node.arg == FIELD
        ) if not isinstance(node, ast.Constant) or isinstance(node.value, (str, int, float, type(None))) else False
        if match:
            names.append({"line": node.lineno, "node": type(node).__name__, "source": lines[node.lineno - 1].strip()})
    refs.append({"path": path.relative_to(ROOT).as_posix(), "references": sorted(names, key=lambda n: n["line"])})

archive = ROOT / "openspec/changes/archive/2026-11-16-optimize-dxf-preview-visibility-refresh"
apply_before = json.loads((archive / "evidence/apply/before-manifest.json").read_text(encoding="utf-8"))
protected = [*review._DIAGNOSTIC_PRODUCER_PATHS, "tests/test_dxf_review_items.py"]
hashes = {name: {"apply_before": apply_before[name], "current": hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name in protected}
assert all(row["apply_before"] == row["current"] for row in hashes.values())

inventory = {
    "producer_paths": list(review._DIAGNOSTIC_PRODUCER_PATHS),
    "scanner_distinct_tokens": len(producer_codes),
    "catalogue_count": len(catalogue),
    "extra": sorted(producer_codes - catalogue),
    "missing_from_scanner": sorted(catalogue - producer_codes),
    "duplicate_description_source_classes": sorted(overlap),
    "category_counts": [len(x) for x in categories],
    "catalogue_self_consistency": "PASS; independent of the failed scanner equality",
    "actual_catalogue_assertion_on_scanned_inventory": actual_assertion,
    "token_string_constant_occurrences": token_occurrences,
    "export_string_occurrences_matching_lexical_pattern": export_occurrences,
    "existing_non_message_classification": sorted(review._NON_MESSAGE_UPPERCASE_LITERALS),
    "engineering_roles": roles,
    "explicit_generated_codes": sorted(generated),
    "literal_ValidationMessage_only_count": len(literal_calls),
    "catalogue_not_in_direct_literal_ValidationMessage_calls": sorted(catalogue - literal_calls),
    "census_outside_export_names_with_original_special_cases_and_generation_count": len(outside_export),
    "census_outside_exports_extra": sorted(outside_export - catalogue),
    "census_outside_exports_missing": sorted(catalogue - outside_export),
    "dialog_in_scanner_paths": "dxf_import/dialog.py" in review._DIAGNOSTIC_PRODUCER_PATHS,
    "per_file": per_file,
}
save("inventory-analysis.json", inventory)
save("constant-ownership.json", {"runtime": runtime, "references": refs})
save("preview-independence-sha256.json", hashes)
print(json.dumps({"scanner_count": len(producer_codes), "catalogue_count": len(catalogue), "extra": inventory["extra"], "missing": inventory["missing_from_scanner"], "duplicate_classes": sorted(overlap), "string_occurrences": token_occurrences, "non_export_census_count": len(outside_export), "non_export_extra": sorted(outside_export - catalogue), "non_export_missing": sorted(catalogue - outside_export), "direct_ValidationMessage_count": len(literal_calls), "runtime": runtime, "reference_files": [r["path"] for r in refs]}, ensure_ascii=True))
