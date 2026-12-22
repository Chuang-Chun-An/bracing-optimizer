"""Private operation-local CornerBrace scope facts, never recognition authority.

These records are deliberately absent from result models and serializers.
Even a proved scope does not enable a canonical recognition path.
"""
from __future__ import annotations

from dataclasses import dataclass, fields
import ast
import math


_SCOPE_SCALAR_TYPES = frozenset((str, bool, int, float, type(None)))
# Code-structure table only: exact dataclass -> field names. No evidence values.
_SCOPE_RECORD_FIELD_NAMES: dict[type, tuple[str, ...]] = {}


def _check_immutable(record: object) -> None:
    """Reject mutable containers at this small evidence boundary."""
    def check(value: object) -> None:
        # Exact scalar types are neither tuples nor scope records: same outcome.
        if type(value) in _SCOPE_SCALAR_TYPES:
            return
        if isinstance(value, tuple):
            for item in value:
                check(item)
        elif isinstance(value, _CornerBraceOperationScope):
            _check_immutable(value)
        else:
            raise TypeError("CornerBrace scope facts must contain immutable scalar tuples")
    kind = type(record)
    names = _SCOPE_RECORD_FIELD_NAMES.get(kind)
    if names is None:
        names = tuple(field.name for field in fields(record))
        if kind in (_CornerBraceLeafScope, _CornerBraceOperationScope, _CornerBraceScopeDecision):
            _SCOPE_RECORD_FIELD_NAMES[kind] = names
    for name in names:
        check(getattr(record, name))


@dataclass(frozen=True)
class _CornerBraceLeafScope:
    root_key: str
    leaf_handle: str = ""
    instance_path: tuple[str, ...] = ()
    effective_layer: str | None = None
    usage: str | None = None
    role: str | None = None
    style: tuple[tuple[str, str | float | int], ...] = ()
    visible: bool | None = None
    transform: tuple[float, ...] = ()
    world_z: tuple[float, ...] = ()
    # (fact name, exact existing producer/source reference), not inferred values.
    proofs: tuple[tuple[str, str], ...] = ()
    issues: tuple[str, ...] = ()
    # Why ``visible`` is False: layer_off, layer_frozen, entity_invisible.
    hidden_reasons: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        _check_immutable(self)


@dataclass(frozen=True)
class _CornerBraceOperationScope:
    root_key: str
    source_handles: tuple[str, ...] = ()
    elevation_owner: str | None = None
    elevation_status: str = "unknown"
    activity_owner: str | None = None
    activity: str = "unknown"
    authority: str = "unknown"
    target_owners: tuple[str, ...] = ()
    proofs: tuple[tuple[str, str], ...] = ()
    protected_references: tuple[tuple[str, str], ...] = ()
    complete: bool = False
    issues: tuple[str, ...] = ()
    # Importer-proved existing assembly, not a new elevation/authority owner.
    constituents: tuple[_CornerBraceOperationScope, ...] = ()
    assembly_basis: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        _check_immutable(self)


@dataclass(frozen=True)
class _CornerBraceScopeDecision:
    root_key: str
    proved: bool = False
    reasons: tuple[str, ...] = ("missing_operation_context",)
    # Immutable proof projection: partition identity and its leaf references.
    partitions: tuple[tuple[str, tuple[str, ...]], ...] = ()
    proofs: tuple[tuple[str, str], ...] = ()
    # Independent, producer-checked facts. None means not assessed, never safe.
    # `proved` remains the conservative combined scope gate during migration;
    # neither it nor geometry_proved establishes a formal connection.
    geometry_reasons: tuple[str, ...] | None = None
    adoption_reasons: tuple[str, ...] | None = None
    elevation_reasons: tuple[str, ...] | None = None
    # Style-inclusive partitions above remain the complete drawing evidence.
    # These partitions separate actual computation boundaries from rendering.
    computation_partitions: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def __post_init__(self) -> None:
        _check_immutable(self)

    @property
    def geometry_proved(self) -> bool:
        """Reliable current-source scope only; not permission to adopt it."""
        return self.geometry_reasons == ()

    @property
    def computation_key(self) -> str:
        """A full-group key, never an arbitrary first drawing-style partition."""
        if not self.geometry_proved or len(self.computation_partitions) != 1:
            raise ValueError('Unproved CornerBrace computation scope')
        if len(self.partitions) == 1:
            return self.partitions[0][0]
        # All leaf/style memberships stay in the proof, not in a physical key.
        return self.computation_partitions[0][0]


