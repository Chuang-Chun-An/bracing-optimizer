"""Private adapter for Importer's existing finite LINE assemblies only.

The calculation key is not an elevation owner. Original scopes and leaves are
retained; this module does not group geometry or authorize a formal relation.
"""
from .corner_brace_scope import (
    _CornerBraceOperationScope, _assess_corner_brace_scope, _saved_constituent_owner_valid,
)
from .source_exclusion import canonical_source_identity


def _corner_brace_assembly_context(group, contexts, elevation_context, *, assembled_groups):
    """Project actual first-source assembly evidence; refuse guessed owners."""
    members = tuple(group.constituent_groups)
    if not members or group.role != 'corner_brace' or elevation_context is None:
        return None, ('aggregate_scope_unproved',)
    if (any(member.constituent_groups or member.root_entity_type != 'LINE'
            or len(member.primitives) != 1 for member in members)
            or group.key != '+'.join(sorted(member.key for member in members))
            or sorted(h for member in members for h in member.handles) != sorted(group.handles)
            or sorted(id(p) for member in members for p in member.primitives)
               != sorted(id(p) for p in group.primitives)):
        return None, ('source_mapping_incomplete',)
    actual = []
    for member in members:
        matches = tuple(c for c in contexts or () if c.root_key == member.key)
        if len(matches) != 1 or matches[0].source_handles != tuple(sorted(member.handles)):
            return None, ('missing_operation_context',)
        scope = matches[0]
        decision = _assess_corner_brace_scope(member.key, scope.source_handles,
            tuple(p.scope_evidence for p in member.primitives), (scope,))
        if not decision.geometry_proved:
            return None, decision.geometry_reasons
        actual.append(scope)
    handles = tuple(sorted(group.handles))
    sources = tuple(canonical_source_identity('corner_brace', tuple(sorted(member.handles))) for member in members)
    # A record/independent preserved subject is never treated as a fresh raw
    # constituent even if every numeric value happens to be zero.
    overlapping = tuple(record for record in elevation_context.records
        if record.role == 'corner_brace' and set(handles).intersection(
            record.source_identity.removeprefix('corner_brace:').split('|')))
    saved = None
    saved_set = None
    if overlapping:
        full_source = canonical_source_identity('corner_brace', handles)
        # One saved record names its own identity as owner. Several records of
        # exactly this full source (formal and catalogue Body) stating the same
        # value and status are owned by the source itself; nothing is picked.
        # Records that disagree would need a choice and stay unproved.
        if len(overlapping) == 1:
            owner = overlapping[0].identity
        elif len({(record.status, record.value_mm) for record in overlapping}) == 1:
            owner = full_source
        else:
            owner = None
        if (owner is None or any(record.source_identity != full_source for record in overlapping)
                or any(source in elevation_context.preserved_subjects for source in sources)
                or any(not _saved_constituent_owner_valid(member)
                       or member.elevation_owner != owner for member in actual)):
            return None, ('existing_assembly_owner_unproved',)
        if len(overlapping) == 1:
            saved = overlapping[0]
        else:
            saved_set = (full_source, len(overlapping), overlapping[0].status)
    elif any(source in elevation_context.preserved_subjects for source in sources):
        return None, ('existing_assembly_owner_unproved',)
    initial = dict(elevation_context.initial_source_values)
    values = tuple(initial.get(source) for source in sources)
    if saved is not None:
        boundary = repr(('ElevationContext.record', saved.identity, saved.source_identity, saved.status))
    elif saved_set is not None:
        boundary = repr(('ElevationContext.records', *saved_set))
    elif elevation_context.fresh:
        boundary = 'ElevationContext.fresh explicit first-source preparation'
    elif (elevation_context.prepare_unassigned_sources and all(type(v) is int for v in values)
          and len(set(values)) == 1):
        boundary = repr(('ElevationContext.initial_source_values', tuple(zip(sources, values))))
    else:
        return None, ('initial_assembly_boundary_unproved',)
    # Independently reproduce exactly the existing assembly from the original
    # constituent objects. A forged joined key/contact list is not a proof.
    matches = tuple(candidate for candidate in assembled_groups if candidate.key == group.key
                    and candidate.constituent_groups
                    and sorted(id(p) for p in candidate.primitives) == sorted(id(p) for p in group.primitives))
    # A candidate/admission stop does not erase the actual source assembly.
    # The full core must retain its raw counterevidence, even for zero Body.
    if len(matches) != 1:
        return None, ('assembly_grouping_membership_unproved',)
    basis = (('grouping', 'DXFImporter._merge_related_line_groups:original constituents'),
             ('boundary', boundary))
    scope = _CornerBraceOperationScope(group.key, handles,
        activity='active' if all(c.activity == 'active' for c in actual) else 'unknown',
        authority='auto-only' if all(c.authority == 'auto-only' for c in actual) else 'protected',
        proofs=(('context', repr((group.key, basis))),), complete=all(c.complete for c in actual),
        constituents=tuple(actual), assembly_basis=basis)
    return scope, ()
