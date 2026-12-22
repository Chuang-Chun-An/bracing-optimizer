"""Exercise the pure Stage B helper on portable pre-implementation ledgers.

Recreated operation tokens authorize no workflow or formal adoption. This driver
only recreates the private immutable geometry/scope inputs for a pure witness.
"""
from collections import Counter
from dataclasses import asdict
from fractions import Fraction
import gzip
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from dxf_import.corner_brace_body_selection import _prove_corner_brace_body_units
from dxf_import.corner_brace_recognition import (
    _CanonicalGeometry, CornerBraceSourceSegment, _CornerBraceBodyAdmissionEvidence,
    _CornerBraceFiniteRelationship, _CornerBraceWalerContactPosition,
    _CornerBraceWalerContactContributor,
)
from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.corner_brace_scope import (
    _CornerBraceLeafScope, _CornerBraceOperationScope,
    _CornerBraceScopeDecision, _CornerBraceTolerantScopeProof,
)
from dxf_import.corner_brace_tolerant_support import _TolerantSupportBundle
from dxf_import.corner_brace_visible_support import (
    _CoverageAtom, _FiniteSupport, _RawFragment, _SupportBundle,
    _TolerantSupportProjection, _FiniteSupportMatch, _DirectSupportAlias, _RawSupportProjection,
)
from dxf_import.models import (
    CornerBraceBodyGeometryEvidence, CornerBraceRailTrackEvidence,
    CornerBraceRailFragmentEvidence, GeometryTolerances,
)


def frozen(value):
    return tuple(frozen(item) for item in value) if isinstance(value, list) else value


def scope(cls, row):
    return cls(**{key: frozen(value) for key, value in row.items()})


def raw(row):
    return _RawFragment(**{**{k: frozen(v) for k, v in row.items()},
                           'leaf': scope(_CornerBraceLeafScope, row['leaf'])})


def support(row):
    return _FiniteSupport(
        tuple(row['line_key']), Fraction(row['start']), Fraction(row['end']),
        tuple(_CoverageAtom(Fraction(a['start']), Fraction(a['end']), tuple(a['raw_indices']))
              for a in row['atoms']),
        tuple((Fraction(position), tuple(indices)) for position, indices in row['endpoint_coverage']),
        frozen(row['relations']),
    )


def match(row):
    return _FiniteSupportMatch(**{
        key: value if isinstance(value, bool) else tuple(Fraction(v) for v in value)
        if isinstance(value, list) else Fraction(value)
        for key, value in row.items()
    })


def bundle(row):
    if 'projection' not in row:
        return _SupportBundle(row['root_key'], tuple(row['source_handles']),
                              scope(_CornerBraceScopeDecision, row['proof']),
                              tuple(map(raw, row['raw'])), tuple(map(support, row['supports'])))
    value = row['projection']
    context = scope(_CornerBraceOperationScope, value['context'])
    original = scope(_CornerBraceScopeDecision, value['original_decision'])
    projection = _TolerantSupportProjection(
        value['operation_key'], context, original, tuple(map(raw, value['raw'])),
        tuple(map(support, value['exact_supports'])), tuple(value['representative_indices']),
        tuple(_DirectSupportAlias(a['support_index'], a['representative_index'], match(a['match']),
                                  tuple(a['eligible_representatives'])) for a in value['direct_aliases']),
        tuple(_RawSupportProjection(a['raw_index'], a['support_index'], a['representative_index'],
                                    match(a['match'])) for a in value['raw_projections']),
    )
    proof = row['proof']
    return _TolerantSupportBundle(_CornerBraceTolerantScopeProof(
        object(), proof['source_fingerprint'], original, context,
        frozen(proof['common_styles']), frozen(proof['groups']),
    ), projection)


def fragment(row):
    return CornerBraceRailFragmentEvidence(**{key: frozen(value) for key, value in row.items()})


def track(row):
    return CornerBraceRailTrackEvidence(**{
        **{key: frozen(value) for key, value in row.items()},
        'fragments': tuple(map(fragment, row['fragments'])),
    })


def body(row):
    return CornerBraceBodyGeometryEvidence(**{
        **{key: frozen(value) for key, value in row.items()},
        'fragments': tuple(map(fragment, row['fragments'])),
        'rail_tracks': tuple(map(track, row['rail_tracks'])),
    })


def admission(row):
    # The helper only reads existing verdict/visible facts and source identities.
    # It neither runs relationship geometry nor grants admission authority.
    def subject(value):
        return WalerSubjectKey(**value) if value is not None else None
    relationships = []
    for value in row['relationships']:
        contact = value['waler_contact_position']
        if contact is not None:
            contact = _CornerBraceWalerContactPosition(**{
                **{key: frozen(item) for key, item in contact.items()},
                'contributors': tuple(_CornerBraceWalerContactContributor(**{
                    **{key: frozen(item) for key, item in contributor.items()},
                    'subject': subject(contributor['subject']),
                }) for contributor in contact['contributors']),
            })
        relationships.append(_CornerBraceFiniteRelationship(**{
            **{key: frozen(item) for key, item in value.items()},
            'waler_subject': subject(value['waler_subject']), 'waler_contact_position': contact,
        }))
    return _CornerBraceBodyAdmissionEvidence(**{
        **{key: frozen(value) for key, value in row.items()}, 'relationships': tuple(relationships),
    })


def main():
    home = Path(__file__).resolve().parent
    result = {}
    for stem in sys.argv[1:] or ('y1a', 'y29-first', 'y05-third', 'y05-first'):
        rows = json.load(gzip.open(home / 'before' / f'{stem}-root-ledger.json.gz', 'rt', encoding='utf8'))
        output = []
        for row in rows.values():
            if row['route'] != 'canonical':
                continue
            value = row['geometry']
            geometry = _CanonicalGeometry(
                tuple(scope(CornerBraceSourceSegment, source) for source in value['sources']),
                tuple(map(track, value['tracks'])), tuple(map(body, value['bodies'])),
                (), value['root_key'], tuple(value['source_handles']),
            )
            outcome = _prove_corner_brace_body_units(
                geometry, bundle(row['bundle']), scope(_CornerBraceOperationScope, row['context']),
                tuple(map(admission, row['admissions'])), GeometryTolerances(),
            )
            output.append(asdict(outcome))
        result[stem] = output
        print(stem, len(output), Counter((len(row['units']), tuple(row['reasons'])) for row in output), flush=True)
    target = home / 'planned' / 'stage-b-actual-helper-audit.json'
    target.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    main()
