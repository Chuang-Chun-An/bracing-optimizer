"""Private projection of actual direct Importer inputs, not Workflow facts."""
from .corner_brace_scope import _CornerBraceOperationScope
from .source_exclusion import canonical_source_identity


def _standalone_corner_scopes(roots, elevation_context, exclusions, protection, fingerprint):
    """Freeze a new Importer-owned operation without inventing saved intent.

    No Workflow is read or constructed. Omitted inputs are the direct entry's
    own defaults, not proof about another Review. Supplied unknown/protected
    references remain unknown/protected and cannot authorize manual adoption.
    """
    output = []
    for handle in roots:
        identity = canonical_source_identity('corner_brace', (handle,))
        bound = tuple(owner for source, owner in elevation_context.source_bindings if source == identity)
        owner = bound[0] if len(set(bound)) == 1 else identity
        records = tuple(record for record in elevation_context.records if record.identity == owner)
        if not records and not bound:
            assembly = elevation_context.assembly_owner('corner_brace', (handle,))
            records = tuple(record for record in elevation_context.records
                            if record.role == 'corner_brace' and record.source_identity == assembly)
        issues = set()
        elevation_owner, status, elevation_proof = None, 'unknown', ''
        values = tuple(value for source, value in elevation_context.initial_source_values if source == identity)
        if (len(set(bound)) > 1 or len(records) > 1 or len(set(values)) > 1
                or any(type(value) is not int for value in values)):
            issues.add('metadata_conflict')
        elif records:
            record = records[0]
            elevation_owner, status = record.identity, record.status
            elevation_proof = f'Importer supplied ElevationContext.record:{record.identity}:{record.status}'
        elif values:
            elevation_owner, status = identity, 'active'
            elevation_proof = f'Importer supplied initial_source_values:{identity}={values[0]}'
        elif elevation_context.fresh:
            elevation_owner, status = identity, 'active'
            elevation_proof = f'Importer explicit ElevationContext.fresh default:{identity}'
        if identity in elevation_context.unavailable_subjects:
            status = 'unknown'
        activity_owner = records[0].source_identity if len(records) == 1 else identity
        excluded = tuple(source.identity for source in exclusions if source.role == 'corner_brace'
                         and handle in source.source_handles)
        references = {('excluded', source) for source in excluded}
        references.update(('supplied_elevation_record', record.identity) for record in records)
        references.update(('supplied_preserved_subject', source) for source in elevation_context.preserved_subjects
                          if source.startswith('corner_brace:') and handle in source.partition(':')[2].split('|'))
        references.update(('supplied_binding', source + ' -> ' + target)
                          for source, target in elevation_context.source_bindings if source == identity)
        if protection is not None and handle in protection.handles:
            references.add(('supplied_source_protection', identity))
        unknown = protection is not None and protection.unresolved
        authority = 'protected' if references else 'unknown' if unknown else 'auto-only'
        basis = ()
        assembly_proof = ()
        if len(records) == 1 and '|' in records[0].source_identity:
            basis = (('preserved_owner', records[0].identity), ('source_boundary', records[0].source_identity))
            assembly_proof = (('assembly', 'Importer supplied exact full-source ElevationContext.record'),)
        output.append(_CornerBraceOperationScope(identity, (handle,), elevation_owner, status,
            activity_owner, 'excluded' if excluded else 'active', authority,
            tuple(sorted({reference for _, reference in references})),
            (('context', 'Importer standalone document/caller inputs:' + fingerprint),
             ('elevation', elevation_proof),
             ('activity', 'Importer normalized exclusions and actual source owner'),
             ('authority', 'Importer supplied protection/elevation/exclusion snapshot' if not unknown else ''),
             ('target', 'Importer supplied references; no saved Workflow decisions consumed' if not unknown else ''))
            + assembly_proof,
            tuple(sorted(references)), not unknown, tuple(sorted(issues)), assembly_basis=basis))
    return tuple(output)
