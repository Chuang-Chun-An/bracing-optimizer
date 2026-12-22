"""Disposable Review-to-Application facts for pair assessment, never Project rows ownership."""
from __future__ import annotations

from dataclasses import replace
from typing import Mapping, Any

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.domain.member_design import MemberDesignSettings
from .elevation_context import ElevationContext
from .member_elevations import MemberElevations
from .models import DXFImportResult


def project_pair_design(result: DXFImportResult, review_state: Mapping[str, Any] | None) -> DXFImportResult:
    """Use the established Review resolvers on a disposable source projection."""
    if not review_state or 'support_design_settings' not in review_state:
        return result
    from .design_zones import review_design_from_data
    design = review_design_from_data(review_state['support_design_settings'])
    if not isinstance(design.settings, MemberDesignSettings):
        # Legacy v1 settings only own Strut material; Waler keeps its own spec.
        from bracing_optimizer.domain.support_design import resolve_design
        from .source_exclusion import canonical_source_identity
        assignments = dict(design.assignments)
        zones = {zone.id: zone for zone in design.settings.zones}
        struts = []
        for member in result.struts:
            zone = zones.get(assignments.get(canonical_source_identity('strut', member.source_handles)))
            resolved = resolve_design(design.settings, zone.name if zone else '')
            struts.append(replace(member, material_spec=resolved.material_spec))
        return replace(result, struts=tuple(struts))
    from .member_design_projection import review_design_elevations, review_design_materials
    state = MemberElevations(review_state.get('center_elevations'))
    if 'center_elevations' not in review_state and result.elevation_context is not None:
        state.records = {record.identity: record for record in result.elevation_context.records}
        state.source_bindings = dict(result.elevation_context.source_bindings)
    state = review_design_elevations(state, result, design.settings)
    context = replace(result.elevation_context or ElevationContext(), records=tuple(state.records.values()),
                      source_bindings=tuple(state.source_bindings.items()), fresh=False,
                      initial_source_values=(), session_values=tuple(state.session_values.items()))
    return review_design_materials(replace(result, elevation_context=context), design.settings)


def pair_engineering_data(result: DXFImportResult, ids: tuple[str, str],
                          review_state: Mapping[str, Any] | None = None) -> ProjectDataModel:
    """Project exact current references and the existing auxiliary provenance port.

    Private assessment groups use member IDs only inside this disposable model.
    No formal group allocation, Project mutation or Workflow serialization occurs.
    """
    rows = {
        'walers': [{**member.to_project_row(), 'SharedLayoutGroup':
                    'pair-assessment' if member.id in ids else ''} for member in result.walers],
        'struts': [member.to_project_row() for member in result.struts],
        'braces': [member.to_project_row() for member in result.braces],
    }
    data = ProjectDataModel(**rows)
    if result.elevation_context is not None:
        for role, table in (('waler', 'walers'), ('strut', 'struts'), ('brace', 'braces')):
            for member in getattr(result, table):
                reading = result.elevation_context.reading(role, member)
                if reading.is_set and type(reading.value_mm) is int:
                    data.member_elevations[table][member.id] = reading.value_mm
    if result.corner_braces or result.beams:
        from .constraint_sources import project_constraint_sources
        from .member_elevations import elevation_identity
        state = MemberElevations((review_state or {}).get('center_elevations'))
        if result.elevation_context is not None:
            state.records = {record.identity: record for record in result.elevation_context.records}
            state.source_bindings = dict(result.elevation_context.source_bindings)
        state.reconcile(result)
        # Existing port accepts a complete mapping, including auxiliary identity.
        mapping = {role: {member.id: member.id for member in getattr(result, table)}
                   for role, table in (('waler', 'walers'), ('strut', 'struts'), ('brace', 'braces'))}
        auxiliary_ids = {key: key for role, table in (('corner_brace', 'corner_braces'), ('beam', 'beams'))
                         for member in getattr(result, table) if (key := elevation_identity(role, member)) is not None}
        raw = project_constraint_sources(result, {'center_elevations': state.to_data()}, mapping, rows,
                                         auxiliary_ids=auxiliary_ids)
        from bracing_optimizer.application.engineering_constraints import validate_constraint_sources
        data.engineering_constraint_sources = validate_constraint_sources(raw, rows)
    return data