def _resolved_scope_style(leaf: _CornerBraceLeafScope) -> bool:
    """Resolved DXF rendering, including a known pattern on one finite LINE."""
    style = dict(leaf.style)
    if (len(style) != len(leaf.style)
            or set(style) != {'color', 'linetype', 'pattern', 'lineweight', 'linetype_scale'}
            or not str(style.get('color', '')).startswith('#')
            or str(style.get('linetype', '')).upper() in {'', 'BYLAYER', 'BYBLOCK'}):
        return False
    for field, inclusive in (('lineweight', True), ('linetype_scale', False)):
        value = style[field]
        if (type(value) not in (int, float) or not math.isfinite(value)
                or (value < 0 if inclusive else value <= 0)):
            return False
    if type(style['pattern']) is not str:
        return False
    if style['pattern'] == '()':
        return True
    try:
        pattern = ast.literal_eval(style['pattern'])
    except (ValueError, SyntaxError):
        return False
    return (type(pattern) is tuple
            and all(type(v) in (int, float) and math.isfinite(v) and v > 0 for v in pattern))


def _hidden_only_by_layer_off(leaf: _CornerBraceLeafScope) -> bool:
    return leaf.visible is False and leaf.hidden_reasons == ("layer_off",)


def _mixes_visible_and_layer_off(leaves) -> bool:
    known = tuple(leaf for leaf in leaves if leaf is not None)
    return (any(leaf.visible is True for leaf in known)
            and any("layer_off" in leaf.hidden_reasons for leaf in known))


def _corner_brace_hidden_causes(leaves) -> tuple[str, ...]:
    """Named causes that keep a source unresolved, in display order.

    A source whose leaves are all hidden only by a switched-off layer has none:
    like every other member role, the user's layer assignment decides its use.
    """
    known = tuple(leaf for leaf in leaves if leaf is not None)
    if any("visibility_unresolved" in leaf.issues
           or (leaf.visible is not True and not leaf.hidden_reasons) for leaf in known):
        return ()  # Another unproved visibility fact also blocks this source.
    reasons = {reason for leaf in known for reason in leaf.hidden_reasons}
    causes = [reason for reason in ("layer_frozen", "entity_invisible") if reason in reasons]
    if _mixes_visible_and_layer_off(leaves):
        causes.append("mixed_layer_off")
    return tuple(causes)


