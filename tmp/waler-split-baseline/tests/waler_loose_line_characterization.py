"""Explicit before/after evidence for the loose-Waler recognition change.

Run as a module with an output path; never rewrites a DXF or an expectation.
"""
from __future__ import annotations

from dataclasses import asdict
import json
from pathlib import Path
import sys
from unittest.mock import patch

from bracing_optimizer.application.project_data import DEFAULT_MATERIAL_SPECS
import dxf_import.importer as importer_module
from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from tests.sample_dxf_assets import SAMPLE_DXF_PATHS
from tests.test_dxf_waler_topology_recovery import LAYER_ROLE_BY_LABEL


def characterize(path: Path) -> dict:
    importer = DXFImporter(path).read()
    mapping = default_layer_mapping_for_file(path)
    roles = {layer: LAYER_ROLE_BY_LABEL[label] for layer, label in mapping.items()
             if layer in importer.layer_names}
    original = importer_module._characterize_waler_candidate_envelope
    sources = {}

    def record(candidate, group, tolerances):
        messages = original(candidate, group, tolerances)
        sources["|".join(sorted(group.handles))] = {
            "handles": sorted(group.handles), "layer": group.layer,
            "root_type": group.root_entity_type,
            "method": candidate.recognition_method,
            "facts": [asdict(fact) for fact in candidate.waler_envelope_facts],
            "problems": [asdict(message) for message in messages],
        }
        return messages

    with patch.object(importer_module, "_characterize_waler_candidate_envelope", record):
        result = importer.convert(layer_roles=roles, material_specs=DEFAULT_MATERIAL_SPECS)
    return compact_record({
        "path": str(path), "fingerprint": importer.source_fingerprint,
        "layer_roles": roles, "source_facts": sources,
        "walers": [asdict(member) for member in result.walers],
        "struts": [asdict(member) for member in result.struts],
        "braces": [asdict(member) for member in result.braces],
        "messages": [asdict(message) for message in result.messages],
        "debug": [asdict(item) for item in result.entity_debug],
        "top_level_types": {str(entity.dxf.handle): entity.dxftype()
                            for entity in importer.document.modelspace()},
    })


def compact_record(record: dict) -> dict:
    """Project captured values only; never re-recognize or alter expectations.

    Candidate-point UI payloads and unrelated entity debug are not engineering
    characterization. Retain all member facts, Waler debug, and source problems.
    """
    output = dict(record)
    for role in ("walers", "struts", "braces"):
        output[role] = [{key: value for key, value in member.items()
                         if key not in {"candidate_points", "line_candidates"}}
                        for member in record[role]]
    output["debug"] = [item for item in record["debug"] if item["role"] == "waler"]
    source_handles = {item["handle"] for item in output["debug"]}
    output["top_level_types"] = {handle: kind for handle, kind in record["top_level_types"].items()
                                  if handle in source_handles}
    return output


def main() -> None:
    if sys.argv[1] == "--compact-existing":
        for value in sys.argv[2:]:
            path = Path(value)
            raw = json.loads(path.read_text(encoding="utf8"))
            path.write_text(json.dumps({name: compact_record(record) for name, record in raw.items()},
                                       ensure_ascii=False, indent=2), encoding="utf8")
        return
    output = Path(sys.argv[1]).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    report = {}
    for path in SAMPLE_DXF_PATHS:
        print(f"Characterizing {path.name}", flush=True)
        report[path.name] = characterize(path)
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Recorded {len(report)} fixtures to {output}", flush=True)


if __name__ == "__main__":
    main()
