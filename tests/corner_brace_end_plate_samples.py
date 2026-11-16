"""Read existing DXF assets for repeatable per-source ownership evidence."""

from dxf_import.importer import DXFImporter, default_layer_mapping_for_file
from dxf_import.recognition import _GeometryGroup
from dxf_import.corner_brace_recognition import CornerBraceSourceSegment, build_corner_brace_body_hypotheses
from dxf_import.corner_brace_end_plate_ownership import EndPlateOwnershipAssessment, classify_corner_brace_end_plates
from dxf_import.models import GeometryTolerances
from dxf_import.corner_brace_recognition import select_corner_brace_body_outcome
from pathlib import Path
from dataclasses import asdict
import json


def sample_corner_groups(importer: DXFImporter) -> tuple[_GeometryGroup, ...]:
    mapping = default_layer_mapping_for_file(importer.file_path)
    return tuple(
        group
        for layer, usage in mapping.items() if usage == "角撐" and layer in importer.layer_names
        for group in importer._merge_related_line_groups(
            importer._geometry_groups("corner_brace", layer, importer.entities_on_layer(layer), [], []),
            GeometryTolerances(),
        )
    )


def assess_sample_group(group: _GeometryGroup) -> EndPlateOwnershipAssessment:
    sources = tuple(
        CornerBraceSourceSegment(f"{p.source_handle}:{i}:{j}", p.source_handle, tuple(sorted(line)))
        for i, p in enumerate(group.primitives) for j, line in enumerate(p.segments())
    )
    bodies = build_corner_brace_body_hypotheses(group.key, tuple(group.handles), sources, GeometryTolerances())
    return classify_corner_brace_end_plates(group.key, tuple(group.handles), sources, bodies)


def source_inventory(group: _GeometryGroup, evidence: EndPlateOwnershipAssessment) -> dict:
    reasons = sorted({reason for c in evidence.components for reason in c.reasons})
    labels = []
    if evidence.suppressed_body_signatures:
        labels.append('proved_terminal_plate_subsidiary')
    if any('counter_evidence' in r for r in reasons):
        labels.append('independent_body_counter_evidence')
    if any('ambiguous' in r or 'multiple_hosts' in r or 'not_unique' in r for r in reasons):
        labels.append('ambiguous_host')
    selected, ambiguous = select_corner_brace_body_outcome(evidence.retained_bodies)
    if not labels and len(selected) > 1 and not ambiguous:
        labels.append('genuine_multiple_bodies')
    if not labels:
        labels.append('no_terminal_anchored_contour' if evidence.contour_count else 'incomplete_contour')
    return {
        'source_handle':group.root_handle or '+'.join(sorted(group.handles)),
        'source_handles':sorted(group.handles), 'layer':group.layer,
        'block_names':sorted({b.block_name for b in group.block_instances}),
        'raw_fragment_count':len(evidence.sources), 'contour_count':evidence.contour_count,
        'original_segments':[asdict(s) for s in evidence.sources],
        'body_support':[asdict(s) for s in evidence.body_support],
        'anchored_outline_count':len(evidence.outlines), 'classifications':labels, 'reasons':reasons,
        'retained_body_signatures':[b.signature for b in evidence.retained_bodies],
        'retained_body_geometry':[{'signature':b.signature, 'width':b.rail_separation_mm,
                                   'midline':b.midline, 'rails':[t.supporting_line for t in b.rail_tracks]}
                                  for b in evidence.retained_bodies],
        'suppressed_body_signatures':list(evidence.suppressed_body_signatures),
        'components':[{'body_signatures':c.body_signatures,'status':c.status,'reasons':c.reasons,
                       'decomposition':c.decomposition} for c in evidence.components],
        'ambiguous_outline_witnesses':[
            {'host_signature':p.host_signature,'terminal':p.terminal,'polygon':p.contour.polygon,
             'edge_segment_ids':[e.segment_ids for e in p.contour.edge_support],
             'rail_junction_counts':[len(r.junctions) for r in p.rails],
             'outside_support_ids':[sorted({e.segment_id for e in r.outside_support}) for r in p.rails]}
            for p in evidence.outlines[:2]
        ],
        'potential_subsidiary_assessments':[
            {'body_signature':r.body_signature,'outline_index':r.outline_index,
             'supporting_segment_ids':r.supporting_segment_ids,'counter_evidence':r.counter_evidence}
            for r in evidence.subsidiary_assessments
        ],
    }


def write_sample_inventory(destination: Path) -> None:
    """Deliver all five existing samples; no copied/modified DXF assets."""
    from tests.sample_dxf_assets import SAMPLE_DXF_PATHS
    data = {}
    for path in SAMPLE_DXF_PATHS:
        importer = DXFImporter(path).read()
        records = [source_inventory(g, assess_sample_group(g)) for g in sample_corner_groups(importer)]
        data[path.name] = records
        print(path.name, 'sources=',len(records), 'suppressed=',sum(len(r['suppressed_body_signatures']) for r in records), flush=True)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