def _assess_corner_brace_scope(
    root_key: str,
    source_handles: tuple[str, ...],
    leaves: tuple[_CornerBraceLeafScope | None, ...],
    contexts: tuple[_CornerBraceOperationScope, ...] | None,
) -> _CornerBraceScopeDecision:
    """Assess source geometry, adoption protection and elevation independently.

    All original source checks are retained. A saved/manual/excluded marker
    does not change the leaves; missing/foreign source proof still fails closed.
    Actual finite relationship and completion gates belong to later consumers.
    """
    geometry_reasons: set[str] = set()
    adoption_reasons: set[str] = set()
    elevation_reasons: set[str] = set()
    proofs: set[tuple[str, str]] = set()
    partitions: dict[str, set[str]] = {}
    computation_partitions: dict[str, set[str]] = {}
    compatibility_reasons: set[str] = set()
    matches = tuple(c for c in contexts or () if c.root_key == root_key)
    context = matches[0] if len(matches) == 1 else _CornerBraceOperationScope(root_key)
    if len(matches) == 1 and context.constituents:
        return _assess_assembly_scope(root_key, source_handles, leaves, context)
    if len(matches) != 1:
        geometry_reasons.add("missing_operation_context")
    if not context.complete:
        adoption_reasons.add("missing_operation_context")
    if len(matches) > 1:
        geometry_reasons.add("metadata_conflict")
    if tuple(sorted(set(source_handles))) != context.source_handles or not source_handles:
        geometry_reasons.add("source_activity_unproved")
    if not root_key.startswith("corner_brace:"):
        geometry_reasons.add("root_or_usage_unproved")
    if not context.elevation_owner:
        elevation_reasons.add("elevation_owner_unproved")
    if context.elevation_status != "active":
        elevation_reasons.add("elevation_status_unproved")
    if context.activity == "excluded":
        adoption_reasons.add("excluded_source_owner")
    elif context.activity != "active" or not context.activity_owner:
        adoption_reasons.add("source_activity_unproved")
    if context.authority == "protected" or context.protected_references or context.target_owners:
        adoption_reasons.add("protected_authority")
    elif context.authority != "auto-only":
        adoption_reasons.add("authority_unknown")
    # Producer conflicts/nonunique partitions are not silently downgraded to
    # protection markers. Until their source boundary is proved, do not union.
    geometry_reasons.update(context.issues)
    if 'partition_nonunique' in geometry_reasons and _saved_constituent_owner_valid(context):
        # A full-source reference spans real constituents. Its actual unique
        # record proves their source boundary, not permission to adopt it.
        geometry_reasons.remove('partition_nonunique')
        adoption_reasons.add('protected_assembly_reference')
    context_proofs = dict(context.proofs)
    if len(context_proofs) != len(context.proofs):
        geometry_reasons.add("metadata_conflict")
    for key, reason, bucket in (("context", "missing_operation_context", geometry_reasons),
                        ("elevation", "elevation_owner_unproved", elevation_reasons),
                        ("activity", "source_activity_unproved", adoption_reasons),
                        ("authority", "authority_unknown", adoption_reasons),
                        ("target", "authority_unknown", adoption_reasons)):
        if not context_proofs.get(key):
            bucket.add(reason)
    proofs.update(context.proofs)
    if not leaves:
        geometry_reasons.add("leaf_path_unproved")
    if _mixes_visible_and_layer_off(leaves):
        geometry_reasons.add("visibility_unresolved")
    for leaf in leaves:
        if leaf is None:
            geometry_reasons.add("leaf_path_unproved")
            continue
        geometry_reasons.update(leaf.issues)
        if (leaf.root_key != root_key or not leaf.effective_layer or leaf.usage != "corner_brace"
                or leaf.role != "corner_brace"):
            geometry_reasons.add("root_or_usage_unproved")
        if (not leaf.leaf_handle or not leaf.instance_path or not all(leaf.instance_path)
                or leaf.instance_path[0] not in source_handles or leaf.instance_path[-1] != leaf.leaf_handle):
            geometry_reasons.add("leaf_path_unproved")
        if not _resolved_scope_style(leaf):
            geometry_reasons.add("style_unresolved")
        # Preserve the pre-cutover product route until the explicit A/B gates.
        # This compatibility flag is not a source-geometry failure.
        if dict(leaf.style).get('pattern') != '()':
            compatibility_reasons.add('style_unresolved')
        if leaf.visible is not True and not _hidden_only_by_layer_off(leaf):
            geometry_reasons.add("visibility_unresolved")
        if (len(leaf.transform) != 16 or not leaf.world_z
                or not all(isinstance(v, (int, float)) and math.isfinite(v) for v in (*leaf.transform, *leaf.world_z))
                or len(set(leaf.world_z)) != 1):
            geometry_reasons.add("transform_or_z_unproved")
        leaf_proofs = dict(leaf.proofs)
        if len(leaf_proofs) != len(leaf.proofs):
            geometry_reasons.add("metadata_conflict")
        for key, reason in (("root", "root_or_usage_unproved"), ("leaf", "leaf_path_unproved"),
                            ("layer", "root_or_usage_unproved"), ("usage", "root_or_usage_unproved"),
                            ("style", "style_unresolved"), ("visibility", "visibility_unresolved"),
                            ("transform", "transform_or_z_unproved"), ("world_z", "transform_or_z_unproved")):
            if not leaf_proofs.get(key):
                geometry_reasons.add(reason)
        proofs.update(leaf.proofs)
        # Only the proof projection is ordered, never the actual geometry/groups.
        # Signed zeros are one plane; raw world_z bits remain on the leaf record.
        z = leaf.world_z[0] if leaf.world_z else None
        z = 0.0 if z == 0.0 else z
        key = repr((leaf.root_key, leaf.effective_layer, leaf.usage, leaf.role,
                    tuple(sorted(leaf.style)), leaf.visible, z, context.elevation_owner,
                    context.elevation_status, context.activity_owner, context.activity,
                    context.authority, context.target_owners))
        partitions.setdefault(key, set()).add("/".join(leaf.instance_path))
        computation_key = repr((leaf.root_key, leaf.effective_layer, leaf.usage, leaf.role,
                    leaf.visible, z, context.elevation_owner, context.elevation_status,
                    context.activity_owner, context.activity, context.authority, context.target_owners))
        computation_partitions.setdefault(computation_key, set()).add('/'.join(leaf.instance_path))
    if len(partitions) > 1:
        compatibility_reasons.add('distinct_scope_partitions')
    if len(computation_partitions) > 1:
        geometry_reasons.add("distinct_scope_partitions")
    reasons = geometry_reasons | adoption_reasons | elevation_reasons | compatibility_reasons
    return _CornerBraceScopeDecision(
        root_key=root_key, proved=not reasons, reasons=tuple(sorted(reasons)),
        partitions=tuple((key, tuple(sorted(refs))) for key, refs in sorted(partitions.items())),
        proofs=tuple(sorted(proofs)),
        geometry_reasons=tuple(sorted(geometry_reasons)),
        adoption_reasons=tuple(sorted(adoption_reasons)),
        elevation_reasons=tuple(sorted(elevation_reasons)),
        computation_partitions=tuple((key, tuple(sorted(refs)))
                                    for key, refs in sorted(computation_partitions.items())),
    )


