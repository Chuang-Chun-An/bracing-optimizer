"""Private block-body helpers owned by staged recognition activation.

Definition content can identify geometry, never another root's authority.
Current physical supports and all downstream gates remain root-local.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math

from . import corner_brace_recognition as core
from .corner_brace_support_audit import _CornerBraceSupportEvidence, _binary64_line
from .corner_brace_visible_support import _SupportBundle
from .corner_brace_tolerant_support import _TolerantSupportBundle


class _CornerBraceTemplateMiss(ValueError):
    """Expected qualification miss; the caller keeps the complete root path."""


def _dxf_value(value: object) -> tuple:
    """Snapshot known DXF scalar/coordinate values, preserving binary64 bits."""
    if type(value) in (str, int, bool, type(None)):
        return type(value).__name__, value
    if type(value) is float:
        if not math.isfinite(value):
            raise _CornerBraceTemplateMiss('nonfinite_definition_property')
        return 'float', value.hex()
    # Vec3 is the only nonscalar LINE property accepted by this first version.
    from .importer import _corner_brace_template_coordinate
    coordinate = _corner_brace_template_coordinate(value)
    if coordinate is not None:
        return 'Vec3', tuple(_dxf_value(v) for v in coordinate)
    raise _CornerBraceTemplateMiss('unknown_definition_property')


def _entity_snapshot(entity: object) -> tuple:
    if entity.has_extension_dict:
        raise _CornerBraceTemplateMiss('unsupported_extension_dictionary')
    return entity.dxftype(), tuple(sorted(
        (key, _dxf_value(value)) for key, value in entity.dxf.all_existing_dxf_attribs().items()))


def _definition_snapshot(definition: object) -> tuple:
    from .importer import _corner_brace_template_line_leaves
    leaves = _corner_brace_template_line_leaves(definition)
    if leaves is None:
        raise _CornerBraceTemplateMiss('line_only_definition_required')
    if any(float(p.z) != 0.0 for leaf in leaves for p in (leaf.dxf.start, leaf.dxf.end)):
        raise _CornerBraceTemplateMiss('xy_definition_plane_required')
    if float(definition.block.dxf.base_point.z) != 0.0:
        raise _CornerBraceTemplateMiss('xy_definition_plane_required')
    return (_entity_snapshot(definition.block), _entity_snapshot(definition.block_record),
            tuple(_entity_snapshot(leaf) for leaf in leaves))


def _style_inputs(document: object, insert: object, definition: object, styles: tuple) -> tuple:
    """Only the DXF table/header facts read by resolved LINE rendering."""
    layer_names = {str(insert.dxf.layer), *(str(leaf.dxf.layer) for leaf in definition)}
    layers = tuple((name, tuple(sorted((key, _dxf_value(value))
        for key, value in document.layers.get(name).dxf.all_existing_dxf_attribs().items())))
        for name in sorted(layer_names))
    names = {str(dict(row[4])['linetype']) for row in styles}
    linetypes = []
    for name in sorted(names):
        entry = document.linetypes.get(name)
        linetypes.append((name, _entity_snapshot(entry), tuple(
            (tag.code, _dxf_value(tag.value)) for tag in entry.pattern_tags.tags)))
    headers = tuple((name, _dxf_value(document.header.get(name))) for name in
        ('$LTSCALE', '$CELTSCALE', '$LWDEFAULT', '$PSTYLEMODE', '$INSUNITS'))
    return layers, tuple(linetypes), headers


def _template_dependencies() -> tuple:
    from . import corner_brace_body_ranking as ranking
    from . import corner_brace_body_selection as selection
    from . import recognition
    from . import corner_brace_template_independence as independence
    from . import corner_brace_template_qualification as qualification
    from .corner_brace_activation import _CORNER_BRACE_RECOGNITION_POLICY
    from .importer import (_corner_brace_template_line_leaves, _corner_brace_template_insert_definition,
                          _corner_brace_template_coordinate)
    return (_definition_snapshot, _entity_snapshot, _dxf_value, _style_inputs,
            _corner_brace_template_line_leaves, _corner_brace_template_insert_definition,
            _corner_brace_template_coordinate,
            _block_body_source, _relative_leaf, _point, _raw_indices,
            _CornerBraceDefinitionWitness, _CornerBraceBlockBodyTemplate, _CornerBraceTemplateGeometry,
            core.canonical_direction, core.canonical_normal,
            core._ordered_line, core._merged_intervals, core._canonical_project_track,
            core._canonical_world_line, core._stable_hash,
            core._corner_brace_valid_rail_window, core._admit_corner_brace_body,
            core._canonical_body_measurement_projection,
            core.CORNER_BRACE_VISIBLE_LENGTH_TOTAL_END_ALLOWANCE_MM,
            _make_block_body_template, _apply_block_body_template, _qualified_prototype_body,
            _CornerBraceBlockBodyCollection, _make_block_body_collection, _apply_block_body_collection,
            selection._prove_corner_brace_geometry_units,
            independence._dependencies(), qualification._dependencies(),
            core._build_canonical_geometry, core._selected_body_measurement,
            ranking._rank_corner_brace_body_units, selection._prove_corner_brace_body_units,
            recognition._refine_corner_brace_axis_intersections, _CORNER_BRACE_RECOGNITION_POLICY)


def _relative_leaf(raw: object) -> tuple:
    return raw.leaf.leaf_handle, raw.leaf.instance_path[1:], raw.entity_type, raw.order[1]


def _point(matrix: object, value: tuple) -> tuple[float, float]:
    point = matrix.transform((*value, 0.0))
    return float(point.x), float(point.y)


@dataclass(frozen=True)
class _CornerBraceBlockSource:
    """One current INSERT's metadata, never a reusable scope proof."""
    root: str
    document: object
    insert: object
    definition: object
    definition_snapshot: tuple
    insert_snapshot: tuple
    style_snapshot: tuple
    style_inputs: tuple
    fingerprint: str
    dependencies: tuple
    leaf_keys: tuple

    @property
    def lookup_key(self) -> tuple:
        # Strong references above prevent ID reuse. Hits still compare actual
        # definition/document references and the complete content below.
        return (id(self.document), id(self.definition), self.definition_snapshot,
                self.style_snapshot, self.style_inputs, self.fingerprint, self.dependencies)

    def same_content(self, other: object) -> bool:
        return (type(other) is _CornerBraceBlockSource
                and self.document is other.document and self.definition is other.definition
                and self.definition_snapshot == other.definition_snapshot
                and self.style_snapshot == other.style_snapshot
                and self.style_inputs == other.style_inputs
                and self.fingerprint == other.fingerprint and self.dependencies == other.dependencies)

    def current(self) -> bool:
        try:
            return (self.dependencies == _template_dependencies()
                    and self.insert.doc is self.document
                    and self.document.entitydb.get(self.insert.dxf.handle) is self.insert
                    and self.document.blocks.get(self.insert.dxf.name) is self.definition
                    and _entity_snapshot(self.insert) == self.insert_snapshot
                    and _definition_snapshot(self.definition) == self.definition_snapshot
                    and _style_inputs(self.document, self.insert, self.definition, self.style_snapshot)
                        == self.style_inputs)
        except _CornerBraceTemplateMiss:
            return False


