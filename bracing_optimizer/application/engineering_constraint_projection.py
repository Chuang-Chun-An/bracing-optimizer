"""Rebuild only traceable auxiliary contributions from current Project facts."""

from __future__ import annotations

from collections import defaultdict
import copy
from dataclasses import dataclass, replace
import math
from typing import Any, Mapping, TYPE_CHECKING

from bracing_optimizer.domain.auxiliary_constraints import (
    AuxiliaryBeamContact, CornerAttachmentHost, beam_host_contacts, choose_corner_attachment,
    qualify_joist_pair_columns, unique_auxiliary_stations,
)
from bracing_optimizer.domain.member_elevation import MemberElevation, same_member_elevation
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from .engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, EngineeringConstraintSources,
    _equivalent, _positions, materialized_constraint, validate_constraint_sources,
)
from .member_elevations import project_member_elevation

if TYPE_CHECKING:
    from .project_data import ProjectDataModel


def _axis(row: Mapping[str, Any] | None):
    if row is None:
        return None
    try:
        values = tuple(float(row[field]) for field in ('StartX', 'StartY', 'EndX', 'EndY'))
    except (KeyError, ValueError, TypeError):
        return None
    if not all(math.isfinite(value) for value in values) or values[:2] == values[2:]:
        return None
    return values[:2], values[2:]


@dataclass(frozen=True)
class ConstraintProjection:
    state: EngineeringConstraintSources | None
    values: tuple[tuple[str, str, Any], ...] = ()
    qualified_beam_sources: frozenset[str] = frozenset()