def _source_membership_valid(root_key, source_handles, leaves, context) -> bool:
    """Every original leaf retains exactly one actual constituent/root."""
    if context is None or context.root_key != root_key or context.source_handles != source_handles:
        return False
    members = context.constituents or (context,)
    by_root = {member.root_key: member for member in members}
    if (len(by_root) != len(members) or any(member.constituents for member in members)
            or sorted(h for member in members for h in member.source_handles) != list(source_handles)):
        return False
    if context.constituents and root_key != '+'.join(sorted(by_root)):
        return False
    return (bool(leaves) and set(leaf.root_key for leaf in leaves if leaf is not None) == set(by_root)
            and all(leaf is not None and leaf.root_key in by_root and leaf.instance_path
                    and leaf.instance_path[0] in by_root[leaf.root_key].source_handles for leaf in leaves))


def _saved_constituent_owner_valid(context) -> bool:
    basis = dict(context.assembly_basis)
    boundary = basis.get('source_boundary', '')
    handles = boundary.removeprefix('corner_brace:').split('|')
    return (not context.constituents and len(basis) == 2 and len(handles) > 1
            and boundary.startswith('corner_brace:') and bool(dict(context.proofs).get('assembly'))
            and basis.get('preserved_owner') == context.elevation_owner
            and context.activity_owner == boundary and set(context.source_handles) <= set(handles))


def _assembly_adoption_boundary(context):
    """Actual manual targets are boundaries; saved bookkeeping is not one.

    All original references remain on the scope/adoption assessment. Only the
    known producer kinds below are excluded from this geometric comparison;
    unknown kinds or unattributed target references stay conservative.
    """
    bookkeeping = {'elevation_record', 'preserved_subject', 'elevation_binding', 'elevation_owner',
                   'confirmation', 'saved_reference', 'supplied_elevation_record',
                   'supplied_preserved_subject', 'supplied_binding'}
    refs = tuple(sorted((kind, reference) for kind, reference in context.protected_references
                        if kind not in bookkeeping))
    known = {reference for _, reference in context.protected_references}
    unclassified = tuple(sorted(set(context.target_owners) - known))
    return context.activity, context.authority, refs, unclassified


_OWN_SOURCE_INTENT_KINDS = frozenset({
    'manual_or_pending', 'excluded', 'pending_exclusion', 'repair_reference', 'saved_repair_reference',
})


