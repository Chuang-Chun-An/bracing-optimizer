"""Typed, optional provenance for materialized auxiliary Project conditions.

An absent block leaves legacy scalar fields alone. Decoding and saving check
stored references and summaries only; neither performs geometric revalidation.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass, replace
import json
import math
from typing import Any, Mapping, TYPE_CHECKING

from bracing_optimizer.domain.auxiliary_constraints import AuxiliaryGeometryPolicy, unique_auxiliary_stations
from bracing_optimizer.domain.member_elevation import validate_elevation_mm

if TYPE_CHECKING:
    from .project_data import ProjectDataModel


CORNER_FIELDS = ('FromBraceToWalerStartLen', 'FromBraceToWalerEndLen',
                 'ToBraceToWalerStartLen', 'ToBraceToWalerEndLen')
CONSTRAINT_FIELDS = ('BeamPositions', *CORNER_FIELDS)
Scalar = str | int | float


@dataclass(frozen=True)
class AuxiliarySourceFact:
    key: str
    role: str
    elevation_mm: int | None
    geometry: tuple[tuple[float, float], ...]
    kind: str = 'generic'
    assembly_key: str = ''
    axis_slot: int | None = None
    width_mm: float = 0.0
    target_strut_id: str = ''
    target_waler_id: str = ''
    disabled_reason: str = ''
    qualification_host_ids: tuple[str, ...] = ()
    member_id: str = ''


@dataclass(frozen=True)
class ConstraintContribution:
    kind: str
    source_key: str = ''
    manual_value: Scalar | None = None
    status: str = 'inactive'
    values: tuple[float, ...] = ()
    score_mm: float | None = None
    reason: str = ''


@dataclass(frozen=True)
class ConstraintFieldFact:
    host_role: str
    host_id: str
    field: str
    materialized: Scalar
    contributions: tuple[ConstraintContribution, ...]
    host_width_mm: float = 0.0


@dataclass(frozen=True)
class EngineeringConstraintSources:
    sources: tuple[AuxiliarySourceFact, ...] = ()
    fields: tuple[ConstraintFieldFact, ...] = ()
    geometry_policy: AuxiliaryGeometryPolicy = AuxiliaryGeometryPolicy()
    format_version: int = 1

    def to_data(self) -> dict[str, Any]:
        data = asdict(self)
        if self.format_version == 1:
            for source in data['sources']:
                source.pop('member_id')
        # A JSON round-trip produces only the declared durable JSON types.
        return json.loads(json.dumps(data, allow_nan=False))


def _finite_number(value: object, *, nonnegative: bool = False) -> float:
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or not math.isfinite(value) or nonnegative and value < 0):
        raise ValueError('限制來源的數值必須是有效有限數字。')
    return value


def _scalar(value: object) -> Scalar:
    if isinstance(value, str):
        return value
    return _finite_number(value)


def _record(raw: object, cls: type) -> dict[str, Any]:
    if not isinstance(raw, Mapping) or set(raw) != set(cls.__dataclass_fields__):
        raise ValueError(f'{cls.__name__} 欄位不完整或含未知欄位。')
    return dict(raw)


def _positions(value: Scalar) -> tuple[float, ...]:
    if not str(value).strip():
        return ()
    result = tuple(float(part.strip()) for part in str(value).replace('，', ',').split(','))
    if not all(math.isfinite(number) for number in result):
        raise ValueError('輔助位置必須是有限數字。')
    return result


def materialized_constraint(field: ConstraintFieldFact, policy: AuxiliaryGeometryPolicy) -> Scalar:
    """Reduce stored contribution facts; this never evaluates their geometry."""
    contributions = field.contributions
    manual = tuple(contribution for contribution in contributions if contribution.kind == 'manual')
    if len(contributions) == 1 and manual:
        value = manual[0].manual_value
        if value is None:
            raise ValueError('人工條件缺少原始數值。')
        return value
    if field.field == 'BeamPositions':
        values = tuple(value for contribution in contributions for value in (
            _positions(contribution.manual_value) if contribution.kind == 'manual' else
            contribution.values if contribution.status == 'active' else ()))
        return ','.join(f'{value:g}' for value in unique_auxiliary_stations(
            values, tolerance_mm=policy.station_duplicate_tolerance_mm))
    active = tuple(contribution for contribution in contributions if contribution.status == 'active')
    return min(active, key=lambda contribution: contribution.score_mm).values[0] if active else 0.0


def _equivalent(field: str, first: Scalar, second: Scalar) -> bool:
    if first == second:
        return True
    try:
        return (sorted(_positions(first)) == sorted(_positions(second)) if field == 'BeamPositions'
                else float(first) == float(second))
    except (ValueError, TypeError):
        return False


def validate_constraint_sources(raw: object, input_data: Mapping[str, Any]) -> EngineeringConstraintSources:
    if (not isinstance(raw, Mapping) or set(raw) != {'format_version', 'sources', 'fields', 'geometry_policy'}
            or type(raw['format_version']) is not int or raw['format_version'] not in (1, 2)
            or not isinstance(raw['sources'], list) or not isinstance(raw['fields'], list)):
        raise ValueError('engineering_constraint_sources 格式或版本錯誤。')
    policy = AuxiliaryGeometryPolicy(**_record(raw['geometry_policy'], AuxiliaryGeometryPolicy))
    counts = {table: Counter(str(row.get(field, '')).strip() for row in input_data.get(table, ()))
              for table, field in (('struts', 'StrutID'), ('walers', 'WalerID'))}
    rows = {str(row.get('StrutID', '')).strip(): row for row in input_data.get('struts', ())}
    sources = {}
    member_ids = set()
    version = raw['format_version']
    for item in raw['sources']:
        if version == 1:
            if not isinstance(item, Mapping) or set(item) != set(AuxiliarySourceFact.__dataclass_fields__) - {'member_id'}:
                raise ValueError('AuxiliarySourceFact 欄位不完整或含未知欄位。')
            item = {**item, 'member_id': ''}
        values = _record(item, AuxiliarySourceFact)
        if (not all(isinstance(values[field], str) for field in
                    ('key', 'role', 'kind', 'assembly_key', 'target_strut_id', 'target_waler_id', 'disabled_reason'))
                or not values['key'] or values['key'] in sources or values['role'] not in {'beam', 'corner_brace'}):
            raise ValueError('輔助來源角色或唯一身分錯誤。')
        key = values['key']
        try:
            parsed_key = json.loads(key) if key.startswith('[') else None
            namespace = parsed_key[0] if parsed_key is not None else key
            namespace_role = namespace.split(':', 1)[0]
        except (ValueError, TypeError, IndexError, AttributeError) as exc:
            raise ValueError('輔助來源身分 namespace 錯誤。') from exc
        if (namespace_role != values['role'] or namespace == namespace_role + ':'
                or parsed_key is not None and (not isinstance(parsed_key, list) or len(parsed_key) < 2)):
            raise ValueError('輔助來源身分與角色不符。')
        if version == 1 or values['elevation_mm'] is not None:
            validate_elevation_mm(values['elevation_mm'])
        if version == 2:
            identifier = values['member_id']
            if (not isinstance(identifier, str) or not identifier.strip() or identifier != identifier.strip()
                    or identifier in member_ids):
                raise ValueError('輔助來源的設定身分缺漏或重複。')
            member_ids.add(identifier)
        geometry = values['geometry']
        if (not isinstance(geometry, list) or len(geometry) < 2
                or any(not isinstance(point, list) or len(point) != 2 for point in geometry)):
            raise ValueError('輔助來源缺少完整幾何。')
        values['geometry'] = tuple(tuple(_finite_number(coordinate) for coordinate in point) for point in geometry)
        _finite_number(values['width_mm'], nonnegative=True)
        if values['kind'] not in {'generic', 'bim_single', 'bim_pair', 'corner'}:
            raise ValueError('輔助來源種類錯誤。')
        if values['role'] == 'corner_brace':
            if values['kind'] != 'corner' or len(geometry) != 2 or values['assembly_key'] or values['axis_slot'] is not None:
                raise ValueError('角撐來源格式錯誤。')
        elif values['kind'] == 'generic':
            if values['assembly_key'] or values['axis_slot'] is not None:
                raise ValueError('一般托梁不得帶 BIM assembly。')
        elif (values['kind'] not in {'bim_single', 'bim_pair'} or not values['assembly_key'] or len(geometry) != 2
              or type(values['axis_slot']) is not int or values['axis_slot'] not in {0, 1}
              or values['kind'] == 'bim_single' and values['axis_slot'] != 0):
            raise ValueError('BIM 托梁來源 assembly／slot 錯誤。')
        if parsed_key is not None and values['role'] == 'beam' and (
                len(parsed_key) != 3 or parsed_key[1] != values['assembly_key']
                or type(parsed_key[2]) is not int or parsed_key[2] != values['axis_slot']):
            raise ValueError('BIM 托梁來源 key 與 assembly／slot 不一致。')
        host, waler = values['target_strut_id'], values['target_waler_id']
        qualification_hosts = values['qualification_host_ids']
        if (not isinstance(qualification_hosts, list)
                or any(not isinstance(identifier, str) or not identifier or counts['struts'][identifier] != 1
                       for identifier in qualification_hosts)
                or len(set(qualification_hosts)) != len(qualification_hosts)
                or values['kind'] != 'bim_pair' and qualification_hosts):
            raise ValueError('BIM 配對資格所需的正式支撐引用錯誤。')
        values['qualification_host_ids'] = tuple(qualification_hosts)
        if bool(host) != bool(waler) or host and values['role'] != 'corner_brace':
            raise ValueError('人工來源的正式對象引用不完整。')
        if values['disabled_reason']:
            if host or waler:
                raise ValueError('已停用來源不得保留有效正式引用。')
        elif host and (counts['struts'][host] != 1 or counts['walers'][waler] != 1):
            raise ValueError('人工來源對象無法唯一對應正式構件。')
        sources[key] = AuxiliarySourceFact(**values)
    assemblies = {}
    for source in sources.values():
        if source.assembly_key:
            assemblies.setdefault(source.assembly_key, []).append(source)
    for group in assemblies.values():
        if (len({source.kind for source in group}) != 1
                or {source.axis_slot for source in group} != ({0, 1} if group[0].kind == 'bim_pair' else {0})
                or len(group) != (2 if group[0].kind == 'bim_pair' else 1)
                or len({source.qualification_host_ids for source in group}) != 1):
            raise ValueError('BIM assembly 必須保留完整且一致的獨立 slot 與資格引用。')
    fields, seen, corner_owners, corner_hosts, widths = [], set(), set(), {}, {}
    for item in raw['fields']:
        values = _record(item, ConstraintFieldFact)
        host, field = values['host_id'], values['field']
        if (values['host_role'] != 'strut' or not isinstance(host, str) or not host or counts['struts'][host] != 1
                or field not in CONSTRAINT_FIELDS or (host, field) in seen or not isinstance(values['contributions'], list)):
            raise ValueError('限制來源的 host／欄位引用錯誤或重複。')
        seen.add((host, field))
        _scalar(values['materialized'])
        width = _finite_number(values['host_width_mm'], nonnegative=True)
        if host in widths and widths[host] != width:
            raise ValueError('同一支撐的來源斷面寬度互相矛盾。')
        widths[host] = width
        contributions, referenced = [], set()
        for entry in values['contributions']:
            contribution = _record(entry, ConstraintContribution)
            if (not isinstance(contribution['kind'], str) or not isinstance(contribution['status'], str)
                    or contribution['kind'] not in {'manual', 'dxf'} or contribution['status'] not in {'active', 'inactive'}
                    or not isinstance(contribution['source_key'], str) or not isinstance(contribution['reason'], str)
                    or not isinstance(contribution['values'], list)):
                raise ValueError('限制 contribution 格式錯誤。')
            contribution['values'] = tuple(_finite_number(value, nonnegative=True) for value in contribution['values'])
            if contribution['kind'] == 'manual':
                _scalar(contribution['manual_value'])
                if (contribution['source_key'] or contribution['status'] != 'active' or contribution['values']
                        or contribution['score_mm'] is not None or contribution['reason']):
                    raise ValueError('人工條件不得冒用 DXF contribution。')
            else:
                source = sources.get(contribution['source_key'])
                if (source is None or source.role != ('beam' if field == 'BeamPositions' else 'corner_brace')
                        or source.key in referenced or contribution['manual_value'] is not None):
                    raise ValueError('DXF contribution 來源引用錯誤或重複。')
                referenced.add(source.key)
                if source.role == 'corner_brace':
                    if source.key in corner_hosts and corner_hosts[source.key] != host:
                        raise ValueError('同一角撐來源不得引用多個宿主。')
                    if source.target_strut_id and source.target_strut_id != host:
                        raise ValueError('角撐來源與人工指定宿主不一致。')
                    corner_hosts[source.key] = host
                active = contribution['status'] == 'active'
                if (active != bool(contribution['values']) or active and (contribution['reason'] or source.disabled_reason
                                                                         or source.elevation_mm is None)
                        or not active and (not contribution['reason'] or contribution['score_mm'] is not None)):
                    raise ValueError('DXF contribution 狀態與有效數值互相矛盾。')
                if active and field != 'BeamPositions':
                    _finite_number(contribution['score_mm'], nonnegative=True)
                    if len(contribution['values']) != 1 or source.key in corner_owners:
                        raise ValueError('同一角撐不得同時產生多個有效輸出。')
                    corner_owners.add(source.key)
                elif active and contribution['score_mm'] is not None:
                    raise ValueError('托梁 station 不使用角撐 score。')
            contributions.append(ConstraintContribution(**contribution))
        if field != 'BeamPositions' and any(item.kind == 'manual' for item in contributions) and len(contributions) != 1:
            raise ValueError('角撐人工 scalar 必須完整取代該欄的自動條件。')
        values['contributions'] = tuple(contributions)
        record = ConstraintFieldFact(**values)
        if (not _equivalent(field, record.materialized, rows[host].get(field, '' if field == 'BeamPositions' else 0))
                or not _equivalent(field, record.materialized, materialized_constraint(record, policy))):
            raise ValueError('限制來源與目前正式欄位或 contribution 摘要互相矛盾。')
        fields.append(record)
    return EngineeringConstraintSources(tuple(sources.values()), tuple(fields), policy, version)


def merge_constraint_sources(
    previous: EngineeringConstraintSources | None, imported: EngineeringConstraintSources,
    input_data: Mapping[str, Any],
) -> EngineeringConstraintSources:
    if previous is None:
        return validate_constraint_sources(imported.to_data(), input_data)
    if previous.geometry_policy != imported.geometry_policy:
        raise ValueError('限制來源的幾何政策不一致，不能混合同一專案的來源區塊。')
    if previous.format_version != imported.format_version:
        raise ValueError('限制來源的設定模式不一致，請先完成明確轉換。')
    merged = EngineeringConstraintSources((*previous.sources, *imported.sources), (*previous.fields, *imported.fields),
                                          previous.geometry_policy, previous.format_version)
    return validate_constraint_sources(merged.to_data(), input_data)


def mark_constraint_fields_manual(data: ProjectDataModel, host_id: str, values: Mapping[str, Scalar], *, force: bool = False) -> None:
    """Supersede traced fields only after a real explicit scalar edit."""
    state = data.engineering_constraint_sources
    if state is None:
        return
    fields = []
    for record in state.fields:
        if (record.host_id == host_id and record.field in values
                and (force or not _equivalent(record.field, record.materialized, values[record.field]))):
            value = values[record.field]
            record = replace(record, materialized=value, contributions=(ConstraintContribution(
                'manual', manual_value=value, status='active'),))
        fields.append(record)
    data.engineering_constraint_sources = replace(state, fields=tuple(fields))


def sync_constraint_references(data: ProjectDataModel, table: str, old_id: str, new_id: str = '') -> None:
    """Follow explicit formal rename/delete; a removed manual target stays disabled."""
    state = data.engineering_constraint_sources
    if state is None or not old_id or table not in {'struts', 'walers'}:
        return
    fields = tuple(replace(record, host_id=new_id) if table == 'struts' and record.host_id == old_id else record
                   for record in state.fields if not (table == 'struts' and record.host_id == old_id and not new_id))
    sources, disabled = [], set()
    for source in state.sources:
        target = source.target_strut_id if table == 'struts' else source.target_waler_id
        changes = {}
        if target == old_id:
            if new_id:
                changes['target_strut_id' if table == 'struts' else 'target_waler_id'] = new_id
            else:
                changes.update(target_strut_id='', target_waler_id='', disabled_reason='人工指定的正式構件已刪除，待確認。')
                disabled.add(source.key)
        if table == 'struts':
            changes['qualification_host_ids'] = tuple(new_id if identifier == old_id else identifier
                for identifier in source.qualification_host_ids if identifier != old_id or new_id)
        sources.append(replace(source, **changes))
    updated = []
    for record in fields:
        contributions = tuple(replace(item, status='inactive', values=(), score_mm=None,
            reason='人工指定的正式構件已刪除，待確認。') if item.source_key in disabled else item
            for item in record.contributions)
        record = replace(record, contributions=contributions)
        if any(item.source_key in disabled for item in contributions):
            value = materialized_constraint(record, state.geometry_policy)
            record = replace(record, materialized=value)
            for row in data.struts:
                if str(row.get('StrutID', '')).strip() == record.host_id:
                    row[record.field] = value
        updated.append(record)
    data.engineering_constraint_sources = replace(state, sources=tuple(sources), fields=tuple(updated))
