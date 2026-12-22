"""Separate normal wall evidence from instrumented attribution; never benchmark math.

Each invocation is a fresh process. No command checks out a revision or changes
source/assets. Candidate pre-B2 isolation must pass the strict saved projection
check before it is eligible as a comparison control.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from functools import wraps
import gzip
import hashlib
import importlib
import importlib.util
import json
import os
from pathlib import Path
import platform
import sys
import threading
import time
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("body_group_baseline_evidence", EVIDENCE / "capture_baseline.py")
baseline = importlib.util.module_from_spec(spec)
spec.loader.exec_module(baseline)

# Inclusive scopes overlap by design. Exclusive values subtract only child
# scopes from this table, never claim CPU time of an entire engineering phase.
HOOKS = (
    ("dxf_import.corner_brace_body_selection", "_prove_corner_brace_body_units", "grouping"),
    ("dxf_import.corner_brace_body_ranking", "_rank_corner_brace_body_units", "ranking"),
    ("dxf_import.corner_brace_recognition", "_build_canonical_geometry", "core"),
    ("dxf_import.corner_brace_recognition", "_canonical_terminal_cuts", "terminal_cuts"),
    ("dxf_import.corner_brace_recognition", "_canonical_finite_ownership", "ownership_adapter"),
    ("dxf_import.corner_brace_end_plate_ownership", "classify_corner_brace_end_plates", "ownership_total"),
    ("dxf_import.corner_brace_end_plate_ownership", "build_finite_source_graph", "contours"),
    ("dxf_import.corner_brace_end_plate_ownership", "anchor_end_plate_outlines", "outlines"),
    ("dxf_import.corner_brace_end_plate_ownership", "_rail_terminal_evidence", "anchoring"),
    ("dxf_import.corner_brace_end_plate_ownership", "_subsidiary_relations", "ownership_relations"),
    ("dxf_import.corner_brace_end_plate_ownership", "_resolve_component", "ownership_resolution"),
    ("dxf_import.recognition", "_corner_brace_body_provenance_view", "provenance_view"),
    ("dxf_import.recognition", "_corner_brace_admission_stop_message", "diagnostic_stop_payload"),
    ("dxf_import.corner_brace_diagnostics", "_isolate_canonical_corner_candidates", "diagnostic_projection"),
    ("dxf_import.corner_brace_end_plate_ownership", "ownership_debug_summary", "diagnostic_ownership_debug"),
    ("dxf_import.importer", "_collect_corner_brace_admission_evidence", "provenance_materialization"),
    ("dxf_import.corner_brace_body_disposition", "_corner_brace_root_source_audit", "provenance_runtime_audit"),
    ("dxf_import.recognition", "_refine_corner_brace_axis_intersections", "relationship_revalidation"),
)

# These aliases are imported before installation. Reuse the same observed
# wrapper, rather than missing partition probes/legacy ownership/debug calls
# or wrapping the same invocation twice. None is a memo dependency predicate.
ALIASES = (
    ("dxf_import.corner_brace_body_selection", "_build_canonical_geometry",
     "dxf_import.corner_brace_recognition", "_build_canonical_geometry"),
    ("dxf_import.recognition", "classify_corner_brace_end_plates",
     "dxf_import.corner_brace_end_plate_ownership", "classify_corner_brace_end_plates"),
    ("dxf_import.importer", "ownership_debug_summary",
     "dxf_import.corner_brace_end_plate_ownership", "ownership_debug_summary"),
)


def _root(args, kwargs, inherited="<drawing>"):
    for value in (*args, *kwargs.values()):
        if isinstance(value, str) and value.startswith("corner_brace:"):
            return value
        for name in ("root_key", "group_key", "corner_brace_group_key", "root", "key"):
            candidate = getattr(value, name, None)
            if isinstance(candidate, str) and candidate.startswith("corner_brace:"):
                return candidate
    return inherited


class Attribution:
    def __init__(self):
        self.local = threading.local()
        self.events = []
        self.counts = Counter()
        self.routes = {}

    def stack(self):
        if not hasattr(self.local, "stack"):
            self.local.stack = []
        return self.local.stack

    def count(self, key, value=1):
        stack = self.stack()
        root = stack[-1]["root"] if stack else "<drawing>"
        self.counts[(root, key)] += value

    def wrap(self, function, phase):
        @wraps(function)
        def observed(*args, **kwargs):
            stack = self.stack()
            inherited = stack[-1]["root"] if stack else "<drawing>"
            row = {"id": len(self.events), "phase": phase, "root": _root(args, kwargs, inherited),
                   "parent_id": stack[-1]["id"] if stack else None, "child_seconds": 0.0,
                   "purpose": "partition_probe" if phase == "core" and any(e["phase"] == "grouping" for e in stack) else "original_operation"}
            self.events.append(row)
            stack.append(row)
            started = time.perf_counter()
            try:
                result = function(*args, **kwargs)
                if phase == "core":
                    for name in ("tracks", "pairs", "bodies"):
                        self.count(phase + ".returned_" + name, len(getattr(result, name)))
                elif phase == "contours":
                    self.count("contours.returned", len(result.contours))
                elif phase == "outlines":
                    self.count("outlines.returned", len(result))
                    self.count("outlines.body_terminal_contour_loop_bound", 2 * len(args[3]) * len(args[4].contours))
                elif phase == "terminal_cuts":
                    self.count("terminal_cuts.returned", len(result))
                elif phase == "provenance_runtime_audit":
                    self.count("provenance.source_audits")
                    self.count("provenance.geometry_source_index_rows", len(result.source_raw_indices))
                    self.count("provenance.raw_source_reference_rows", len(result.raw_source_refs))
                    self.count("provenance.unit_summary_rows", len(result.units))
                return result
            finally:
                row["inclusive_seconds"] = time.perf_counter() - started
                row["exclusive_of_observed_children_seconds"] = max(0.0, row["inclusive_seconds"] - row["child_seconds"])
                stack.pop()
                if stack:
                    stack[-1]["child_seconds"] += row["inclusive_seconds"]
        return observed

    @contextmanager
    def install(self):
        from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
        from dxf_import.corner_brace_end_plate_geometry import _RootJunctionMemo
        import dxf_import.corner_brace_body_selection as selection
        original_record = Operation.record
        original_query = _RootJunctionMemo._query
        original_group_junction = selection.finite_junctions

        def record(operation, route):
            original_record(operation, route)
            self.routes[route.root] = route

        def query(owner, *args, **kwargs):
            self.count("finite_junction.memo_requests")
            enabled_before = owner._enabled
            if not enabled_before or not owner._context_valid():
                self.count("finite_junction.memo_disabled_or_invalid_requests")
            before = len(owner._entries)
            result = original_query(owner, *args, **kwargs)
            self.count("finite_junction.memo_entry_additions", max(0, len(owner._entries) - before))
            if enabled_before and not owner._enabled:
                self.count("finite_junction.memo_disabled_inside_query")
            return result

        def group_junction(*args, **kwargs):
            self.count("grouping.finite_contact_comparisons")
            return original_group_junction(*args, **kwargs)

        with ExitStack() as stack:
            originals = {(module, attribute): getattr(importlib.import_module(module), attribute)
                         for module, attribute, _phase in HOOKS}
            for module, attribute, phase in HOOKS:
                target = importlib.import_module(module)
                stack.enter_context(patch.object(target, attribute, self.wrap(getattr(target, attribute), phase)))
            for module, attribute, owner, owner_attribute in ALIASES:
                target = importlib.import_module(module)
                if getattr(target, attribute) is not originals[(owner, owner_attribute)]:
                    raise RuntimeError("Unexpected observer alias: " + module + "." + attribute)
                stack.enter_context(patch.object(target, attribute,
                    getattr(importlib.import_module(owner), owner_attribute)))
            # These methods/selection-only alias are outside all original memo
            # dependency identity tuples. Geometry predicates/getters stay intact.
            stack.enter_context(patch.object(Operation, "record", record))
            stack.enter_context(patch.object(_RootJunctionMemo, "_query", query))
            stack.enter_context(patch.object(selection, "finite_junctions", group_junction))
            for name, phase in (("_stopped_evidence", "diagnostic_stopped_evidence"),
                                ("finalize_body_dispositions", "diagnostic_finite_finalization"),
                                ("finalize_result_body_dispositions", "diagnostic_result_finalization")):
                function = getattr(Operation, name)
                observed = self.wrap(function, phase)
                stack.enter_context(patch.object(Operation, name, staticmethod(observed) if name == "_stopped_evidence" else observed))
            yield self

    def report(self):
        totals = defaultdict(lambda: {"calls": 0, "inclusive_seconds": 0.0, "exclusive_of_observed_children_seconds": 0.0})
        for row in self.events:
            bucket = totals[(row["root"], row["phase"], row["purpose"])]
            bucket["calls"] += 1
            for key in ("inclusive_seconds", "exclusive_of_observed_children_seconds"):
                bucket[key] += row[key]
        roots = {}
        for key, route in sorted(self.routes.items()):
            geometry = getattr(route.deferred, "geometry", None)
            ranking = getattr(route, "body_ranking", None)
            assessment = getattr(route.computation, "assessment", None)
            roots[key] = {
                "route": route.route, "raw": len(route.bundle.raw) if route.bundle else None,
                "supports": len(route.bundle.supports) if route.bundle else None,
                "tracks": len(geometry.tracks) if geometry else None,
                "pairs": len(geometry.pairs) if geometry else None,
                "bodies": len(geometry.bodies) if geometry else None,
                "admitted": sum(a.admitted for a in route.admissions),
                "units": len(ranking.unit_outcomes) if ranking else None,
                "active": len(ranking.active_signatures) if ranking and ranking.usable else sum(a.admitted for a in route.admissions),
                "contours": assessment.contour_count if assessment else None,
                "outlines": len(assessment.outlines) if assessment else None,
                "single_unit_multi_admitted_set": bool(ranking and ranking.ready and len(ranking.unit_outcomes) == 1 and sum(a.admitted for a in route.admissions) > 1),
            }
        focus = [key for key, row in roots.items() if row["single_unit_multi_admitted_set"]]
        aggregates = []
        for scope, members in (("all_roots", set(roots)), ("single_unit_multi_admitted", set(focus)), ("drawing_only", {"<drawing>"})):
            phases = defaultdict(lambda: {"calls": 0, "inclusive_seconds": 0.0, "exclusive_of_observed_children_seconds": 0.0})
            for (root, phase, purpose), value in totals.items():
                if root in members:
                    bucket = phases[(phase, purpose)]
                    for key in bucket:
                        bucket[key] += value[key]
            aggregates.extend(dict(scope=scope, phase=phase, purpose=purpose, **value)
                              for (phase, purpose), value in sorted(phases.items()))
        return {"events": self.events, "phase_totals": [dict(root=root, phase=phase, purpose=purpose, **value) for (root, phase, purpose), value in sorted(totals.items())],
                "phase_aggregates": aggregates,
                "execution_counts": [{"root": root, "kind": key, "count": value} for (root, key), value in sorted(self.counts.items())],
                "root_counts": roots, "single_unit_multi_admitted_roots": focus,
                "warning": "Inclusive phases overlap and MUST NOT be summed. Exclusive values exclude only observed child hooks. Instrumented wall time is not normal wall time; loop_bound is an opportunity count, not actual predicate executions."}


@contextmanager
def candidate_pre_b2_control(enabled):
    if not enabled:
        yield
        return
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
    from dxf_import.corner_brace_body_selection import _CornerBraceBodyUnitPlan
    from dxf_import.corner_brace_body_ranking import _rank_corner_brace_body_units
    def original_route(deferred, admissions, tolerances):
        plan = _CornerBraceBodyUnitPlan(deferred.root, reasons=("performance_candidate_pre_b2_control",))
        return plan, _rank_corner_brace_body_units(deferred.geometry, plan, admissions)
    with patch.object(Operation, "_body_selection", staticmethod(original_route)):
        yield


def projection(workflow, importer, mapping, path):
    from tests.corner_brace_end_plate_samples import sample_corner_groups
    world = workflow.world_result
    diagnostics = tuple(m for m in world.messages if m.role == "corner_brace" or m.code.startswith("CORNER_BRACE_"))
    debug = tuple(row for row in world.entity_debug if row.status == "end_plate_ownership")
    roots = sorted((group.key, group.root_handle, group.layer, tuple(group.handles)) for group in sample_corner_groups(importer))
    return baseline.plain({"source_sha256": baseline.sha256(path), "mapping": mapping, "roots": roots,
        "counts": {"roots": len(roots), "structured_bodies": len(world.corner_brace_body_evidence), "formal_corner_braces": len(world.corner_braces),
                   "relationship_assessments": len(world.corner_brace_relationship_assessments), "admission_evidence": len(world._corner_brace_admission_evidence),
                   "contact_positions": len(world._corner_brace_contact_positions), "corner_diagnostics": len(diagnostics), "ownership_debug": len(debug)},
        "bodies": world.corner_brace_body_evidence, "formal_corner_braces": world.corner_braces,
        "relationship_assessments": world.corner_brace_relationship_assessments,
        "admission_evidence": world._corner_brace_admission_evidence,
        "contact_positions": [{"body_signature": sig, "position": pos} for sig, pos in world._corner_brace_contact_positions],
        "diagnostics": diagnostics, "ownership_debug": debug})


def run(args):
    from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    from dxf_import.review_workflow import DXFReviewWorkflow
    import tkinter as tk
    destination = EVIDENCE / "performance" / args.label
    destination.mkdir(parents=True, exist_ok=False)
    root = tk.Tk()
    root.withdraw()
    root.update()
    environment = {"python": sys.executable, "version": sys.version, "os": platform.platform(),
                   "TCL_LIBRARY": os.environ.get("TCL_LIBRARY"), "TK_LIBRARY": os.environ.get("TK_LIBRARY"),
                   "tcl": root.tk.call("info", "patchlevel"), "tk": root.tk.call("package", "require", "Tk"),
                   "windowing": root.tk.call("tk", "windowingsystem")}
    root.destroy()
    path = baseline.asset_paths()[args.asset]
    source_hash = baseline.sha256(path)
    code_hashes = {str(p.relative_to(ROOT)): baseline.sha256(p) for p in sorted((ROOT / "dxf_import").rglob("*.py"))}
    attribution = Attribution()
    with ExitStack() as stack:
        stack.enter_context(candidate_pre_b2_control(args.control))
        if args.instrumented:
            stack.enter_context(attribution.install())
        full_start = time.perf_counter()
        importer = DXFImporter(path).read()
        read_seconds = time.perf_counter() - full_start
        labels = {label: usage for usage, label in USAGE_LABELS.items()}
        mapping = {layer: labels[label] for layer, label in default_layer_mapping_for_file(path).items() if layer in importer.layer_names}
        workflow = DXFReviewWorkflow(importer, path, support_design_enabled=True, support_design_version=2)
        recognize_start = time.perf_counter()
        workflow.recognize(mapping)
        recognition_seconds = time.perf_counter() - recognize_start
        full_seconds = time.perf_counter() - full_start
    result = projection(workflow, importer, mapping, path)
    world = baseline.plain(workflow.world_result)
    review = baseline.plain({"review_items": workflow.review_items, "problem_records": workflow.problem_records, "completion_status": workflow.completion_status()})
    baseline.write_gzip(destination / "projection.json.gz", result)
    baseline.write_gzip(destination / "world.json.gz", world)
    baseline.write_gzip(destination / "review.json.gz", review)
    summary = {"asset": args.asset, "candidate_control": args.control, "instrumented": args.instrumented,
               "full_read_and_recognize_wall_seconds": full_seconds, "read_seconds": read_seconds, "recognize_wall_seconds": recognition_seconds,
               "counts": result["counts"], "environment": environment, "source_hash": source_hash,
               "source_preserved": baseline.sha256(path) == source_hash,
               "code_snapshot_unchanged": code_hashes == {str(p.relative_to(ROOT)): baseline.sha256(p) for p in sorted((ROOT / "dxf_import").rglob("*.py"))},
               "code_sha256": code_hashes, "driver_sha256": baseline.sha256(Path(__file__)),
               "performance_conclusion": "inconclusive", "eligible_equivalent_control": False,
               "warning": "No repeats/statistical comparison. Serialization/export/Tk initialization are outside wall scope. Instrumented scopes overlap; cannot infer speedup or fixed regression."}
    if args.control:
        def before(name):
            with gzip.open(EVIDENCE / "before" / f"{args.asset}-{name}.json.gz", "rt", encoding="utf-8") as stream:
                return json.load(stream)
        expected = before("projection")
        old_world = before("world")
        world_diff = sorted(key for key in set(old_world) | set(world)
                            if key != "_corner_brace_review_guard" and old_world.get(key) != world.get(key))
        check = {"projection_fields_exact": {key: expected.get(key) == result.get(key) for key in sorted(set(expected) | set(result))},
                 "world_differences_except_private_guard": world_diff,
                 "private_guard_equal": old_world.get("_corner_brace_review_guard") == world.get("_corner_brace_review_guard"),
                 "review_exact": before("review") == review}
        check["strict_equivalent_control"] = all(check["projection_fields_exact"].values()) and not world_diff and check["review_exact"]
        summary["eligible_equivalent_control"] = check["strict_equivalent_control"]
        baseline.write_json(destination / "control-validation.json", check)
    if args.instrumented:
        baseline.write_gzip(destination / "phase-attribution.json.gz", attribution.report())
    baseline.write_json(destination / "summary.json", summary)
    print(json.dumps({key: value for key, value in summary.items() if key not in {"code_sha256", "environment"}}, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--label", required=True)
    parser.add_argument("--asset", choices=("y05-third", "y29-first", "y1a", "y05-first"), default="y05-third")
    parser.add_argument("--instrumented", action="store_true")
    parser.add_argument("--control", action="store_true")
    run(parser.parse_args())