def _physical_source_scope_identity(raw, context, source_fingerprint: str) -> tuple[str, str, str]:
    """Stable physical-source content, separately from live adoption checks.

    An elevation/confirmation record may name this very physical target. Its
    saved key/status/protected marker is not new source geometry and must not
    recursively become part of the next key. Actual source membership and
    foreign manual targets remain boundaries; finite rails are in the target.
    """
    from .source_protection import project_source_protection
    if not source_fingerprint or not _source_membership_valid(context.root_key,
            context.source_handles, tuple(r.leaf for r in raw), context):
        raise ValueError('Physical scope requires complete actual source membership')
    members = context.constituents or (context,)
    owners, targets = [], []
    for member in members:
        owner = (member.root_key,)
        if member.elevation_owner:
            decoded = project_source_protection(identities=(member.elevation_owner,))
            if decoded.unresolved or not decoded.source_identities:
                raise ValueError('Physical scope cannot decode its actual source owner')
            # An actual full-assembly elevation record refers to these same
            # constituents; it is not a new source owner for every leaf.
            if (set(decoded.handles) != set(member.source_handles)
                    and not (context.constituents and set(decoded.handles) == set(context.source_handles))):
                owner = tuple(sorted(decoded.source_identities))
        owners.append((member.root_key, member.source_handles, owner))
        _, _, refs, unclassified = _assembly_adoption_boundary(member)
        # Own-source intent (including material-only) protects adoption. It is
        # not a different physical target; body choice is in the finite rails.
        # A live or saved CornerBrace repair that names this very root as its
        # subject/template reference likewise only protects it: otherwise saving
        # a repair would re-key the referenced root and orphan its elevation and
        # design assignment on Resume. A reference naming another root stays a
        # boundary.
        refs = tuple((kind, value) for kind, value in refs
                     if not (kind in _OWN_SOURCE_INTENT_KINDS and value == member.root_key))
        targets.append((member.root_key, refs, unclassified))
    leaves = tuple(sorted({(r.leaf.root_key, r.leaf.effective_layer, r.leaf.usage,
        r.leaf.role, r.leaf.visible, tuple(0. if z == 0. else z for z in r.leaf.world_z)) for r in raw}))
    return (source_fingerprint, repr(('corner-brace-source-v1', tuple(sorted(owners)), leaves)),
            repr(('corner-brace-target-boundaries-v1', tuple(sorted(targets)))))


def _scope_mapping_authority_known(context) -> bool:
    """Geometry proof never substitutes for current source/authority evidence."""
    if context is None or not context.complete:
        return False
    return all(member.complete and member.authority in {'auto-only', 'protected'}
        and member.activity in {'active', 'excluded'}
        and (member.authority != 'protected' or bool(member.protected_references))
        and len(dict(member.proofs)) == len(member.proofs)
        and all(dict(member.proofs).get(key) for key in ('context', 'activity', 'authority', 'target'))
        for member in (context.constituents or (context,)))


