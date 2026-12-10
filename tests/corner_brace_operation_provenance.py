"""Synthetic inputs using the unchanged production scope/bundle/core constructors.

T1 is an explicit test source owner; it is never inferred from a computed ID.
No saved corpus, oracle, or product serializer is changed by these fixtures.
"""
from dataclasses import replace

from dxf_import.models import SourceGeometry, CornerBraceBodyRelationshipAssessment, GeometryTolerances
from dxf_import.recognition import (
    _corner_brace_finite_core_from_group, _corner_brace_body_provenance_view, _corner_brace_source_rows,
)
from dxf_import.corner_brace_recognition import build_corner_brace_body_hypotheses
from tests.test_corner_brace_visible_support_geometry import scoped_group
from tests.test_dxf_corner_brace_repair import _result
from tests.corner_brace_review_fixtures import load_fixture
from dxf_import.source_exclusion import manual_override_from_mapping

RAILS = (((0., 0.), (600., 0.)), ((0., 300.), (600., 300.)))


def expression(kind):
    if kind == "duplicate":
        return (*RAILS, *RAILS)
    if kind == "reverse":
        return (*RAILS, *((b, a) for a, b in RAILS))
    if kind == "covered":
        return (*RAILS, ((100., 0.), (200., 0.)), ((400., 300.), (250., 300.)))
    if kind == "fragmented":
        return tuple(((float(x), y), (float(x+75), y)) for y in (0., 300.) for x in range(0, 600, 75))
    if kind == "reordered":
        return tuple(reversed((*RAILS, *RAILS)))
    if kind == "namespace":
        # The real constructor assigns different computation IDs when an
        # additional unselected finite support precedes these two carriers.
        return (((-100., -1000.), (700., -1000.)), *RAILS)
    return RAILS


def traced_world(kind="continuous", *, operation, label="different-computation-label", legacy=False):
    lines = expression(kind)
    group, contexts = scoped_group(lines)
    # Explicit synthetic fixture input: retain the actual producer's leaf path,
    # style and transform proof, with T1 as this fixture's source/root owner.
    # Use untranslated unit input so the required 8x75 / 600 boundary is exact.
    group.key = "corner_brace:T1"
    group.handles = {"T1"}
    group.root_handle = "T1"
    for primitive in group.primitives:
        leaf = primitive.scope_evidence
        primitive.source_handle = "T1"
        primitive.scope_evidence = replace(leaf, root_key=group.key,
            instance_path=("T1", *leaf.instance_path[1:]),
            proofs=tuple((k, "fixture:explicit-root:T1" if k == "root" else v) for k, v in leaf.proofs))
    # Instance paths from the production producer already end at real leaf IDs.
    context = replace(contexts[0], root_key=group.key, source_handles=("T1",),
        elevation_owner="corner_brace:T1", activity_owner="corner_brace:T1",
        proofs=tuple((k, "fixture:explicit-T1:"+k) for k, _ in contexts[0].proofs))
    payload, reasons = _corner_brace_finite_core_from_group(group, (context,), GeometryTolerances())
    if reasons or payload is None:
        raise AssertionError((reasons, "fixture must use the actual proved bundle constructor"))
    bundle, computation = payload
    raw_sources = tuple(row[0] for row in _corner_brace_source_rows(group)) if legacy else ()
    bodies = (build_corner_brace_body_hypotheses(group.key, ("T1",), raw_sources, GeometryTolerances())
              if legacy else computation.bodies)
    # Pick by the explicit expected selected finite geometry, never by ID or
    # index. This selection is fixture setup, not resolver matching logic.
    selected = tuple(b for b in bodies if
        {f.line for t in b.rail_tracks for f in t.fragments} == set(RAILS))
    if len(selected) != 1:
        raise AssertionError("Fixture lacks its unique expected rail pair")
    original = selected[0]
    body = replace(original, signature=label)
    if not legacy:
        computation = replace(computation, bodies=tuple(body if b is original else b for b in computation.bodies))
    base, _ = _result(target_kind="unresolved", include_primary=False)
    manual = manual_override_from_mapping(load_fixture("B1-minimal-fixture-payload.json.gz")["override"]).corner_brace_repair
    # Explicit relationship selection is input to this consumer unit fixture.
    # These tests do not adopt a brace or claim an ownership/relationship solve.
    relationship = CornerBraceBodyRelationshipAssessment(
        body.signature, base.walers[0].source_handles, base.struts[0].source_handles,
        (manual.adopted_world_start, manual.adopted_world_end), 600., 2., (1., 1.),
        (), (), (), (0., 0.), "complete", True)
    world = replace(base, source_geometry=tuple(SourceGeometry("corner_brace", "T1", raw.line,
        False, "S-BEAM", raw.entity_type) for raw in bundle.raw),
        corner_brace_body_evidence=(body,), corner_brace_relationship_assessments=(relationship,))
    view = _corner_brace_body_provenance_view(bundle, computation, context, body, (relationship,),
        operation=operation, source_fingerprint=world.source_fingerprint, _raw_sources=raw_sources)
    if view is None:
        raise AssertionError("Production provenance projection rejected complete fixture")
    return world, view


def traced_pair(kind="continuous"):
    manual = manual_override_from_mapping(load_fixture("B1-minimal-fixture-payload.json.gz")["override"]).corner_brace_repair
    operation = object()
    old, old_view = traced_world(operation=operation, label=manual.body_signature, legacy=True)
    current, view = traced_world(kind, operation=operation)
    return old, current, manual, dict(_saved_views=(old_view,), _current_views=(view,), _operation=operation)