def _block_body_source(insert: object, group: object, bundle: object, context: object,
                       owner: object, support_evidence: object) -> _CornerBraceBlockSource:
    """Prove actual content/transform/leaf metadata; no geometry-only matching."""
    from .importer import _corner_brace_template_insert_definition
    if (type(support_evidence) is not _CornerBraceSupportEvidence
            or type(bundle) not in (_SupportBundle, _TolerantSupportBundle)
            or not support_evidence.valid_for(bundle, context=context,
                operation=owner.token, source_fingerprint=owner.source_fingerprint)):
        raise _CornerBraceTemplateMiss('current_root_support_evidence_required')
    metadata = _corner_brace_template_insert_definition(insert)
    if metadata is None:
        raise _CornerBraceTemplateMiss('supported_actual_top_level_insert_required')
    document, definition = metadata
    if (group.constituent_groups
            or group.root_entity_type != 'INSERT' or group.root_handle != insert.dxf.handle
            or bundle.source_handles != (insert.dxf.handle,)):
        raise _CornerBraceTemplateMiss('complete_top_level_insert_required')
    snapshot = _definition_snapshot(definition)
    leaves = {leaf.dxf.handle: leaf for leaf in definition}
    if len(leaves) != len(bundle.raw):
        raise _CornerBraceTemplateMiss('complete_leaf_bijection_required')
    keys = tuple(_relative_leaf(raw) for raw in bundle.raw)
    if len(set(keys)) != len(keys):
        raise _CornerBraceTemplateMiss('unique_leaf_segment_required')
    styles = []
    matrix = insert.matrix44()
    for raw in bundle.raw:
        leaf = leaves.get(raw.leaf.leaf_handle)
        if (leaf is None or raw.leaf.instance_path != (insert.dxf.handle, leaf.dxf.handle)
                or raw.entity_type != 'LINE' or raw.order[1] != 0):
            raise _CornerBraceTemplateMiss('actual_leaf_path_required')
        expected = tuple((float(p.x), float(p.y)) for p in
            matrix.transform_vertices((leaf.dxf.start, leaf.dxf.end)))
        if _binary64_line(raw.line) != _binary64_line(expected):
            raise _CornerBraceTemplateMiss('actual_definition_wcs_bits_mismatch')
        styles.append((_relative_leaf(raw), raw.leaf.effective_layer, raw.leaf.role,
            raw.leaf.usage, raw.leaf.style, raw.leaf.visible))
    style_snapshot = tuple(sorted(styles))
    return _CornerBraceBlockSource(bundle.root_key, document, insert, definition, snapshot,
        _entity_snapshot(insert), style_snapshot,
        _style_inputs(document, insert, definition, style_snapshot), owner.source_fingerprint,
        _template_dependencies(), keys)


