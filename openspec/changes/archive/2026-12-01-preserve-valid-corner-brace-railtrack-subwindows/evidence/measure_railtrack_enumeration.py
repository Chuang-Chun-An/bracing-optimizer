"""Measure B1 RailTrack enumeration without changing product data.

The detailed output is intentionally gzip-compressed because it contains one
row per eligible direction seed.  The compact JSON summary is the review
entry point.
"""

from __future__ import annotations

from collections import Counter
from fractions import Fraction
import gzip
import importlib.util
import json
import math
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent / "after"
sys.path.insert(0, str(ROOT))


def load_json_gzip(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def load_before_module():
    path = (
        ROOT
        / "tmp/corner_brace_decision_card1_20261126/source-snapshot"
        / "corner_brace_recognition.py"
    )
    spec = importlib.util.spec_from_file_location(
        "dxf_import._b1_before_corner_brace_recognition", path
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load B1 before snapshot: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module, path


def main():
    from dxf_import.corner_brace_projection_reuse import (
        _root_support_projection,
        _support_geometry_key,
        _support_line,
        _support_squared_length,
    )
    from dxf_import.corner_brace_recognition import (
        CornerBraceSourceSegment,
        _corner_brace_finite_window_member_sets,
        _corner_brace_valid_rail_window,
        build_corner_brace_rail_tracks,
        canonical_direction,
        canonical_normal,
    )
    from dxf_import.corner_brace_visible_support import _supports_for_lines
    from dxf_import.geometry import _angle_difference_deg, _dot, _length
    from dxf_import.models import GeometryTolerances

    before, before_path = load_before_module()
    fixture_path = ROOT / "tests/fixtures/corner_brace_visible_support/roots.json.gz"
    roots = load_json_gzip(fixture_path)
    tolerances = GeometryTolerances()
    detail = []
    root_rows = []
    totals = Counter()
    violations = []

    for root in roots:
        lines = tuple(
            tuple(tuple(float(value) for value in point) for point in line)
            for line in root["canonical_lines"]
        )
        supports = _supports_for_lines(lines)
        with _root_support_projection() as project:
            ordered_supports = tuple(
                sorted(supports, key=lambda item: _support_geometry_key(item, project))
            )
            sources = tuple(
                CornerBraceSourceSegment(
                    f"GEOMETRY:{index:08d}",
                    root["handles"][0],
                    _support_line(support, project),
                )
                for index, support in enumerate(ordered_supports)
            )
            exact_lengths = {
                source.id: _support_squared_length(support, project)
                for source, support in zip(sources, ordered_supports)
            }

        finite = tuple(source for source in sources if _length(*source.line) > 1e-9)
        eligible = tuple(
            source
            for source in finite
            if exact_lengths[source.id]
            >= Fraction(tolerances.minimum_component_length_mm) ** 2
        )
        root_candidate_sets = set()
        root_valid_records = set()
        root_legacy_valid_records = set()
        root_events = 0
        root_event_upper_bound = 0

        for seed in eligible:
            direction = canonical_direction(seed.line)
            if direction is None:
                continue
            normal = canonical_normal(direction)
            aligned = tuple(
                source
                for source in finite
                if _angle_difference_deg(seed.line, source.line)
                <= tolerances.parallel_angle_tolerance_deg + 1e-9
            )
            projected = sorted(
                (_dot(source.line[0], normal), source.id, source)
                for source in aligned
            )
            windows = tuple(
                tuple(
                    item[2]
                    for item in projected[left:]
                    if item[0] - projected[left][0]
                    <= tolerances.collinear_tolerance_mm
                )
                for left in range(len(projected))
            )
            maximal = tuple(
                members
                for members in windows
                if members
                and not any(
                    {item.id for item in members} < {item.id for item in other}
                    for other in windows
                )
            )
            legacy_valid = 0
            invalid_parents = 0
            event_positions = 0
            event_upper_bound = 0
            candidate_sets = {}
            valid_recovered = 0
            for members in maximal:
                ordered = tuple(sorted(members, key=lambda source: source.id))
                member_ids = tuple(source.id for source in ordered)
                established = _corner_brace_valid_rail_window(
                    ordered, eligible, tolerances, exact_lengths
                )
                if established is not None:
                    legacy_valid += 1
                    root_legacy_valid_records.add((established.direction, member_ids))
                    root_valid_records.add((established.direction, member_ids))
                    continue
                invalid_parents += 1
                envelopes = tuple(
                    (
                        min(_dot(point, normal) for point in source.line),
                        max(_dot(point, normal) for point in source.line),
                    )
                    for source in ordered
                )
                positions = {
                    value
                    for low, high in envelopes
                    for value in (low, high - tolerances.collinear_tolerance_mm)
                }
                event_positions += len(positions)
                event_upper_bound += 2 * len(ordered)
                if len(positions) > 2 * len(ordered):
                    violations.append(
                        {
                            "root": root["root"],
                            "seed": seed.id,
                            "members": len(ordered),
                            "events": len(positions),
                        }
                    )
                for recovered in _corner_brace_finite_window_member_sets(
                    ordered, normal, tolerances.collinear_tolerance_mm
                ):
                    ids = tuple(source.id for source in recovered)
                    candidate_sets[ids] = recovered

            for member_ids, members in candidate_sets.items():
                record = _corner_brace_valid_rail_window(
                    members, eligible, tolerances, exact_lengths
                )
                if record is not None:
                    valid_recovered += 1
                    root_valid_records.add((record.direction, member_ids))

            root_candidate_sets.update(candidate_sets)
            root_events += event_positions
            root_event_upper_bound += event_upper_bound
            row = {
                "root": root["root"],
                "seed": seed.id,
                "sources": len(finite),
                "eligible_sources": len(eligible),
                "aligned_sources": len(aligned),
                "before_first_endpoint_windows": len(windows),
                "before_maximal_sets": len(maximal),
                "before_valid_records": legacy_valid,
                "invalid_maximal_parents": invalid_parents,
                "after_event_positions": event_positions,
                "after_event_upper_bound_2n": event_upper_bound,
                "after_candidate_member_sets": len(candidate_sets),
                "after_valid_recovered_records": valid_recovered,
            }
            detail.append(row)
            totals.update(row)

        before_tracks = before.build_corner_brace_rail_tracks(
            sources, tolerances, _exact_lengths=exact_lengths
        )
        after_tracks = build_corner_brace_rail_tracks(
            sources, tolerances, _exact_lengths=exact_lengths
        )
        root_rows.append(
            {
                "root": root["root"],
                "sources": len(finite),
                "eligible_seeds": len(eligible),
                "events": root_events,
                "event_upper_bound_2n": root_event_upper_bound,
                "deduplicated_candidate_member_sets": len(root_candidate_sets),
                "legacy_valid_records": len(root_legacy_valid_records),
                "all_valid_records_before_recovered_maximality": len(root_valid_records),
                "tracks_before": len(before_tracks),
                "tracks_after": len(after_tracks),
                "track_delta": len(after_tracks) - len(before_tracks),
            }
        )

    OUT.mkdir(parents=True, exist_ok=True)
    with gzip.open(
        OUT / "railtrack-enumeration-by-seed.json.gz",
        "wt",
        encoding="utf-8",
        compresslevel=9,
    ) as stream:
        json.dump(detail, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))

    summary = {
        "fixture": str(fixture_path.relative_to(ROOT)),
        "before_implementation": str(before_path.relative_to(ROOT)),
        "roots": len(root_rows),
        "eligible_seed_rows": len(detail),
        "totals": {
            "sources_across_roots": sum(row["sources"] for row in root_rows),
            "eligible_seeds": sum(row["eligible_seeds"] for row in root_rows),
            "before_tracks": sum(row["tracks_before"] for row in root_rows),
            "after_tracks": sum(row["tracks_after"] for row in root_rows),
            "track_delta": sum(row["track_delta"] for row in root_rows),
            "events": sum(row["events"] for row in root_rows),
            "event_upper_bound_2n": sum(
                row["event_upper_bound_2n"] for row in root_rows
            ),
            "deduplicated_candidate_member_sets": sum(
                row["deduplicated_candidate_member_sets"] for row in root_rows
            ),
        },
        "maximums_per_seed": {
            key: max(row[key] for row in detail)
            for key in (
                "sources",
                "aligned_sources",
                "before_first_endpoint_windows",
                "before_maximal_sets",
                "after_event_positions",
                "after_event_upper_bound_2n",
                "after_candidate_member_sets",
                "after_valid_recovered_records",
            )
        },
        "event_bound_violations": violations,
        "event_bound_passed": not violations,
        "roots_with_track_delta": [
            row for row in root_rows if row["track_delta"]
        ],
        "production_structure_review": {
            "power_set": False,
            "global_graph_scan": False,
            "persistent_cache": False,
            "cross_operation_state": False,
            "basis": (
                "The private helper derives at most two scalar event positions "
                "per member of each invalid established parent, deduplicates "
                "member tuples locally, and returns immutable call-local tuples."
            ),
        },
    }
    (OUT / "railtrack-enumeration-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True),
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
