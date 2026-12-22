"""Paired implementation benchmark; production modules are never edited."""

from collections import Counter
from contextlib import ExitStack
import copy
from dataclasses import asdict
import gc
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def mapping_for(path, importer):
    from dxf_import.importer import default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    labels = {label: usage for usage, label in USAGE_LABELS.items()}
    return {
        layer: labels[label]
        for layer, label in default_layer_mapping_for_file(path).items()
        if layer in importer.layer_names
    }


def physical_result(world):
    rows = []
    for member in world.corner_braces:
        body = member.body_geometry_evidence
        relation = member.relationship_assessment
        rows.append((
            body.group_key,
            tuple(sorted(tuple(sorted(fragment.line for fragment in track.fragments))
                         for track in body.rail_tracks)),
            body.midline,
            body.rail_separation_mm,
            relation.waler_source_handles,
            relation.strut_source_handles,
            relation.finite_intersections,
        ))
    return tuple(sorted(rows))


def install_variant(stack, variant):
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
    if variant == "after":
        return
    import dxf_import.corner_brace_recognition as core
    import dxf_import.recognition as recognition
    complete_geometry = {}
    complete_bodies = {}
    original_build = core._build_canonical_geometry
    original_ownership = core._canonical_finite_ownership
    original_measure = Operation._measure_admissions
    original_legacy_ownership = recognition.classify_corner_brace_end_plates

    def build(*args, **kwargs):
        result = original_build(*args, **kwargs)
        complete_geometry[result.root_key] = result
        return result

    def measure(bodies, roles, tolerances):
        values = tuple(bodies)
        if values:
            complete_bodies[values[0].group_key] = values
        return original_measure(values, roles, tolerances)

    def ownership(geometry, supports, tolerances, **kwargs):
        complete = complete_geometry.get(geometry.root_key, geometry)
        if complete.bodies != geometry.bodies:
            # Counterfactual cost only: without the early stop, all provisional
            # Bodies would pay Ownership. Discard that result so the measured
            # before/after runs retain identical engineering semantics.
            original_ownership(complete, supports, tolerances, **kwargs)
        return original_ownership(geometry, supports, tolerances, **kwargs)

    def legacy_ownership(group_key, handles, sources, bodies):
        complete = complete_bodies.get(group_key, bodies)
        if complete != bodies:
            original_legacy_ownership(group_key, handles, sources, complete)
        return original_legacy_ownership(group_key, handles, sources, bodies)

    stack.enter_context(patch.object(core, "_build_canonical_geometry", build))
    stack.enter_context(patch.object(core, "_canonical_finite_ownership", ownership))
    stack.enter_context(patch.object(Operation, "_measure_admissions", staticmethod(measure)))
    stack.enter_context(patch.object(
        recognition, "classify_corner_brace_end_plates", legacy_ownership,
    ))


def install_observers(stack, metrics):
    from dxf_import.corner_brace_activation import _CornerBraceRecognitionOperation as Operation
    import dxf_import.corner_brace_recognition as core
    import dxf_import.corner_brace_end_plate_ownership as ownership
    import dxf_import.importer as importer_module
    import dxf_import.recognition as recognition
    from dxf_import.corner_brace_replay_trace import _CornerBraceReplayOperation as Replay

    routes = {}
    original_record = Operation.record
    def record(self, route):
        routes[route.root] = route
        return original_record(self, route)
    stack.enter_context(patch.object(Operation, "record", record))

    def timed(module, name, label, counts=None):
        original = getattr(module, name)
        def call(*args, **kwargs):
            started = time.perf_counter()
            result = original(*args, **kwargs)
            row = metrics.setdefault(label, {"calls": 0, "seconds": 0.0})
            row["calls"] += 1
            row["seconds"] += time.perf_counter() - started
            if counts is not None:
                for key, value in counts(result).items():
                    row[key] = row.get(key, 0) + value
            return result
        stack.enter_context(patch.object(module, name, call))

    timed(core, "_build_canonical_geometry", "candidate_geometry",
          lambda r: {"tracks": len(r.tracks), "pairs": len(r.pairs), "bodies": len(r.bodies)})
    original_measure = Operation._measure_admissions
    def measured(bodies, roles, tolerances):
        started = time.perf_counter()
        result = original_measure(bodies, roles, tolerances)
        row = metrics.setdefault("admission_probe", {"calls": 0, "seconds": 0.0})
        row["calls"] += 1
        row["seconds"] += time.perf_counter() - started
        row["bodies"] = row.get("bodies", 0) + len(result)
        row["admitted"] = row.get("admitted", 0) + sum(item.admitted for item in result)
        row["stopped"] = row.get("stopped", 0) + sum(not item.admitted for item in result)
        return result
    stack.enter_context(patch.object(Operation, "_measure_admissions", staticmethod(measured)))
    timed(core, "_canonical_finite_ownership", "ownership_total")
    timed(ownership, "build_finite_source_graph", "contour_graph",
          lambda r: {"vertices": len(r.nodes), "edges": len(r.edges), "contours": len(r.contours)})
    timed(ownership, "anchor_end_plate_outlines", "terminal_anchoring",
          lambda r: {"outlines": len(r)})
    timed(ownership, "_body_support", "body_support_comparisons")
    timed(ownership, "_subsidiary_relations", "ownership_comparisons")
    # Importer holds the production reference imported from recognition, so
    # observe that binding instead of a module attribute that is not called.
    timed(importer_module, "_refine_corner_brace_axis_intersections", "relationship_diagnostics")
    timed(Replay, "collect", "provenance_materialization")
    metrics["_routes"] = routes