@dataclass(frozen=True)
class _CornerBraceDefinitionWitness:
    leaf_key: tuple
    raw_interval: tuple[Fraction, Fraction] = (Fraction(0), Fraction(1))


@dataclass(frozen=True)
class _CornerBraceBlockBodyTemplate:
    """Pure local measurement plus finite definition indices, no live grant."""
    content_key: tuple
    prototype_root: str
    generation: int
    local_midline: tuple
    width: float
    sides: tuple[tuple[_CornerBraceDefinitionWitness, ...], ...]
    unit_leaves: tuple
    principal_leaves: tuple
    tolerances: object


@dataclass(frozen=True)
class _CornerBraceBlockBodyCollection:
    """Complete reliable units and separation proof, without live authority."""
    content_key: tuple
    prototype_root: str
    generation: int
    qualification: object
    independence: object
    tolerances: object
    fallback_template: _CornerBraceBlockBodyTemplate | None = None


@dataclass(frozen=True)
class _CornerBraceTemplateGeometry:
    """An explicitly incomplete enumeration; only these two tracks were bound."""
    sources: tuple
    tracks: tuple
    bodies: tuple
    pairs: tuple
    root_key: str
    source_handles: tuple
    template: _CornerBraceBlockBodyTemplate | _CornerBraceBlockBodyCollection
    source: _CornerBraceBlockSource
    unit_plan: object
    binding: object = None
    independence: object = None


def _raw_indices(bundle: object, source: object) -> tuple[int, ...]:
    if type(bundle) is _TolerantSupportBundle:
        return tuple(sorted({w.raw_index for w in bundle.trace_line(source.line)
                             if w.query_overlap[0] < w.query_overlap[1]}))
    from .corner_brace_visible_support import _exact_interval
    key, lo, hi = _exact_interval(source.line)
    matches = tuple(s for s in bundle.supports
                    if s.line_key == key and s.start <= lo < hi <= s.end)
    if len(matches) != 1:
        raise _CornerBraceTemplateMiss('finite_source_index_not_unique')
    return tuple(sorted({i for a in matches[0].atoms if max(lo,a.start) < min(hi,a.end)
                         for i in a.raw_indices}))


