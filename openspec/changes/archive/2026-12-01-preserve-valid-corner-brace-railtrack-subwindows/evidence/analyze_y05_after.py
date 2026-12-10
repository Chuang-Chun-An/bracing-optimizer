"""Build compact H1 and 16-root ledgers from the saved read-only capture."""

from __future__ import annotations

from collections import Counter
import csv
import gzip
import json
import math
from pathlib import Path


BASE = Path(__file__).resolve().parent
BEFORE = BASE / "before"
AFTER = BASE / "after"
H1 = {"181D", "18AD", "15A5", "19D1", "18B1", "18AF", "19D5", "19D7"}


def dot(point, direction):
    return point[0] * direction[0] + point[1] * direction[1]


def main():
    with gzip.open(AFTER / "y05-h350-after-ledger.json.gz", "rt", encoding="utf-8") as stream:
        after = json.load(stream)
    with gzip.open(AFTER / "y05-after-projection.json.gz", "rt", encoding="utf-8") as stream:
        projection = json.load(stream)
    with gzip.open(
        Path(__file__).resolve().parents[4]
        / "tests/fixtures/corner_brace_current_y05/third-floor-baseline.json.gz",
        "rt",
        encoding="utf-8",
    ) as stream:
        baseline = json.load(stream)

    before_position = {}
    with (BEFORE / "y05-h350-position-ledger.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            before_position[row["root"]] = row
    outer = {}
    with (BEFORE / "y05-h350-expected-pair-summary.csv").open(encoding="utf-8-sig", newline="") as stream:
        for row in csv.DictReader(stream):
            outer[row["root"]] = row
    diagnostics = {
        row["root"]: row
        for row in json.loads((BEFORE / "y05-h350-h1-window-diagnostics.json").read_text(encoding="utf-8"))
    }

    baseline_bodies = Counter(row["group_key"] for row in baseline["bodies"])
    baseline_admissions = Counter(row["group_key"] for row in baseline["admission_evidence"])
    after_bodies = Counter(row["group_key"] for row in projection["bodies"])
    after_admissions = Counter(row["group_key"] for row in projection["admission_evidence"])

    root_rows = []
    h1_rows = []
    for root, state in sorted(after.items()):
        before = before_position[root]
        admitted = sum(item["admitted"] for item in state["admissions"])
        root_rows.append({
            "root": root,
            "before_tracks": int(before["direction_seed_track_count"]),
            "after_tracks": len(state["tracks"]),
            "track_delta": len(state["tracks"]) - int(before["direction_seed_track_count"]),
            "before_pairs": int(before["pair_count"]),
            "after_pairs": len(state["pairs"]),
            "pair_delta": len(state["pairs"]) - int(before["pair_count"]),
            "before_raw_bodies": int(before["raw_body_count"]),
            "after_raw_bodies": len(state["raw_bodies"]),
            "raw_body_delta": len(state["raw_bodies"]) - int(before["raw_body_count"]),
            "before_structured": baseline_bodies[root],
            "after_structured": after_bodies[root],
            "structured_delta": after_bodies[root] - baseline_bodies[root],
            "before_admissions": baseline_admissions[root],
            "after_admissions": after_admissions[root],
            "admitted": admitted,
            "stopped": len(state["admissions"]) - admitted,
            "selected": len(state["selected_bodies"]),
            "ambiguous": state["ambiguous"],
            "formal": len(state["formal_corner_braces"]),
            "diagnostic": " | ".join(item["message"] for item in state["diagnostics"]),
        })

        handle = root.split(":", 1)[1]
        if handle not in H1:
            continue
        outer_row = outer[root]
        side_sources = [
            json.loads(outer_row[f"outer_side_{side}_sources"])
            for side in (0, 1)
        ]
        side_ids = [{item["id"] for item in sources} for sources in side_sources]
        side_tracks = [
            [
                track for track in state["tracks"]
                if side_ids[side] & {fragment["id"] for fragment in track["fragments"]}
            ]
            for side in (0, 1)
        ]
        crossing_bodies = []
        admissions_by_signature = {
            item["body_signature"]: item for item in state["admissions"]
        }
        for body in state["raw_bodies"]:
            rail_ids = [
                {fragment["id"] for fragment in track["fragments"]}
                for track in body["rail_tracks"]
            ]
            if not (
                (rail_ids[0] & side_ids[0] and rail_ids[1] & side_ids[1])
                or (rail_ids[1] & side_ids[0] and rail_ids[0] & side_ids[1])
            ):
                continue
            admission = admissions_by_signature[body["signature"]]
            crossing_bodies.append({
                "signature": body["signature"],
                "width_mm": body["rail_separation_mm"],
                "midline": body["midline"],
                "terminal_plate_count": len(body["terminal_plate_evidence"]),
                "admitted": admission["admitted"],
                "rejection_reasons": admission["rejection_reasons"],
            })
        missing_source_id = diagnostics[root]["seed_source"]["id"]
        restored_tracks = [
            track for track in state["tracks"]
            if missing_source_id in {fragment["id"] for fragment in track["fragments"]}
        ]
        restored_proofs = []
        for track in restored_tracks:
            offsets = [
                dot(point, track["canonical_normal"])
                for fragment in track["fragments"]
                for point in fragment["line"]
            ]
            restored_proofs.append({
                "track_id": track["id"],
                "member_ids": [fragment["id"] for fragment in track["fragments"]],
                "endpoint_spread_mm": max(offsets) - min(offsets),
                "within_25_mm": max(offsets) - min(offsets) <= 25.0,
            })
        h1_rows.append({
            "root": root,
            "missing_source_id": missing_source_id,
            "before_missing_source_track_count": 0,
            "after_missing_source_track_count": len(restored_tracks),
            "restored_tracks": restored_proofs,
            "outer_side_track_counts": [len(items) for items in side_tracks],
            "outer_cross_bodies": crossing_bodies,
            "formal_count": len(state["formal_corner_braces"]),
            "selected_count": len(state["selected_bodies"]),
            "ambiguous": state["ambiguous"],
            "diagnostics": state["diagnostics"],
        })

    with (AFTER / "y05-h350-root-delta.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=root_rows[0].keys())
        writer.writeheader()
        writer.writerows(root_rows)
    (AFTER / "y05-h1-restoration.json").write_text(
        json.dumps(h1_rows, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    summary = {
        "h1_roots": len(h1_rows),
        "all_missing_sources_restored": all(row["after_missing_source_track_count"] for row in h1_rows),
        "all_restored_tracks_within_25_mm": all(
            proof["within_25_mm"] for row in h1_rows for proof in row["restored_tracks"]
        ),
        "all_h1_outer_cross_body_formed": all(row["outer_cross_bodies"] for row in h1_rows),
        "h1_outer_cross_body_count": sum(len(row["outer_cross_bodies"]) for row in h1_rows),
        "h1_outer_cross_admitted_count": sum(
            body["admitted"] for row in h1_rows for body in row["outer_cross_bodies"]
        ),
        "h1_formal_count": sum(row["formal_count"] for row in h1_rows),
        "h1_selected_count": sum(row["selected_count"] for row in h1_rows),
        "h350_totals": {
            field: sum(row[field] for row in root_rows)
            for field in (
                "before_tracks", "after_tracks", "track_delta",
                "before_pairs", "after_pairs", "pair_delta",
                "before_raw_bodies", "after_raw_bodies", "raw_body_delta",
                "before_structured", "after_structured", "structured_delta",
                "admitted", "stopped", "selected", "formal",
            )
        },
    }
    (AFTER / "y05-h1-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8"
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