def clear_derived_caches():
    """Put every paired run at the same cold derived-cache boundary."""

    import dxf_import.corner_brace_end_plate_ownership as ownership
    import dxf_import.corner_brace_recognition as core
    import dxf_import.recognition as recognition
    cleared = []
    for module in (ownership, core, recognition):
        for name, value in vars(module).items():
            clear = getattr(value, "cache_clear", None)
            if callable(clear):
                clear()
                cleared.append(f"{module.__name__}.{name}")
    return tuple(sorted(set(cleared)))


def run_once(path, variant, *, observed, initial_state=None, mapping=None):
    from dxf_import.importer import DXFImporter
    from dxf_import.review_workflow import DXFReviewWorkflow
    importer = DXFImporter(path).read()
    selected_mapping = mapping or mapping_for(path, importer)
    workflow = DXFReviewWorkflow(
        importer,
        path,
        initial_state=copy.deepcopy(initial_state),
        support_design_enabled=True,
        support_design_version=2,
    )
    metrics = {}
    cleared_caches = clear_derived_caches()
    gc.collect()
    with ExitStack() as stack:
        install_variant(stack, variant)
        if observed:
            install_observers(stack, metrics)
        cpu0 = time.process_time()
        wall0 = time.perf_counter()
        workflow.recognize(selected_mapping)
        wall = time.perf_counter() - wall0
        cpu = time.process_time() - cpu0
    world = workflow.world_result
    assert world is not None
    routes = metrics.pop("_routes", {})
    route_counts = Counter(route.route for route in routes.values())
    route_evidence = {
        "routes": dict(sorted(route_counts.items())),
        "roots": len(routes),
        "admissions": sum(len(route.admissions) for route in routes.values()),
        "stopped": sum(sum(not evidence.admitted for evidence in route.admissions)
                       for route in routes.values()),
    }
    return {
        "variant": variant,
        "observed": observed,
        "wall_seconds": wall,
        "cpu_seconds": cpu,
        "formal": len(world.corner_braces),
        "structured_bodies": len(world.corner_brace_body_evidence),
        "admission_evidence": len(world._corner_brace_admission_evidence),
        "physical_result_sha256": hashlib.sha256(repr(physical_result(world)).encode()).hexdigest(),
        "route_evidence": route_evidence,
        "cleared_caches": cleared_caches,
        "stages": metrics,
    }


def summarize(fixture, path, rows):
    samples = {variant: [row["wall_seconds"] for row in rows
                         if not row["observed"] and row["variant"] == variant]
               for variant in ("before", "after")}
    medians = {key: statistics.median(values) for key, values in samples.items()}
    return {
        "fixture": fixture,
        "path": str(path.relative_to(ROOT)),
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "order": [row["variant"] for row in rows if not row["observed"]],
        "samples": samples,
        "median_seconds": medians,
        "range_seconds": {key: max(values) - min(values) for key, values in samples.items()},
        "improvement_seconds": medians["before"] - medians["after"],
        "improvement_fraction": (medians["before"] - medians["after"]) / medians["before"],
        "physical_results_equal": len({row["physical_result_sha256"] for row in rows}) == 1,
        "formal_counts": sorted({row["formal"] for row in rows}),
        "structured_counts": sorted({row["structured_bodies"] for row in rows}),
        "runs": rows,
    }


def main():
    from tests.corner_brace_review_fixtures import load_fixture
    from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH, Y1A_DXF_PATH
    saved = next(
        row["state"]
        for row in load_fixture("saved-review-corpus.json.gz")
        if "/Y1A" in row["label"]
    )
    fixtures = (
        ("Y05-third-floor", Y05_THIRD_FLOOR_DXF_PATH, None, None),
        ("Y29-approved-52", Y1A_DXF_PATH, saved, saved["layer_classification"]),
    )
    results = []
    for fixture, path, initial_state, mapping in fixtures:
        if not path.is_file():
            raise FileNotFoundError(path)
        rows = [run_once(path, variant, observed=False,
                         initial_state=initial_state, mapping=mapping)
                for variant in ("before", "after", "after", "before")]
        rows.extend(run_once(path, variant, observed=True,
                             initial_state=initial_state, mapping=mapping)
                    for variant in ("before", "after"))
        results.append(summarize(fixture, path, rows))
        print(fixture, results[-1]["median_seconds"], flush=True)
    payload = {
        "method": "same process/source/code; full-time ABBA; separate observed before/after; identical derived-cache clear plus read/setup/serialization outside timer",
        "before": "same current admission and final output, plus a discarded complete-provisional-Body Ownership pass representing work avoided by the early stop",
        "after": "current production route with admission before Ownership",
        "environment": {
            "python": sys.version,
            "platform": platform.platform(),
            "logical_cpus": os.cpu_count(),
            "executable": sys.executable,
        },
        "fixtures": results,
    }
    (OUT / "performance.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8",
    )


if __name__ == "__main__":
    main()