def _qualified_prototype_body(route: object, roles: dict, tolerances: object,
                              support_evidence: object) -> object:
    """Use the existing selected winner, full Ownership and current finite gate."""
    from .corner_brace_activation import _CornerBraceRootRoute
    from . import recognition as rec
    if (type(route) is not _CornerBraceRootRoute or route.route != 'canonical'
            or type(route.deferred.geometry) is not core._CanonicalGeometry
            or type(support_evidence) is not _CornerBraceSupportEvidence
            or not support_evidence.valid_for(route.bundle, context=route.context,
                operation=route.operation)
            or route.unit_plan is None or not route.unit_plan.proved
            or len(route.unit_plan.units) != 1 or route.body_ranking is None
            or not route.body_ranking.usable or len(route.body_ranking.active_signatures) != 1
            or route.ownership_blocked):
        raise _CornerBraceTemplateMiss('one_complete_qualified_source_unit_required')
    signature, = route.body_ranking.active_signatures
    selected = tuple(b for b in route.deferred.geometry.bodies if b.signature == signature)
    admissions = tuple(a for a in route.admissions if a.body_signature == signature and a.admitted)
    retained = route.computation.assessment.retained_bodies
    if (len(selected) != 1 or len(admissions) != 1 or len(retained) != 1
            or retained[0].signature != signature):
        raise _CornerBraceTemplateMiss('prototype_winner_not_retained')
    candidates, messages = rec._corner_brace_candidates_from_evidence(route.deferred.group,
        route.computation.sources, route.computation.assessment,
        external_occluding_lines=route.deferred.external_occluding_lines, selected_view=True)
    if len(candidates) != 1 or messages:
        raise _CornerBraceTemplateMiss('prototype_ownership_gate_failed')
    candidate = candidates[0]
    candidate.corner_brace_admission_evidence = admissions[0]
    candidate.corner_brace_body_evidence = core._canonical_body_measurement_projection(
        candidate.corner_brace_body_evidence, tolerances)
    current = dict(roles)
    current['corner_brace'] = [candidate]
    messages = rec._refine_corner_brace_axis_intersections(current, tolerances)
    if (messages or len(current['corner_brace']) != 1
            or len(candidate.corner_brace_relationship_assessments) != 1
            or not candidate.corner_brace_relationship_assessments[0].hard_valid):
        raise _CornerBraceTemplateMiss('prototype_current_finite_relationship_gate_failed')
    return selected[0]


def _make_block_body_template(source: _CornerBraceBlockSource, route: object, roles: dict,
                             tolerances: object, support_evidence: object,
                             *, generation: int) -> _CornerBraceBlockBodyTemplate:
    if (type(source) is not _CornerBraceBlockSource or source.root != route.root
            or not source.current()):
        raise _CornerBraceTemplateMiss('prototype_definition_or_source_not_current')
    body = _qualified_prototype_body(route, roles, tolerances, support_evidence)
    if not (tolerances.minimum_corner_brace_rail_separation_mm < body.rail_separation_mm
            <= tolerances.maximum_corner_brace_rail_separation_mm):
        raise AssertionError('Prototype lost its original body width gate')
    by_id = {s.id:s for s in route.deferred.geometry.sources}
    sides = []
    for track in body.rail_tracks:
        indices = set()
        for fragment in track.fragments:
            original = by_id.get(fragment.id)
            if original is None or original.line != fragment.line:
                raise _CornerBraceTemplateMiss('prototype_full_finite_source_required')
            indices.update(_raw_indices(route.bundle, original))
        if not indices:
            raise _CornerBraceTemplateMiss('prototype_side_source_incomplete')
        sides.append(tuple(_CornerBraceDefinitionWitness(_relative_leaf(route.bundle.raw[i]))
                           for i in sorted(indices, key=lambda i:_relative_leaf(route.bundle.raw[i]))))
    unit, = route.unit_plan.units
    principal = {i for identifier in unit.principal_support_ids
                 for i in _raw_indices(route.bundle, by_id[identifier])}
    inverse = source.insert.matrix44().copy()
    inverse.inverse()
    return _CornerBraceBlockBodyTemplate(source.lookup_key, source.root, generation,
        tuple(_point(inverse,p) for p in body.midline), body.rail_separation_mm, tuple(sides),
        tuple(sorted(_relative_leaf(route.bundle.raw[i]) for i in unit.raw_indices)),
        tuple(sorted(_relative_leaf(route.bundle.raw[i]) for i in principal)), tolerances)


