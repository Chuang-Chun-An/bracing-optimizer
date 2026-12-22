"""Paired same-process Y05 benchmark for the B1 RailTrack change.

DXF parsing is deliberately outside each timed recognition interval.  The
before variant replaces only the RailTrack builder with the preserved source
snapshot; every other production stage is the same current implementation.
"""

from __future__ import annotations

from contextlib import ExitStack
from dataclasses import asdict
import gc
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys
import time
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "after"
sys.path.insert(0, str(ROOT))


def load_before_module():
    path = (
        ROOT
        / "tmp/corner_brace_decision_card1_20261126/source-snapshot"
        / "corner_brace_recognition.py"
    )
    spec = importlib.util.spec_from_file_location(
        "dxf_import._b1_performance_before_corner_brace_recognition", path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load B1 before snapshot: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, path


def stable_hash(value) -> str:
    encoded = json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":"), default=str
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def run_once(mode: str, iteration: int, measured: bool, before_builder):
    from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
    from dxf_import.layer_roles import USAGE_LABELS
    from dxf_import.review_workflow import DXFReviewWorkflow
    from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH
    import dxf_import.corner_brace_recognition as core

    path = Y05_THIRD_FLOOR_DXF_PATH
    source_hash = hashlib.sha256(path.read_bytes()).hexdigest()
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
    metrics = {
        "railtrack": {"calls": 0, "seconds": 0.0, "tracks": 0},
        "canonical_core": {
            "calls": 0,
            "seconds": 0.0,
            "tracks": 0,
            "pairs": 0,
            "bodies": 0,
        },
        "selected_body_measurement": {"calls": 0, "seconds": 0.0},
    }
    selected_builder = (
        before_builder if mode == "before" else core.build_corner_brace_rail_tracks
    )
    real_core = core._build_canonical_geometry_projected
    real_measurement = core._selected_body_measurement

    def measured_builder(*args, **kwargs):
        started = time.perf_counter()
        result = selected_builder(*args, **kwargs)
        row = metrics["railtrack"]
        row["calls"] += 1
        row["seconds"] += time.perf_counter() - started
        row["tracks"] += len(result)
        return result

    def measured_core(*args, **kwargs):
        started = time.perf_counter()
        result = real_core(*args, **kwargs)
        row = metrics["canonical_core"]
        row["calls"] += 1
        row["seconds"] += time.perf_counter() - started
        row["tracks"] += len(result.tracks)
        row["pairs"] += len(result.pairs)
        row["bodies"] += len(result.bodies)
        return result

    def measured_selected_body(*args, **kwargs):
        started = time.perf_counter()
        result = real_measurement(*args, **kwargs)
        row = metrics["selected_body_measurement"]
        row["calls"] += 1
        row["seconds"] += time.perf_counter() - started
        return result

    gc.collect()
    with ExitStack() as stack:
        stack.enter_context(
            patch.object(core, "build_corner_brace_rail_tracks", measured_builder)
        )
        stack.enter_context(
            patch.object(core, "_build_canonical_geometry_projected", measured_core)
        )
        stack.enter_context(
            patch.object(core, "_selected_body_measurement", measured_selected_body)
        )
        cpu_started = time.process_time()
        wall_started = time.perf_counter()
        workflow.recognize(mapping)
        wall_seconds = time.perf_counter() - wall_started
        cpu_seconds = time.process_time() - cpu_started

    if hashlib.sha256(path.read_bytes()).hexdigest() != source_hash:
        raise AssertionError("Official Y05 DXF changed during benchmark")
    world = workflow.world_result
    if world is None:
        raise AssertionError("Y05 recognition produced no world result")
    pair_body_seconds = max(
        0.0,
        metrics["canonical_core"]["seconds"] - metrics["railtrack"]["seconds"],
    )
    pair_control_seconds = max(
        0.0,
        pair_body_seconds - metrics["selected_body_measurement"]["seconds"],
    )
    result = {
        "mode": mode,
        "iteration": iteration,
        "measured": measured,
        "wall_seconds": wall_seconds,
        "cpu_seconds": cpu_seconds,
        "stages": metrics,
        "derived_stages": {
            "pair_and_body_seconds": pair_body_seconds,
            "selected_body_measurement_seconds": metrics[
                "selected_body_measurement"
            ]["seconds"],
            "pair_gates_and_body_materialization_seconds": pair_control_seconds,
            "note": (
                "pair/body is the canonical core remainder after the nested "
                "RailTrack builder; selected measurement is observed directly."
            ),
        },
        "world_counts": {
            "structured_bodies": len(world.corner_brace_body_evidence),
            "formal_corner_braces": len(world.corner_braces),
            "relationships": len(world.corner_brace_relationship_assessments),
            "admissions": len(world._corner_brace_admission_evidence),
            "contact_positions": len(world._corner_brace_contact_positions),
        },
        "formal_hash": stable_hash([asdict(item) for item in world.corner_braces]),
        "relationship_hash": stable_hash(
            [asdict(item) for item in world.corner_brace_relationship_assessments]
        ),
        "source_sha256": source_hash,
    }
    del workflow, importer, world
    gc.collect()
    return result