def project_traced_constraints(data: ProjectDataModel) -> ConstraintProjection:
    state = data.engineering_constraint_sources
    if state is None:
        return ConstraintProjection(None)
    data.validate_engineering_constraint_sources()
    if isinstance(data.support_design_settings, MemberDesignSettings):
        data.validate_auxiliary_design_members()
        if state.format_version != 2:
            raise ValueError('新設定需要可追溯的輔助構件身分來源。')
        state = replace(state, sources=tuple(replace(source, elevation_mm=resolve_member_design(
            data.support_design_settings, source.role, source.member_id).elevation_mm) for source in state.sources))
    hosts = {str(row.get('StrutID', '')).strip(): row for row in data.struts}
    walers = {str(row.get('WalerID', '')).strip(): row for row in data.walers}
    widths = {record.host_id: record.host_width_mm for record in state.fields}
    sources = {source.key: source for source in state.sources}
    contacts: dict[tuple[str, str], tuple[AuxiliaryBeamContact, ...]] = {}
    reasons: dict[tuple[str, str], str] = {}
    references = defaultdict(set)
    for record in state.fields:
        for contribution in record.contributions:
            if contribution.kind == 'dxf':
                references[contribution.source_key].add(record.host_id)

    def reason(source: AuxiliarySourceFact, host: str) -> str:
        if source.disabled_reason:
            return source.disabled_reason
        if source.elevation_mm is None:
            return '輔助構件中心高程尚未有效設定。'
        if _axis(hosts[host]) is None:
            return '支撐工程線尚未具備有效座標。'
        elevation = project_member_elevation(data, 'struts', host)
        if not elevation.is_set:
            return '支撐中心高程尚未有效設定。'
        if not same_member_elevation(MemberElevation(source.elevation_mm), elevation):
            return f'來源高程 {source.elevation_mm} mm 與支撐 {elevation.value_mm} mm 不同。'
        return ''

    assemblies = defaultdict(list)
    for source in state.sources:
        if source.role != 'beam':
            continue
        if source.kind == 'bim_pair':
            assemblies[source.assembly_key].append(source)
            candidate_hosts = source.qualification_host_ids
        else:
            candidate_hosts = references[source.key]
        for host in candidate_hosts:
            failure = reason(source, host)
            if source.kind == 'bim_single':
                failure = '單路 BIM 托梁不產生支撐 station。'
            if failure:
                reasons[host, source.key] = failure
                continue
            values, _overlap = beam_host_contacts(source.geometry, _axis(hosts[host]), kind=source.kind,
                host_width_mm=widths.get(host, 0.), policy=state.geometry_policy)
            contacts[host, source.key] = values
            if not values:
                reasons[host, source.key] = '來源與目前支撐沒有符合既有規則的有限接觸。'
    for group in assemblies.values():
        ordered = sorted(group, key=lambda source: source.axis_slot)
        complete = False
        diagnostic = ''
        face_options = defaultdict(set)
        for source in ordered:
            for host in source.qualification_host_ids:
                for contact in contacts.get((host, source.key), ()):
                    if contact.method == 'endpoint_face_contact':
                        face_options[source.key, contact.source_contact_point].add(host)
        if any(len(options) > 1 for options in face_options.values()):
            diagnostic = 'BIM 托梁同一端點對多支支撐的接觸面有歧義。'
        for host in ordered[0].qualification_host_ids:
            first, second = (contacts.get((host, source.key), ()) for source in ordered)
            if not first or not second:
                continue
            complete = True
            try:
                columns = unique_auxiliary_stations(_positions(hosts[host].get('ColumnPositions', '')),
                    tolerance_mm=state.geometry_policy.station_duplicate_tolerance_mm)
            except (ValueError, TypeError):
                columns = ()
            _column, failure = qualify_joist_pair_columns(first[0].station_mm, second[0].station_mm,
                                                         ((str(index), station) for index, station in enumerate(columns)))
            if failure:
                diagnostic = 'BIM 托梁配對間距或中間柱位置資格已失效。'
        if diagnostic or not complete:
            for source in ordered:
                for host in source.qualification_host_ids:
                    contacts.pop((host, source.key), None)
                    reasons[host, source.key] = diagnostic or 'BIM 托梁未形成兩個 slot 與同一支撐的完整配對。'

    corner_values = {}
    for source in state.sources:
        if source.role != 'corner_brace':
            continue
        for host in references[source.key]:
            failure = reason(source, host)
            if not failure and source.target_strut_id and source.target_strut_id != host:
                failure = '此來源仍指定原支撐，不能自動改選。'
            endpoints = []
            if not failure:
                row = hosts[host]
                for endpoint, field in (('from', 'FromWaler'), ('to', 'ToWaler')):
                    identifier = str(row.get(field, '') or '').strip()
                    waler = walers.get(identifier)
                    axis = _axis(waler)
                    if axis is None or source.target_waler_id and source.target_waler_id != identifier:
                        continue
                    if same_member_elevation(MemberElevation(source.elevation_mm), project_member_elevation(data, 'walers', identifier)):
                        endpoints.append((endpoint, identifier, axis))
            attachment = None if failure else choose_corner_attachment(source.geometry,
                (CornerAttachmentHost(host, _axis(hosts[host]), tuple(endpoints)),),
                tolerance_mm=state.geometry_policy.connection_tolerance_mm)
            if attachment is not None:
                field = f'{attachment.endpoint.title()}BraceToWaler{attachment.direction.title()}Len'
                corner_values[host, field, source.key] = attachment
            reasons[host, source.key] = failure or '來源未在目前指定圍令／支撐形成同高程且有效的幾何條件。'

    fields, updates = [], []
    for record in state.fields:
        contributions = []
        for contribution in record.contributions:
            if contribution.kind == 'manual':
                if len(record.contributions) == 1:
                    contribution = replace(contribution, manual_value=hosts[record.host_id][record.field])
                contributions.append(contribution)
                continue
            source = sources[contribution.source_key]
            if source.role == 'beam':
                values = tuple(contact.station_mm for contact in contacts.get((record.host_id, source.key), ()))
                score = None
            else:
                attachment = corner_values.get((record.host_id, record.field, source.key))
                values = (attachment.length_mm,) if attachment is not None else ()
                score = attachment.distance_error_mm if attachment is not None else None
            contributions.append(replace(contribution, values=values, score_mm=score,
                status='active' if values else 'inactive', reason='' if values else reasons.get(
                    (record.host_id, source.key), '此來源未形成此欄位的有效條件。')))
        projected = replace(record, contributions=tuple(contributions))
        value = materialized_constraint(projected, state.geometry_policy)
        current = hosts[record.host_id][record.field]
        if _equivalent(record.field, current, value):
            value = current
        projected = replace(projected, materialized=value)
        fields.append(projected)
        updates.append((record.host_id, record.field, value))
    projected_state = replace(state, fields=tuple(fields))
    geometry_rows = {table: [dict(row) for row in rows] for table, rows in data.geometry_rows().items()}
    projected_hosts = {str(row.get('StrutID', '')).strip(): row for row in geometry_rows['struts']}
    for host, field, value in updates:
        projected_hosts[host][field] = value
    validated = validate_constraint_sources(projected_state.to_data(), geometry_rows)
    qualified = set()
    for source in state.sources:
        if source.role != 'beam':
            continue
        if source.kind != 'bim_pair':
            qualified.add(source.key)
        elif any(all(contacts.get((host, peer.key)) for peer in assemblies[source.assembly_key])
                 for host in source.qualification_host_ids):
            qualified.add(source.key)
    return ConstraintProjection(validated, tuple(updates), frozenset(qualified))


def rebuild_traced_constraints(data: ProjectDataModel) -> bool:
    """Adopt one complete projection into an already staged Project aggregate."""
    projection = project_traced_constraints(data)
    if projection.state is None:
        return False
    rows = {str(row.get('StrutID', '')).strip(): row for row in data.struts}
    changed = projection.state != data.engineering_constraint_sources or any(
        rows[host][field] != value for host, field, value in projection.values)
    for host, field, value in projection.values:
        rows[host][field] = value
    data.engineering_constraint_sources = projection.state
    return changed


def stage_member_deletion(data: ProjectDataModel, table: str, index: int) -> ProjectDataModel:
    """Remove formal references and reproject surviving conditions before adoption."""
    from .member_elevations import ID_FIELDS
    if table not in ID_FIELDS:
        raise ValueError('此刪除流程僅接受正式工程構件。')
    staged = copy.deepcopy(data)
    row = staged.rows(table).pop(index)
    staged.delete_member_elevation(table, str(row.get(ID_FIELDS[table], '') or '').strip())
    rebuild_traced_constraints(staged)
    return staged