def _apply_block_body_template(template: _CornerBraceBlockBodyTemplate,
        source: _CornerBraceBlockSource, bundle: object, context: object,
        owner: object, support_evidence: object, tolerances: object) -> _CornerBraceTemplateGeometry:
    """Bind actual finite source windows; do not enumerate candidates or rank."""
    if type(template) is _CornerBraceBlockBodyCollection:
        return _apply_block_body_collection(template, source, bundle, context,
            owner, support_evidence, tolerances)
    from .models import CornerBraceBodyGeometryEvidence, CornerBraceRailFragmentEvidence, CornerBraceRailTrackEvidence
    from .corner_brace_body_selection import _CornerBraceBodyUnit, _CornerBraceBodyUnitPlan
    if (type(template) is not _CornerBraceBlockBodyTemplate or not source.current()
            or template.content_key != source.lookup_key or template.tolerances != tolerances
            or type(support_evidence) is not _CornerBraceSupportEvidence
            or not support_evidence.valid_for(bundle, context=context,
                operation=owner.token, source_fingerprint=source.fingerprint)):
        raise _CornerBraceTemplateMiss('current_content_policy_and_root_evidence_required')
    if (not tolerances.minimum_corner_brace_rail_separation_mm < template.width
            <= tolerances.maximum_corner_brace_rail_separation_mm
            or any(type(value) is not float or not math.isfinite(value)
                   for point in template.local_midline for value in point)):
        raise AssertionError('Corrupt block body template measurement')
    raw_by_leaf = {_relative_leaf(raw):i for i,raw in enumerate(bundle.raw)}
    if len(raw_by_leaf) != len(bundle.raw):
        raise _CornerBraceTemplateMiss('unique_actual_leaf_required')
    sources = tuple(core.CornerBraceSourceSegment(f'GEOMETRY:{i:08d}', bundle.source_handles[0], s.line)
                    for i,s in enumerate(bundle.supports))
    memberships = tuple(set(_raw_indices(bundle,s)) for s in sources)
    lengths = {s.id:physical.squared_length for s,physical in zip(sources,bundle.supports)}
    eligible = tuple(s for s in sources if lengths[s.id] >= Fraction(tolerances.minimum_component_length_mm)**2)
    matrix = source.insert.matrix44()
    midline = core._ordered_line(*tuple(_point(matrix,p) for p in template.local_midline))
    direction = core.canonical_direction(midline)
    if direction is None:
        raise _CornerBraceTemplateMiss('degenerate_template_body')
    normal = core.canonical_normal(direction)
    tracks = []
    side_source_ids = []
    for witnesses in template.sides:
        if any(w.raw_interval != (Fraction(0),Fraction(1)) or w.leaf_key not in raw_by_leaf for w in witnesses):
            raise _CornerBraceTemplateMiss('actual_finite_leaf_interval_missing')
        indices = {raw_by_leaf[w.leaf_key] for w in witnesses}
        chosen = tuple(i for i, members in enumerate(memberships) if members & indices)
        if not chosen or any(not all(set(a.raw_indices)&indices for a in bundle.supports[i].atoms) for i in chosen):
            raise _CornerBraceTemplateMiss('selected_leaf_does_not_cover_actual_carrier')
        members = tuple(sources[i] for i in chosen)
        window = core._corner_brace_valid_rail_window(members,eligible,tolerances,lengths)
        if window is None:
            raise _CornerBraceTemplateMiss('current_selected_window_invalid')
        fragments = tuple(CornerBraceRailFragmentEvidence(s.id,s.source_handle,s.line,
            math.fsum(core._dot(p,window.normal) for p in s.line)/2,
            tuple(sorted(core._dot(p,window.direction) for p in s.line))) for s in members)
        intervals = tuple(f.interval for f in fragments)
        offset = math.fsum(f.normal_offset_mm for f in fragments)/len(fragments)
        identity = 'TEMPLATE-TRACK:'+core._stable_hash((bundle.root_key,tuple(s.id for s in members)))
        track = CornerBraceRailTrackEvidence(identity,fragments,
            core._canonical_world_line(window.direction,window.normal,offset,
                min(a for a,b in intervals),max(b for a,b in intervals)),
            window.direction,window.normal,tuple(f.normal_offset_mm for f in fragments),
            core._merged_intervals(intervals,tolerances.corner_brace_track_seam_mm))
        tracks.append(core._canonical_project_track(track,window.direction,window.normal,tolerances))
        side_source_ids.append(frozenset(s.id for s in members))
    if len(tracks) != 2 or side_source_ids[0] & side_source_ids[1]:
        raise _CornerBraceTemplateMiss('independent_selected_sides_required')
    tracks = tuple(sorted(tracks,key=lambda t:math.fsum(core._dot(p,normal) for p in t.supporting_line)/2))
    signature = 'TEMPLATE-BODY:'+core._stable_hash((bundle.root_key,tuple(t.id for t in tracks),
        tuple(tuple(v.hex() for v in p) for p in midline),template.width.hex()))
    body = CornerBraceBodyGeometryEvidence(signature,bundle.root_key,bundle.source_handles,
        tuple(f for t in tracks for f in t.fragments),tracks,tuple(t.id for t in tracks),
        tuple(t.id for t in tracks),direction,normal,midline,template.width,
        tuple(t.merged_intervals for t in tracks))
    unit_raw = {raw_by_leaf[key] for key in template.unit_leaves if key in raw_by_leaf}
    principal_raw = {raw_by_leaf[key] for key in template.principal_leaves if key in raw_by_leaf}
    if len(unit_raw) != len(template.unit_leaves) or len(principal_raw) != len(template.principal_leaves):
        raise _CornerBraceTemplateMiss('unit_source_index_incomplete')
    if any(members & unit_raw and not members <= unit_raw for members in memberships):
        raise _CornerBraceTemplateMiss('source_unit_boundary_not_uniquely_rebound')
    unit_ids = tuple(s.id for s,members in zip(sources,memberships) if members <= unit_raw)
    if not set().union(*side_source_ids) <= set(unit_ids):
        raise _CornerBraceTemplateMiss('selected_body_outside_proved_unit')
    principal_ids = tuple(s.id for s,members in zip(sources,memberships) if members & principal_raw)
    unit_key = 'BODY-UNIT:'+core._stable_hash((bundle.root_key,'block-definition-template',unit_ids))
    unit = _CornerBraceBodyUnit(unit_key,unit_ids,(signature,),tuple(sorted(unit_raw)),principal_ids,
        'block_definition_single_unit_template')
    plan = _CornerBraceBodyUnitPlan(bundle.root_key,(unit,),
        tuple(s.id for s in sources if s.id not in unit_ids))
    return _CornerBraceTemplateGeometry(sources,tracks,(body,),(),bundle.root_key,bundle.source_handles,
        template,source,plan)


