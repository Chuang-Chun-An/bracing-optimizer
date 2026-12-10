"""Exact current-source CornerBrace baseline for the official Y05 third floor."""

from __future__ import annotations

from dataclasses import asdict
import gzip
import hashlib
import json
from pathlib import Path

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.layer_roles import USAGE_LABELS
from dxf_import.review_workflow import DXFReviewWorkflow
from tests.corner_brace_end_plate_samples import sample_corner_groups
from tests.sample_dxf_assets import Y05_THIRD_FLOOR_DXF_PATH


FIXTURE = (
    Path(__file__).parent
    / "fixtures"
    / "corner_brace_current_y05"
    / "third-floor-baseline.json.gz"
)


def original_full_y05_corner_brace_projection():
    """Keep the frozen complete-enumeration contract as an isolated control.

    The production template policy intentionally computes fewer hypotheses.
    This does not rewrite its old 602-row reference or weaken its assertions;
    the separately tested template path must meet T7 instead of that oracle.
    """
    from unittest.mock import patch
    from dxf_import.corner_brace_block_body_templates import _CornerBraceTemplateMiss
    with patch('dxf_import.corner_brace_block_body_templates._block_body_source',
               side_effect=_CornerBraceTemplateMiss('test_original_full_route_control')):
        return current_y05_corner_brace_projection()


def _plain(value):
    return json.loads(json.dumps(value, ensure_ascii=False, sort_keys=True))


def current_y05_corner_brace_projection():
    path = Y05_THIRD_FLOOR_DXF_PATH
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
    workflow.recognize(mapping)
    world = workflow.world_result
    if world is None:
        raise AssertionError("Y05 recognition produced no world result")

    roots = tuple(
        sorted(
            (
                group.key,
                group.root_handle,
                group.layer,
                tuple(group.handles),
            )
            for group in sample_corner_groups(importer)
        )
    )
    contact_positions = tuple(
        {
            "body_signature": body_signature,
            "position": asdict(position),
        }
        for body_signature, position in world._corner_brace_contact_positions
    )
    ownership_debug = tuple(
        asdict(row)
        for row in world.entity_debug
        if row.status == "end_plate_ownership"
    )
    diagnostics = tuple(
        asdict(message)
        for message in world.messages
        if message.role == "corner_brace"
        or message.code.startswith("CORNER_BRACE_")
    )
    return _plain({
        "source_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "mapping": mapping,
        "roots": roots,
        "counts": {
            "roots": len(roots),
            "structured_bodies": len(world.corner_brace_body_evidence),
            "formal_corner_braces": len(world.corner_braces),
            "relationship_assessments": len(
                world.corner_brace_relationship_assessments
            ),
            "admission_evidence": len(world._corner_brace_admission_evidence),
            "contact_positions": len(world._corner_brace_contact_positions),
            "corner_diagnostics": len(diagnostics),
            "ownership_debug": len(ownership_debug),
        },
        "bodies": tuple(asdict(body) for body in world.corner_brace_body_evidence),
        "formal_corner_braces": tuple(asdict(body) for body in world.corner_braces),
        "relationship_assessments": tuple(
            asdict(assessment)
            for assessment in world.corner_brace_relationship_assessments
        ),
        "admission_evidence": tuple(
            asdict(evidence)
            for evidence in world._corner_brace_admission_evidence
        ),
        "contact_positions": contact_positions,
        "diagnostics": diagnostics,
        "ownership_debug": ownership_debug,
    })


def load_current_y05_corner_brace_baseline():
    with gzip.open(FIXTURE, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def write_current_y05_corner_brace_baseline(payload):
    FIXTURE.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(FIXTURE, "wt", encoding="utf-8", compresslevel=9) as stream:
        json.dump(payload, stream, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