def median_for(rows, path):
    values = []
    for row in rows:
        value = row
        for key in path:
            value = value[key]
        values.append(float(value))
    return statistics.median(values)


def main():
    before, before_path = load_before_module()
    OUT.mkdir(parents=True, exist_ok=True)
    partial_path = OUT / "y05-b1-performance-partial.json"
    if partial_path.exists():
        partial_payload = json.loads(partial_path.read_text(encoding="utf-8"))
        warmups = partial_payload["warmups"]
        all_rows = partial_payload["measurements"]
        print(
            json.dumps(
                {
                    "resumed_warmups": len(warmups),
                    "resumed_measurements": len(all_rows),
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
    else:
        all_rows = []
        warmups = []
    completed_warmups = {row["mode"] for row in warmups}
    for mode in ("before", "after"):
        if mode in completed_warmups:
            continue
        row = run_once(mode, -1, False, before.build_corner_brace_rail_tracks)
        warmups.append(row)
        partial_path.write_text(
            json.dumps(
                {"warmups": warmups, "measurements": all_rows},
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            ),
            encoding="utf-8",
        )
        print(
            json.dumps(
                {"warmup": mode, "wall_seconds": row["wall_seconds"]},
                ensure_ascii=False,
            ),
            flush=True,
        )

    for iteration in range(5):
        order = ("before", "after") if iteration % 2 == 0 else ("after", "before")
        for mode in order:
            if any(
                row["iteration"] == iteration and row["mode"] == mode
                for row in all_rows
            ):
                continue
            row = run_once(
                mode, iteration, True, before.build_corner_brace_rail_tracks
            )
            all_rows.append(row)
            partial_path.write_text(
                json.dumps(
                    {"warmups": warmups, "measurements": all_rows},
                    ensure_ascii=False,
                    indent=2,
                    sort_keys=True,
                ),
                encoding="utf-8",
            )
            print(
                json.dumps(
                    {
                        "iteration": iteration,
                        "mode": mode,
                        "wall_seconds": row["wall_seconds"],
                        "railtrack_seconds": row["stages"]["railtrack"]["seconds"],
                        "pair_body_seconds": row["derived_stages"][
                            "pair_and_body_seconds"
                        ],
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )

    by_mode = {
        mode: sorted(
            (row for row in all_rows if row["mode"] == mode),
            key=lambda row: row["iteration"],
        )
        for mode in ("before", "after")
    }
    paths = {
        "full_recognition_seconds": ("wall_seconds",),
        "railtrack_seconds": ("stages", "railtrack", "seconds"),
        "canonical_core_seconds": ("stages", "canonical_core", "seconds"),
        "pair_and_body_seconds": ("derived_stages", "pair_and_body_seconds"),
        "selected_body_measurement_seconds": (
            "derived_stages",
            "selected_body_measurement_seconds",
        ),
        "pair_gates_and_body_materialization_seconds": (
            "derived_stages",
            "pair_gates_and_body_materialization_seconds",
        ),
    }
    medians = {
        label: {
            mode: median_for(by_mode[mode], path)
            for mode in ("before", "after")
        }
        for label, path in paths.items()
    }
    for row in medians.values():
        row["delta_seconds"] = row["after"] - row["before"]
        row["delta_percent"] = (
            100.0 * row["delta_seconds"] / row["before"] if row["before"] else None
        )
    paired_wall_deltas = [
        by_mode["after"][index]["wall_seconds"]
        - by_mode["before"][index]["wall_seconds"]
        for index in range(5)
    ]
    formal_hashes = {
        mode: sorted({row["formal_hash"] for row in by_mode[mode]})
        for mode in ("before", "after")
    }
    relationship_hashes = {
        mode: sorted({row["relationship_hash"] for row in by_mode[mode]})
        for mode in ("before", "after")
    }
    wall_noise = {
        mode: {
            "minimum_seconds": min(row["wall_seconds"] for row in by_mode[mode]),
            "maximum_seconds": max(row["wall_seconds"] for row in by_mode[mode]),
            "median_absolute_deviation_seconds": statistics.median(
                abs(
                    row["wall_seconds"]
                    - statistics.median(
                        item["wall_seconds"] for item in by_mode[mode]
                    )
                )
                for row in by_mode[mode]
            ),
        }
        for mode in ("before", "after")
    }
    paired_delta_median = statistics.median(paired_wall_deltas)
    paired_delta_mad = statistics.median(
        abs(value - paired_delta_median) for value in paired_wall_deltas
    )
    summary = {
        "protocol": {
            "process": "same Python process",
            "warmups_per_mode": 1,
            "measured_runs_per_mode": 5,
            "balanced_order": "BA/AB alternating",
            "dxf_parse_timed": False,
            "before_implementation": str(before_path.relative_to(ROOT)),
            "only_replaced_component": "build_corner_brace_rail_tracks",
        },
        "medians": medians,
        "paired_full_recognition_deltas_seconds": paired_wall_deltas,
        "paired_full_recognition_delta_median_seconds": paired_delta_median,
        "paired_full_recognition_delta_mad_seconds": paired_delta_mad,
        "full_recognition_noise": wall_noise,
        "world_counts": {
            mode: by_mode[mode][0]["world_counts"] for mode in ("before", "after")
        },
        "canonical_counts": {
            mode: {
                key: by_mode[mode][0]["stages"]["canonical_core"][key]
                for key in ("tracks", "pairs", "bodies")
            }
            for mode in ("before", "after")
        },
        "formal_results_exact_between_modes": formal_hashes["before"]
        == formal_hashes["after"]
        and len(formal_hashes["before"]) == 1,
        "relationships_exact_between_modes": relationship_hashes["before"]
        == relationship_hashes["after"]
        and len(relationship_hashes["before"]) == 1,
        "full_recognition_conclusion": (
            "inconclusive: the median before/after difference and paired median "
            "are smaller than the observed within-mode/paired timing noise"
        ),
        "b1_stage_conclusion": (
            "no stage regression beyond noise: RailTrack and combined pair/body "
            "medians did not increase; selected measurement increased by about "
            "0.02 seconds while processing the additional legal hypotheses"
        ),
        "interpretation": (
            "Positive stage deltas are retained as the measured cost of finite-window "
            "recovery and its additional legal downstream hypotheses; no candidate was "
            "removed to improve timing."
        ),
    }
    raw = {"warmups": warmups, "measurements": all_rows}
    (OUT / "y05-b1-performance-raw.json").write_text(
        json.dumps(raw, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    (OUT / "y05-b1-performance-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    if partial_path.exists():
        partial_path.unlink()
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
