"""Implementation Stage F/G capture for source-group Body selection (evidence only).

Run from the repository root with its standard virtual environment. This file
does not patch recognition behaviour; the record callback only observes routes.
"""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import datetime, timezone
from fractions import Fraction
import gzip
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / os.environ.get("B2_CAPTURE_DIR", "after-final")
sys.path.insert(0, str(ROOT))
B1_REFERENCE = ROOT / "openspec/changes/archive/2026-12-01-preserve-valid-corner-brace-railtrack-subwindows/evidence/after/y05-after-projection.json.gz"


def plain(value):
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, Fraction):
        return f"{value.numerator}/{value.denominator}"
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return {f.name: plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Mapping):
        return {str(key): plain(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((plain(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    # Runtime authority tokens are intentionally not portable identities. Keep
    # their type in audit output without non-deterministic memory addresses.
    return {"runtime_type": f"{type(value).__module__}.{type(value).__qualname__}"}


def write_json(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(payload), ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")


def write_gzip(path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0, compresslevel=9) as stream:
            stream.write(json.dumps(plain(payload), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8"))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True).stdout.decode("utf-8", errors="replace")


def protected_paths():
    paths = set()
    for name in ("dxf_import", "bracing_optimizer", "tests", "assets", "docs", "openspec/specs"):
        for path in (ROOT / name).rglob("*"):
            if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"}:
                paths.add(path)
    for pattern in ("*.py", "*.toml", "*.lock", "README.md", "AGENTS.md"):
        paths.update(path for path in ROOT.glob(pattern) if path.is_file())
    # Archived contracts and references remain immutable during implementation.
    paths.update(path for path in (ROOT / "openspec/changes/archive").rglob("*")
                 if path.is_file() and "__pycache__" not in path.parts and path.suffix not in {".pyc", ".pyo"})
    return sorted(paths)


def manifest():
    return {str(path.relative_to(ROOT)).replace("\\", "/"): {"sha256": sha256(path), "bytes": path.stat().st_size} for path in protected_paths()}


def environment():
    import tkinter as tk
    root = tk.Tk()
    root.withdraw()
    root.update()
    tk_result = {
        "root_created_updated_destroyed": True,
        "tcl_patchlevel": root.tk.call("info", "patchlevel"),
        "tk_patchlevel": root.tk.call("package", "require", "Tk"),
        "windowing_system": root.tk.call("tk", "windowingsystem"),
    }
    root.destroy()
    return {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "workspace": str(ROOT), "python_executable": sys.executable,
        "python_version": sys.version, "platform": platform.platform(),
        "git_revision": git("rev-parse", "HEAD").strip(),
        "git_status_porcelain": git("status", "--porcelain=v1", "--untracked-files=all"),
        "git_diff_stat": git("diff", "--stat"),
        "process_environment": {name: os.environ.get(name) for name in ("TCL_LIBRARY", "TK_LIBRARY", "VIRTUAL_ENV", "PYTHONPATH", "DISPLAY", "SESSIONNAME")},
        "tk": tk_result,
        "commands": [
            "$env:TCL_LIBRARY='C:\\Program Files\\Git\\mingw64\\lib\\tcl8.6'",
            "$env:TK_LIBRARY='C:\\Users\\ChunAn\\AppData\\Local\\Programs\\Python\\Python312\\tcl\\tk8.6'",
            ".venv\\Scripts\\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py init",
            ".venv\\Scripts\\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py capture <y05-third|y29-first|y1a|y05-first>",
            ".venv\\Scripts\\python.exe -B openspec/changes/select-complete-corner-brace-body-per-source-group/evidence/capture_baseline.py finalize",
        ],
        "timing_limit": "Capture wall times include route observation and serialization; these are baseline evidence, not a performance comparison.",
    }


def initialize():
    OUT.mkdir(parents=True, exist_ok=True)
    env = environment()
    write_json(OUT / "formal-gui-environment.json", env)
    snapshot = manifest()
    write_json(OUT / "source-asset-reference-manifest.json", {
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "git_revision": env["git_revision"],
        "git_status_porcelain": env["git_status_porcelain"],
        "files": snapshot,
        "scope": "Source, tests and fixtures, assets, docs, main specs, all archived planning/reference/evidence files. Excludes this active change evidence and bytecode.",
    })
    print(json.dumps({"stage": "init", "file_count": len(snapshot), "tk": env["tk"], "git_revision": env["git_revision"]}), flush=True)


def asset_paths():
    from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH, Y29_FIRST_FLOOR_DXF_PATH, Y1A_DXF_PATH, Y05_DXF_PATH
    return {"y05-third": Y05_THIRD_FLOOR_DXF_PATH, "y29-first": Y29_FIRST_FLOOR_DXF_PATH, "y1a": Y1A_DXF_PATH, "y05-first": Y05_DXF_PATH}


def capture(asset):
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation
    from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    from dxf_import.review_workflow import DXFReviewWorkflow
    from tests.corner_brace_end_plate_samples import sample_corner_groups

    path = asset_paths()[asset]
    initial_hash = sha256(path)
    importer = DXFImporter(path).read()
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    mapping = {layer: labels[label] for layer, label in default_layer_mapping_for_file(path).items() if layer in importer.layer_names}
    workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
    routes = {}
    original = _CornerBraceRecognitionOperation.record

    def observe(operation, route):
        original(operation, route)
        routes[route.root] = route

    print(json.dumps({"stage": "recognize-start", "asset": asset, "source_sha256": initial_hash}), flush=True)
    started = time.perf_counter()
    with patch.object(_CornerBraceRecognitionOperation, "record", observe):
        workflow.recognize(mapping)
    elapsed = time.perf_counter() - started
    world = workflow.world_result
    if world is None:
        raise AssertionError(f"{asset}: missing world result")
    assert initial_hash == sha256(path), f"{asset}: source DXF changed"
    roots = sorted((group.key, group.root_handle, group.layer, tuple(group.handles)) for group in sample_corner_groups(importer))
    diagnostics = [message for message in world.messages if message.role == "corner_brace" or message.code.startswith("CORNER_BRACE_")]
    ownership_debug = [row for row in world.entity_debug if row.status == "end_plate_ownership"]
    projection = plain({
        "source_sha256": initial_hash, "mapping": mapping, "roots": roots,
        "counts": {"roots": len(roots), "structured_bodies": len(world.corner_brace_body_evidence),
                   "formal_corner_braces": len(world.corner_braces), "relationship_assessments": len(world.corner_brace_relationship_assessments),
                   "admission_evidence": len(world._corner_brace_admission_evidence), "contact_positions": len(world._corner_brace_contact_positions),
                   "corner_diagnostics": len(diagnostics), "ownership_debug": len(ownership_debug)},
        "bodies": world.corner_brace_body_evidence, "formal_corner_braces": world.corner_braces,
        "relationship_assessments": world.corner_brace_relationship_assessments,
        "admission_evidence": world._corner_brace_admission_evidence,
        "contact_positions": [{"body_signature": signature, "position": position} for signature, position in world._corner_brace_contact_positions],
        "diagnostics": diagnostics, "ownership_debug": ownership_debug,
    })
    expected_counts = {"y05-third": (76, 602), "y29-first": (74, 227), "y1a": (52, 156), "y05-first": (65, 74)}
    expected_formal, expected_body = expected_counts[asset]
    summary = {
        "asset": asset, "source_path": str(path), "source_sha256": initial_hash,
        "counts": projection["counts"], "capture_recognition_seconds": elapsed,
        "expected_counts": {"formal_corner_braces": expected_formal, "structured_bodies": expected_body},
        "counts_match": len(world.corner_braces) == expected_formal and len(world.corner_brace_body_evidence) == expected_body,
        "message_counts": Counter((message.severity + ":" + message.code) for message in world.messages),
        "route_counts": Counter(route.route for route in routes.values()),
        "review_item_status_counts": Counter(item.status for item in workflow.review_items),
        "source_hash_preserved": initial_hash == sha256(path),
        "timing_limit": "Route-observed baseline capture; no before/after performance conclusion.",
    }
    write_gzip(OUT / f"{asset}-projection.json.gz", projection)
    from dxf_import.corner_brace_body_disposition import project_corner_brace_body_dispositions
    write_gzip(OUT / f"{asset}-body-dispositions.json.gz", project_corner_brace_body_dispositions(world))
    write_gzip(OUT / f"{asset}-world.json.gz", world)
    write_gzip(OUT / f"{asset}-review.json.gz", {"review_items": workflow.review_items, "problem_records": workflow.problem_records, "completion_status": workflow.completion_status()})
    route_rows = {}
    for root, route in sorted(routes.items()):
        deferred = route.deferred
        computation = route.computation
        geometry = deferred.geometry if deferred is not None else None
        bundle = route.bundle
        route_rows[root] = {
            "root": root, "route": route.route, "reasons": route.reasons,
            "proof": route.proof, "context": route.context,
            "bundle": bundle, "geometry": geometry,
            "admissions": route.admissions, "legacy_bodies": route.legacy_bodies,
            "unit_plan": route.unit_plan, "body_ranking": route.body_ranking,
            "ownership": computation,
            "stopped_candidate_count": len(route.stopped_candidates),
        }
    write_gzip(OUT / f"{asset}-root-ledger.json.gz", route_rows)
    if asset == "y05-third":
        with gzip.open(B1_REFERENCE, "rt", encoding="utf-8") as stream:
            approved = json.load(stream)
        compare = {key: projection.get(key) == approved.get(key) for key in sorted(set(projection) | set(approved))}
        write_json(OUT / "y05-third-b1-reference-comparison.json", {
            "reference": str(B1_REFERENCE.relative_to(ROOT)), "reference_sha256": sha256(B1_REFERENCE),
            "reference_counts": approved["counts"], "current_counts": projection["counts"],
            "fields_exact": compare, "all_fields_exact": all(compare.values()),
        })
        root = "corner_brace:18B0"
        row = route_rows[root]
        row["published_bodies"] = [body for body in projection["bodies"] if body["group_key"] == root]
        row["diagnostics"] = [message for message in projection["diagnostics"] if "18B0" in message["source_handles"]]
        row["formal_corner_braces"] = [body for body in projection["formal_corner_braces"] if body.get("body_geometry_evidence", {}).get("group_key") == root]
        write_gzip(OUT / "18B0-ledger.json.gz", row)
        summary["b1_reference_all_fields_exact"] = all(compare.values())
        summary["18B0"] = {
            "raw_count": len(routes[root].bundle.raw), "physical_support_count": len(routes[root].bundle.supports),
            "body_count": len(routes[root].deferred.geometry.bodies), "admitted_count": sum(a.admitted for a in routes[root].admissions),
            "stopped_count": sum(not a.admitted for a in routes[root].admissions),
            "stopped_reasons": Counter(reason for a in routes[root].admissions if not a.admitted for reason in a.rejection_reasons),
            "formal_count": len(row["formal_corner_braces"]),
        }
    write_json(OUT / f"{asset}-summary.json", summary)
    print(json.dumps(plain(summary), ensure_ascii=False), flush=True)
    if not summary["counts_match"]:
        raise AssertionError(f"{asset}: counts do not match approved planning ledger")


def finalize():
    recorded = json.loads((OUT / "source-asset-reference-manifest.json").read_text(encoding="utf-8"))["files"]
    current = manifest()
    missing = sorted(set(recorded) - set(current))
    added = sorted(set(current) - set(recorded))
    changed = sorted(path for path in recorded.keys() & current.keys() if recorded[path] != current[path])
    summaries = {asset: json.loads((OUT / f"{asset}-summary.json").read_text(encoding="utf-8")) for asset in asset_paths()}
    result = {
        "protected_file_count": len(recorded), "missing_protected_files": missing,
        "added_protected_files": added, "changed_protected_files": changed,
        "protected_files_unchanged": not missing and not added and not changed,
        "all_asset_counts_match": all(item["counts_match"] for item in summaries.values()),
        "asset_counts": {asset: row["counts"] for asset, row in summaries.items()},
        "baseline_only": True, "performance_conclusion": "inconclusive",
        "b1_performance_conclusion_preserved": "inconclusive",
    }
    write_json(OUT / "baseline-integrity-summary.json", result)
    print(json.dumps(result), flush=True)
    if not result["all_asset_counts_match"] or not result["protected_files_unchanged"]:
        raise AssertionError("Baseline integrity requires review before implementation")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("init", "capture", "finalize"))
    parser.add_argument("asset", nargs="?")
    args = parser.parse_args()
    if args.action == "init":
        initialize()
    elif args.action == "capture":
        if args.asset not in asset_paths():
            parser.error("capture requires a known asset")
        capture(args.asset)
    else:
        finalize()