def _assess_assembly_scope(root_key, source_handles, leaves, context):
    """Assess explicit source membership; never manufacture a joined owner."""
    geometry = set(context.issues)
    adoption, elevation, proofs = set(), set(), set(context.proofs)
    basis = dict(context.assembly_basis)
    if (not _source_membership_valid(root_key, source_handles, leaves, context)
            or len(basis) != len(context.assembly_basis)
            or not basis.get('grouping') or not basis.get('boundary') or not context.complete):
        geometry.add('aggregate_scope_unproved')
    decisions = []
    for member in context.constituents:
        decision = _assess_corner_brace_scope(member.root_key, member.source_handles,
            tuple(leaf for leaf in leaves if leaf is not None and leaf.root_key == member.root_key), (member,))
        decisions.append(decision)
        geometry.update(decision.geometry_reasons or ())
        adoption.update(decision.adoption_reasons or ())
        elevation.update(decision.elevation_reasons or ())
        proofs.update(decision.proofs)
    # Shared calculation scope is proved by the existing source assembly, not
    # by equality of elevations or two unknown owners. True target boundaries
    # and active/excluded/unknown facts cannot be absorbed by that proof.
    boundaries = {_assembly_adoption_boundary(member) for member in context.constituents}
    if len(boundaries) != 1 or any(member.authority not in {'auto-only', 'protected'}
                                  or member.activity not in {'active', 'excluded'}
                                  for member in context.constituents):
        geometry.add('distinct_scope_partitions')
    partitions, computation_partitions = {}, {}
    for leaf in leaves:
        if leaf is None:
            continue
        z = leaf.world_z[0] if leaf.world_z else None
        z = 0.0 if z == 0.0 else z
        key = repr(('existing-assembly-v1', root_key, leaf.effective_layer, leaf.usage,
                    leaf.role, tuple(sorted(leaf.style)), leaf.visible, z,
                    context.assembly_basis, tuple(sorted(boundaries))))
        partitions.setdefault(key, set()).add('/'.join(leaf.instance_path))
        computation_key = repr(('existing-assembly-v1', root_key, leaf.effective_layer,
                    leaf.usage, leaf.role, leaf.visible, z, context.assembly_basis,
                    tuple(sorted(boundaries))))
        computation_partitions.setdefault(computation_key, set()).add('/'.join(leaf.instance_path))
    if len(computation_partitions) != 1:
        geometry.add('distinct_scope_partitions')
    if _mixes_visible_and_layer_off(leaves):
        geometry.add('visibility_unresolved')
    reasons = geometry | adoption | elevation
    for decision in decisions:
        reasons.update(decision.reasons)
    if len(partitions) != 1:
        reasons.add('distinct_scope_partitions')
    return _CornerBraceScopeDecision(root_key, not reasons, tuple(sorted(reasons)),
        tuple((key, tuple(sorted(refs))) for key, refs in sorted(partitions.items())),
        tuple(sorted(proofs)), tuple(sorted(geometry)), tuple(sorted(adoption)), tuple(sorted(elevation)),
        tuple((key, tuple(sorted(refs))) for key, refs in sorted(computation_partitions.items())))


@dataclass(frozen=True)
class _CornerBraceTolerantScopeProof:
    """Candidate facts: deliberately not an exact ScopeDecision or bundle.

    The original decision remains unchanged. The token borrows the existing
    ReplayOperation; neither this proof nor its token belongs in persistence.
    """
    operation: object
    source_fingerprint: str
    original: _CornerBraceScopeDecision
    context: _CornerBraceOperationScope
    common_styles: tuple[tuple[tuple[str, str | float | int], ...], ...]
    # (representative index, all original raw indices). Independent supports
    # remain eligible even when the drawing-style intersection is empty.
    groups: tuple[tuple[int, tuple[int, ...]], ...]

    def __post_init__(self) -> None:
        def immutable(value):
            if type(value) is tuple:
                return all(immutable(v) for v in value)
            return type(value) in (str, int, float, bool, type(None))
        if (type(self.operation) is not object or type(self.source_fingerprint) is not str
                or type(self.original) is not _CornerBraceScopeDecision
                or type(self.context) is not _CornerBraceOperationScope
                or type(self.common_styles) is not tuple or not immutable(self.common_styles)
                or type(self.groups) is not tuple or not immutable(self.groups)):
            raise TypeError('Candidate proof requires immutable operation-local facts')

    def valid_for(self, owner: object) -> bool:
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        return (isinstance(owner, _CornerBraceReplayOperation) and owner.active
                and self.operation is owner.token and bool(self.source_fingerprint)
                and self.source_fingerprint == owner.source_fingerprint)