def _make_block_body_collection(source: _CornerBraceBlockSource, route: object,
        tolerances: object, support_evidence: object, *, generation: int) -> _CornerBraceBlockBodyCollection:
    """Additional template-only proof; never tighten general grouping/ranking."""
    from .corner_brace_activation import _CornerBraceRootRoute
    from .corner_brace_body_selection import _prove_corner_brace_geometry_units
    from .corner_brace_template_independence import _prove_template_independence
    from .corner_brace_template_qualification import _qualify_template_bodies
    if (type(source) is not _CornerBraceBlockSource or type(route) is not _CornerBraceRootRoute
            or source.root != route.root or route.route != 'canonical'
            or route.deferred is None or type(route.deferred.geometry) is not core._CanonicalGeometry):
        raise _CornerBraceTemplateMiss('complete_first_root_geometry_required')
    if (not source.current() or type(support_evidence) is not _CornerBraceSupportEvidence
            or not support_evidence.valid_for(route.bundle, context=route.context,
                operation=route.operation, source_fingerprint=source.fingerprint)):
        raise AssertionError('Prototype lost its current definition or actual root authority')
    if type(generation) is not int or generation <= 0:
        raise AssertionError('Invalid complete template generation')
    plan = _prove_corner_brace_geometry_units(route.deferred.geometry, route.bundle,
        route.context, tolerances, _support_evidence=support_evidence)
    qualification = _qualify_template_bodies(source, route.deferred.geometry, route.bundle,
        plan, tolerances, projection=support_evidence.audited_projection_for(
            route.bundle, context=route.context, operation=route.operation))
    independence = _prove_template_independence(route.deferred.geometry,
        route.bundle, plan, tolerances)
    return _CornerBraceBlockBodyCollection(source.lookup_key, source.root, generation,
        qualification, independence, tolerances)


def _apply_block_body_collection(template, source, bundle, context, owner,
                                 support_evidence, tolerances) -> _CornerBraceTemplateGeometry:
    """Bind the whole reliable collection before adopting any unit."""
    from .corner_brace_template_independence import _bind_template_independence
    from .corner_brace_template_qualification import _bind_template_bodies
    if (type(template) is not _CornerBraceBlockBodyCollection
            or type(source) is not _CornerBraceBlockSource
            or not source.current() or template.content_key != source.lookup_key
            or template.tolerances != tolerances
            or type(support_evidence) is not _CornerBraceSupportEvidence
            or not support_evidence.valid_for(bundle, context=context,
                operation=owner.token, source_fingerprint=source.fingerprint)):
        raise AssertionError('Collection binding lost its actual content or live root authority')
    binding = _bind_template_bodies(template.qualification, source, bundle, tolerances,
        projection=support_evidence.audited_projection_for(bundle, context=context,
            operation=owner.token))
    independence = _bind_template_independence(template.independence, bundle,
        binding.unit_plan, binding.sources, binding.bodies, tolerances)
    tracks = tuple(track for body in binding.bodies for track in body.rail_tracks)
    return _CornerBraceTemplateGeometry(binding.sources, tracks, binding.bodies, (),
        bundle.root_key, bundle.source_handles, template, source,
        binding.unit_plan, binding, independence)
