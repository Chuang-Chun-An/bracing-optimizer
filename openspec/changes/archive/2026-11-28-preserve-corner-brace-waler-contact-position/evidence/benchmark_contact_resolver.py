"""Focused cost evidence for the finite Waler contact-position resolver.

Reading navigation: read the generated JSON summary first. Read this script only
to audit the synthetic geometry, repeat count, or timing boundary. The full Y05
wall time remains in ``y05-contact-position-verification.json``.
"""

from __future__ import annotations

import json
import platform
from pathlib import Path
import statistics
import sys
import time


ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))


def main() -> None:
    from dxf_import.corner_brace_recognition import (
        _CornerBraceFiniteMember,
        _build_canonical_geometry,
        _canonical_body_measurement_projection,
        _probe_corner_brace_finite_relationships,
    )
    from dxf_import.corner_brace_visible_support import _supports_for_lines
    from dxf_import.models import GeometryTolerances

    tolerances = GeometryTolerances()
    geometry = _build_canonical_geometry(
        "corner_brace:BENCH",
        ("CB",),
        _supports_for_lines((
            ((0.0, 0.0), (1500.0, 0.0)),
            ((0.0, 300.0), (1500.0, 300.0)),
        )),
        tolerances,
    )
    body = _canonical_body_measurement_projection(
        next(item for item in geometry.bodies if item.rail_separation_mm == 300.0),
        tolerances,
    )
    scope = ("waler", "waler", "automatic", ("E",))
    strut = _CornerBraceFiniteMember(
        ("S",), ((1500.0, -500.0), (1500.0, 500.0)),
        None, ("strut", "strut", "automatic", ("E",)),
    )
    cases = {
        "single_position": (
            _CornerBraceFiniteMember(
                ("W1",), ((0.0, -500.0), (0.0, 500.0)), None, scope,
            ),
        ),
        "near_and_far_positions": (
            _CornerBraceFiniteMember(
                ("W1",), ((0.0, -500.0), (0.0, 500.0)), None, scope,
            ),
            _CornerBraceFiniteMember(
                ("W2",), ((414.0, -500.0), (414.0, 500.0)), None, scope,
            ),
        ),
        "two_same_position_contributors": (
            _CornerBraceFiniteMember(
                ("W1",), ((0.0, -500.0), (0.0, 500.0)), None, scope,
            ),
            _CornerBraceFiniteMember(
                ("W2",), ((0.0, -200.0), (0.0, 700.0)), None, scope,
            ),
        ),
    }
    repeats = 7
    calls_per_repeat = 10_000
    rows = []
    for name, walers in cases.items():
        sample = _probe_corner_brace_finite_relationships(
            body, walers, (strut,), tolerances,
        )
        timings = []
        for _ in range(repeats):
            started = time.perf_counter_ns()
            for _call in range(calls_per_repeat):
                _probe_corner_brace_finite_relationships(
                    body, walers, (strut,), tolerances,
                )
            timings.append(
                (time.perf_counter_ns() - started) / calls_per_repeat
            )
        positions = {
            relationship.waler_contact_position
            for relationship in sample
        }
        rows.append({
            "case": name,
            "waler_contributors": len(walers),
            "selected_positions": len(positions),
            "relationships": len(sample),
            "median_nanoseconds_per_call": statistics.median(timings),
            "range_nanoseconds_per_call": max(timings) - min(timings),
        })
    payload = {
        "method": (
            "pure resolver only; one 1500x300 Body; 1 Strut; "
            "7 repeats x 10000 calls; no persistent or cross-operation cache"
        ),
        "python": sys.version,
        "platform": platform.platform(),
        "rows": rows,
    }
    target = OUT / "contact-resolver-performance.json"
    target.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8",
    )
    print(json.dumps(payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