def _produce_tolerant_corner_brace_scope(
    group, contexts: tuple[_CornerBraceOperationScope, ...] | None, *, owner, epsilon_mm,
):
    """Read all actual Importer rows and prove each finite support separately.

    Introduced without activation at Gate 1. Gate 2's separate typed adapter
    verifies these facts before use; this producer never edits the original
    decision or creates joined ownership.
    """
    from .corner_brace_replay_trace import _CornerBraceReplayOperation
    from .corner_brace_visible_support import (
        _RawFragment, _finite_input, _project_tolerant_supports,
    )
    from .recognition import _corner_brace_source_rows
    from .geometry import _length
    if (not isinstance(owner, _CornerBraceReplayOperation) or not owner.active
            or not owner.source_fingerprint):
        return None, None, ('missing_active_operation',)
    if group.role != 'corner_brace':
        return None, None, ('root_or_usage_unproved',)
    # Reject before segments()/source_rows can silently drop zero/invalid edges.
    for primitive in group.primitives:
        lines = list(zip(primitive.points, primitive.points[1:]))
        if primitive.closed and len(primitive.points) > 2:
            lines.append((primitive.points[-1], primitive.points[0]))
        if not lines or any(not _finite_input(line) or _length(*line) <= 1e-9 for line in lines):
            return None, None, ('unsupported_finite_input',)
    raw = tuple(_RawFragment(s.id, s.source_handle, tuple(tuple(p) for p in line),
                            primitive.entity_type, (pi, si), primitive.scope_evidence)
                for s, pi, si, primitive, line in _corner_brace_source_rows(group))
    matches = tuple(c for c in contexts or () if c.root_key == group.key)
    context = matches[0] if len(matches) == 1 else None
    if (tuple(sorted(group.handles)) != tuple(sorted({r.source_handle for r in raw}))
            or not _source_membership_valid(group.key, tuple(sorted(group.handles)),
                                            tuple(r.leaf for r in raw), context)):
        return None, None, ('source_mapping_incomplete',)
    projection, reasons = _project_tolerant_supports(
        raw, (context,), operation_key='gate-1-candidate', epsilon_mm=epsilon_mm)
    if projection is None:
        return None, None, reasons
    groups, common = _tolerant_scope_styles(projection)
    proof = _CornerBraceTolerantScopeProof(
        owner.token, owner.source_fingerprint, projection.original_decision,
        projection.context, common, groups)
    return proof, projection, ()


def _tolerant_scope_styles(projection):
    """Complete group membership and style intersection as facts, not a gate."""
    groups = tuple((index, tuple(p.raw_index for p in projection.raw_projections
                                 if p.representative_index == index))
                   for index in projection.representative_indices)
    common = None
    for _, indices in groups:
        styles = {tuple(sorted(projection.raw[i].leaf.style)) for i in indices}
        common = styles if common is None else common & styles
    return groups, tuple(sorted(common or (), key=repr))


def _tolerant_normalization_reasons(decision, context):
    """Require actual common normalization scope, not formal/adoption success.

    Known protected/excluded/review-only facts can describe one source scope.
    Unknown facts cannot be made equal by a shared None or a geometry match.
    """
    reasons = set(decision.geometry_reasons or ())
    if decision.geometry_reasons is None or context is None:
        reasons.add('missing_operation_context')
        return tuple(sorted(reasons))
    if context.constituents:
        # Constituent checks retain real source owners. Assembly proof only
        # permits common computation, never supplies a scalar member elevation.
        for member in context.constituents:
            if not member.complete or member.authority not in {'auto-only', 'protected'}:
                reasons.add('authority_unknown')
            if member.activity not in {'active', 'excluded'} or not member.activity_owner:
                reasons.add('source_activity_unproved')
            if not member.elevation_owner:
                reasons.add('elevation_owner_unproved')
            if member.elevation_status not in {'active', 'requires_review', 'dormant'}:
                reasons.add('elevation_status_unproved')
        boundaries = {_assembly_adoption_boundary(member) for member in context.constituents}
        if len(boundaries) != 1 or not context.assembly_basis:
            reasons.add('distinct_scope_partitions')
        return tuple(sorted(reasons))
    if not context.complete:
        reasons.add('missing_operation_context')
    if not context.elevation_owner:
        reasons.add('elevation_owner_unproved')
    if context.elevation_status not in {'active', 'requires_review', 'dormant'}:
        reasons.add('elevation_status_unproved')
    if not context.activity_owner or context.activity not in {'active', 'excluded'}:
        reasons.add('source_activity_unproved')
    if (context.authority not in {'auto-only', 'protected'}
            or (context.authority == 'protected' and not context.protected_references)
            or (context.authority == 'auto-only' and
                (context.protected_references or context.target_owners))):
        reasons.add('authority_unknown')
    proofs = dict(context.proofs)
    for key, reason in (('context', 'missing_operation_context'),
                        ('elevation', 'elevation_owner_unproved'),
                        ('activity', 'source_activity_unproved'),
                        ('authority', 'authority_unknown'), ('target', 'authority_unknown')):
        if not proofs.get(key):
            reasons.add(reason)
    return tuple(sorted(reasons))
