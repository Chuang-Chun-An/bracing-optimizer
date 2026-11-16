"""DXF side of the explicit auxiliary-constraint provenance port."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import replace
from typing import Any, Mapping

from bracing_optimizer.application.engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, ConstraintFieldFact, EngineeringConstraintSources,
    CONSTRAINT_FIELDS, validate_constraint_sources,
)
from bracing_optimizer.domain.auxiliary_constraints import (
    CornerAttachmentHost, beam_host_contacts, choose_corner_attachment, unique_auxiliary_stations,
)
from bracing_optimizer.domain.member_elevation import same_member_elevation
from .geometry import _length
from .member_elevations import MemberElevations, elevation_identity
from .models import DXFImportResult, GeometryTolerances
from .source_exclusion import canonical_source_identity
from .waler_identity import waler_subject_identity


def project_import_omissions(result: DXFImportResult) -> tuple[tuple[str, str], ...]:
    """Use existing source/assembly identities; never fabricate a durable key."""
    incomplete_pairs = {member.joist_assembly_key for member in result.beams
                        if member.joist_assembly_key and elevation_identity('beam', member) is None}
    return tuple((role, member.id)
                 for role, collection in (('beam', result.beams), ('corner_brace', result.corner_braces))
                 for member in collection if elevation_identity(role, member) is None
                 or role == 'beam' and member.joist_assembly_key in incomplete_pairs)


def project_import_result(result: DXFImportResult) -> DXFImportResult:
    """Remove transient auxiliary effects from a disposable import projection.

    Crossings retain exact source ownership, including overlapping stations.
    Column decisions and formal members are already established Review facts;
    this projection must not re-run their association or infer source keys.
    """
    omitted = set(project_import_omissions(result))
    if not omitted:
        return result
    for role, collection in (('beam', result.beams), ('corner_brace', result.corner_braces)):
        for member in collection:
            if (role, member.id) in omitted and elevation_identity(role, member) is None:
                reading = result.elevation_context.reading(role, member) if result.elevation_context else None
                if reading is None or not reading.is_set or not reading.session_only:
                    raise ValueError(f'{member.id} 尚未明確設定當次有效高程，不能完成匯入。')
    beams = tuple(member for member in result.beams if ('beam', member.id) not in omitted)
    corners = tuple(member for member in result.corner_braces if ('corner_brace', member.id) not in omitted)
    struts = result.struts
    if len(beams) != len(result.beams):
        crossings = defaultdict(list)
        for member in beams:
            for crossing in member.crossings:
                crossings[crossing.strut_id].append((crossing.strut_station, member.id))
        struts = tuple(replace(member,
            beam_positions=unique_auxiliary_stations((station for station, _ in crossings[member.id]),
                tolerance_mm=result.auxiliary_geometry_policy.station_duplicate_tolerance_mm),
            associated_beams=tuple(dict.fromkeys(identifier for _, identifier in sorted(crossings[member.id]))),
        ) for member in struts)
    if len(corners) != len(result.corner_braces):
        from .candidate_points import attach_corner_braces_to_struts
        struts = attach_corner_braces_to_struts(struts, result.walers, corners,
            GeometryTolerances(connection_tolerance_mm=result.auxiliary_geometry_policy.connection_tolerance_mm),
            elevation_context=result.elevation_context)
    return replace(result, struts=struts, beams=beams, corner_braces=corners,
        beam_crossings=tuple(crossing for member in beams for crossing in member.crossings),
        component_associations=tuple(item for item in result.component_associations
                                     if (item.component_role, item.component_id) not in omitted),
        corner_brace_connections=tuple(item for item in result.corner_brace_connections
                                       if ('corner_brace', item.corner_brace_id) not in omitted))


def project_constraint_sources(
    result: DXFImportResult, review_state: Mapping[str, Any],
    id_mapping: Mapping[str, Mapping[str, str]], imported_rows: Mapping[str, list[dict[str, Any]]],
    *, auxiliary_ids: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Use this conversion's exact IDs and source entities, never scalar guesses."""
    elevations = MemberElevations(review_state.get('center_elevations'))
    elevations.reconcile(result, rebuilt=True)
    policy = result.auxiliary_geometry_policy
    sources, members = {}, {}
    assemblies = Counter(member.joist_assembly_key for member in result.beams if member.joist_assembly_key)
    for role, collection in (('beam', result.beams), ('corner_brace', result.corner_braces)):
        for member in collection:
            reading, key = elevations.reading(role, member.id), elevation_identity(role, member)
            if (key is None or reading.session_only or reading.requires_review or key in sources
                    or auxiliary_ids is None and not reading.is_set):
                raise ValueError(f'{member.id} 沒有唯一有效的來源高程，請先完成 Review 高程設定。')
            if auxiliary_ids is not None and key not in auxiliary_ids:
                raise ValueError(f'{member.id} 缺少同次轉換的輔助身分 mapping。')
            host, waler = '', ''
            provenance = getattr(member, 'repair_provenance', None)
            if provenance is not None:
                for target_role, target_identity in (('strut', provenance.target_strut_identity),
                                                     ('waler', provenance.target_waler_identity)):
                    matches = [candidate for candidate in getattr(result, 'struts' if target_role == 'strut' else 'walers')
                               if (waler_subject_identity(candidate) if target_role == 'waler'
                                   else canonical_source_identity(target_role, candidate.source_handles)) == target_identity]
                    if len(matches) != 1 or matches[0].id not in id_mapping.get(target_role, {}):
                        raise ValueError('人工角撐來源的正式對象無法唯一對應。')
                    if target_role == 'strut':
                        host = id_mapping[target_role][matches[0].id]
                    else:
                        waler = id_mapping[target_role][matches[0].id]
            assembly = getattr(member, 'joist_assembly_key', '')
            kind = ('bim_pair' if assemblies[assembly] == 2 else 'bim_single') if assembly else 'generic'
            if role == 'corner_brace':
                kind = 'corner'
            path = tuple(member.path or (member.start, member.end)) if role == 'beam' else (member.start, member.end)
            sources[key] = AuxiliarySourceFact(key, role, reading.value_mm, path, kind, assembly,
                getattr(member, 'joist_axis_slot', None), member.source_width, host, waler,
                member_id=auxiliary_ids[key] if auxiliary_ids is not None else '')
            members[key] = member

    if auxiliary_ids is not None and set(auxiliary_ids) != set(sources):
        raise ValueError('輔助身分 mapping 與本次可靠來源不一致。')
    imported = {str(row['StrutID']): row for row in imported_rows['struts']}
    walers = {member.id: member for member in result.walers}
    fields, reversals, hosts = {}, {}, {}
    for member in result.struts:
        identifier = id_mapping.get('strut', {}).get(member.id)
        if identifier is None or identifier not in imported:
            raise ValueError('限制來源缺少同次轉換的正式支撐 ID mapping。')
        row = imported[identifier]
        reverse = member.from_waler != member.to_waler and (
            row.get('FromWaler'), row.get('ToWaler')) == (
                id_mapping.get('waler', {}).get(member.to_waler), id_mapping.get('waler', {}).get(member.from_waler))
        reversals[member.id], hosts[member.id] = reverse, identifier
        for field in CONSTRAINT_FIELDS:
            fields[identifier, field] = ConstraintFieldFact('strut', identifier, field,
                row.get(field, '' if field == 'BeamPositions' else 0), (), member.source_width)

    def include(host_id: str, field: str, key: str, contribution: ConstraintContribution | None = None) -> None:
        record = fields[host_id, field]
        if any(item.source_key == key for item in record.contributions):
            return
        if contribution is None:
            contribution = ConstraintContribution('dxf', key, reason='此來源未形成同高程且符合幾何的此欄位條件。')
        fields[host_id, field] = replace(record, contributions=(*record.contributions, contribution))

    pair_sources = defaultdict(list)
    for key, source in sources.items():
        if source.kind == 'bim_pair':
            pair_sources[source.assembly_key].append(key)
    for key, source in sources.items():
        if source.role != 'beam' or source.kind == 'bim_single':
            continue  # Brace-only BIM singles never produce Strut stations.
        member = members[key]
        for host in result.struts:
            contacts, _ = beam_host_contacts(source.geometry, (host.start, host.end), kind=source.kind,
                                             host_width_mm=host.source_width, policy=policy)
            crossings = tuple(crossing for crossing in member.crossings if crossing.strut_id == host.id)
            if not contacts and not crossings:
                continue
            related = pair_sources[source.assembly_key] if source.kind == 'bim_pair' else (key,)
            for related_key in related:
                include(hosts[host.id], 'BeamPositions', related_key)
            if not crossings:
                continue
            values = tuple(_length(host.start, host.end) - crossing.strut_station if reversals[host.id]
                           else crossing.strut_station for crossing in crossings)
            contribution = ConstraintContribution('dxf', key, status='active',
                values=unique_auxiliary_stations(values, tolerance_mm=policy.station_duplicate_tolerance_mm))
            record = fields[hosts[host.id], 'BeamPositions']
            fields[hosts[host.id], 'BeamPositions'] = replace(record, contributions=tuple(
                contribution if item.source_key == key else item for item in record.contributions))

    for key, source in sources.items():
        if source.role != 'corner_brace':
            continue
        corner = members[key]
        options = []
        for host in result.struts:
            if source.target_strut_id and hosts[host.id] != source.target_strut_id:
                continue
            if not same_member_elevation(elevations.reading('corner_brace', corner.id), elevations.reading('strut', host.id)):
                continue
            endpoints = []
            for endpoint, waler_id in (('from', host.from_waler), ('to', host.to_waler)):
                waler = walers.get(waler_id)
                if waler is None or source.target_waler_id and id_mapping['waler'][waler.id] != source.target_waler_id:
                    continue
                if same_member_elevation(elevations.reading('corner_brace', corner.id), elevations.reading('waler', waler.id)):
                    endpoints.append((endpoint, waler_id, (waler.start, waler.end)))
            options.append(CornerAttachmentHost(host.id, (host.start, host.end), tuple(endpoints)))
        attachment = choose_corner_attachment(source.geometry, options, tolerance_mm=policy.connection_tolerance_mm)
        if attachment is None:
            continue
        host_id = hosts[attachment.host_id]
        for field in CONSTRAINT_FIELDS[1:]:
            include(host_id, field, key)
        endpoint = attachment.endpoint
        if reversals[attachment.host_id]:
            endpoint = 'to' if endpoint == 'from' else 'from'
        field = f'{endpoint.title()}BraceToWaler{attachment.direction.title()}Len'
        contribution = ConstraintContribution('dxf', key, status='active', values=(attachment.length_mm,),
                                               score_mm=attachment.distance_error_mm)
        record = fields[host_id, field]
        fields[host_id, field] = replace(record, contributions=tuple(
            contribution if item.source_key == key else item for item in record.contributions))
    referenced = {contribution.source_key for record in fields.values() for contribution in record.contributions}
    for source in tuple(sources.values()):
        if source.kind == 'bim_pair':
            source_hosts = tuple(record.host_id for record in fields.values() if record.field == 'BeamPositions'
                                 and any(contribution.source_key in pair_sources[source.assembly_key]
                                         for contribution in record.contributions))
            sources[source.key] = replace(source, qualification_host_ids=source_hosts)
    state = EngineeringConstraintSources(tuple(source for key, source in sources.items()
                                               if auxiliary_ids is not None or key in referenced),
                                          tuple(fields.values()), policy, 2 if auxiliary_ids is not None else 1)
    return validate_constraint_sources(state.to_data(), imported_rows).to_data()
