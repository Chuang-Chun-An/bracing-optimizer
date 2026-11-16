"""Current formal-member eligibility; no UI, Solver or DXF dependencies."""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import combinations
from typing import Any, Mapping, TYPE_CHECKING

from bracing_optimizer.domain.member_duplicates import lines_duplicate
from bracing_optimizer.domain.member_elevation import same_member_elevation, validate_elevation_mm
from .member_elevations import ID_FIELDS, project_member_elevation
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from bracing_optimizer.domain.member_elevation import format_elevation_m

if TYPE_CHECKING:
    from .project_data import ProjectDataModel
    from .project_validation import ValidationIssue


def relation_eligible(data: ProjectDataModel, table: str, row: Mapping[str, Any],
                      endpoint: str | None = None) -> bool:
    """Blank optional references stay optional; every supplied target must qualify."""
    identifier = str(row.get(ID_FIELDS[table], '') or '').strip()
    own = project_member_elevation(data, table, identifier)
    if not own.is_set:
        return False
    counts = Counter(str(item.get('WalerID', '') or '').strip() for item in data.walers)
    from .project_validation import _waler_coordinates, _point_on_waler
    coordinates = _waler_coordinates(row)
    walers = {str(item.get('WalerID', '') or '').strip(): item for item in data.walers}
    try:
        validate_elevation_mm(own.value_mm)
        for field, point in (('FromWaler', coordinates[:2] if coordinates else (None, None)),
                             ('ToWaler', coordinates[2:] if coordinates else (None, None))):
            if endpoint is not None and endpoint != field:
                continue
            target = str(row.get(field, '') or '').strip()
            if target and (counts[target] != 1 or not same_member_elevation(own,
                    project_member_elevation(data, 'walers', target)) or coordinates is None
                    or _waler_coordinates(walers[target]) is None or not _point_on_waler(walers[target], *point)):
                return False
        return True
    except (ValueError, TypeError):
        return False


def elevation_issues(data: ProjectDataModel) -> tuple[ValidationIssue, ...]:
    from .project_validation import ValidationIssue, _waler_coordinates
    from .engineering_constraint_projection import project_traced_constraints
    issues = []
    from .input_issue_locations import InputIssueLocation
    def add(table, index, message, field='CenterElevation', locations=()):
        issues.append(ValidationIssue('error', table, index, message, field, locations))
    try:
        data.validate_member_elevations()
    except (ValueError, TypeError, KeyError) as exc:
        add('walers', 0, str(exc))
    for table, id_field in ID_FIELDS.items():
        for index, row in enumerate(data.rows(table), 1):
            identifier = str(row.get(id_field, '') or '').strip()
            try:
                own = project_member_elevation(data, table, identifier)
                if own.is_set:
                    validate_elevation_mm(own.value_mm)
            except (ValueError, TypeError):
                own = None
            if own is None or not own.is_set:
                add(table, index, f'{identifier or index} 缺少有效的中心高程（整數 mm）。')
                continue
            if table != 'walers' and not relation_eligible(data, table, row):
                locations = []
                for endpoint, fields in (('FromWaler', ('StartX', 'StartY')), ('ToWaler', ('EndX', 'EndY'))):
                    if row.get(endpoint) and not relation_eligible(data, table, row, endpoint):
                        locations.append(InputIssueLocation(endpoint, table, index))
                        targets = [(target_index, target) for target_index, target in enumerate(data.walers, 1)
                                   if str(target.get('WalerID', '')).strip() == str(row[endpoint]).strip()]
                        if len(targets) == 1:
                            target_index, target = targets[0]
                            try:
                                same = same_member_elevation(own, project_member_elevation(data, 'walers', str(row[endpoint]).strip()))
                            except (ValueError, TypeError):
                                same = False
                            if not same:
                                locations.extend((InputIssueLocation('CenterElevation', table, index),
                                                  InputIssueLocation('CenterElevation', 'walers', target_index)))
                            elif _waler_coordinates(row) is not None and _waler_coordinates(target) is not None:
                                locations.extend(InputIssueLocation(name, table, index) for name in fields)
                details = ''
                if isinstance(data.support_design_settings, MemberDesignSettings):
                    design = resolve_member_design(data.support_design_settings, {'struts': 'strut', 'braces': 'brace'}[table], identifier)
                    descriptions = []
                    for endpoint in ('FromWaler', 'ToWaler'):
                        target_id = str(row.get(endpoint, '') or '').strip()
                        if target_id and not relation_eligible(data, table, row, endpoint):
                            target = resolve_member_design(data.support_design_settings, 'waler', target_id)
                            descriptions.append(f"{identifier}／{design.zone_name or '未分區'} {format_elevation_m(design.elevation_mm)} m → "
                                                f"{target_id}／{target.zone_name or '未分區'} {format_elevation_m(target.elevation_mm)} m")
                    details = '（' + '；'.join(descriptions) + '）'
                add(table, index, f'{identifier} 指定的圍令不存在、不唯一或中心高程不同；保留原引用，請確認。{details}', 'FromWaler/ToWaler', tuple(locations))
        for (first_index, first), (second_index, second) in combinations(enumerate(data.rows(table), 1), 2):
            first_id, second_id = (str(row.get(id_field, '') or '').strip() for row in (first, second))
            try:
                compatible = same_member_elevation(project_member_elevation(data, table, first_id),
                    project_member_elevation(data, table, second_id))
            except (ValueError, TypeError):
                compatible = False
            axes = tuple(_waler_coordinates(row) for row in (first, second))
            if compatible and all(axes) and lines_duplicate(*((axis[:2], axis[2:]) for axis in axes)):
                add(table, second_index, f'{second_id} 與 {first_id} 為同高程重複構件；已保留兩者，請修正。', locations=tuple(
                    InputIssueLocation(name, table, index) for index in (first_index, second_index)
                    for name in ('StartX', 'StartY', 'EndX', 'EndY', 'CenterElevation')))
    groups = defaultdict(list)
    for index, row in enumerate(data.struts, 1):
        group = str(row.get('SharedLayoutGroup', '') or '').strip()
        if group:
            groups[group].append((index, row))
    for group, rows in groups.items():
        if len(rows) == 2:
            try:
                same = same_member_elevation(*(project_member_elevation(data, 'struts',
                    str(row.get('StrutID', '')).strip()) for _, row in rows))
            except (ValueError, TypeError):
                same = False
            if not same:
                add('struts', rows[1][0], f'共用配置 {group} 的兩支支撐必須同高程。', 'SharedLayoutGroup', tuple(
                    InputIssueLocation(name, 'struts', index) for index, _ in rows
                    for name in ('CenterElevation', 'SharedLayoutGroup')))
    try:
        projection = project_traced_constraints(data)
        if projection.state != data.engineering_constraint_sources:
            add('struts', 0, '可追溯 DXF 限制與目前工程資料不一致，請重新提交相關工程修改。', 'BeamPositions')
    except (ValueError, TypeError, KeyError) as exc:
        add('struts', 0, str(exc), 'BeamPositions')
    return tuple(issues)


def member_eligibility_facts(data: ProjectDataModel, table: str, identifier: str) -> tuple:
    """Effective flags, never raw absolute heights, for local edit comparison."""
    rows = data.rows(table)
    row = next((item for item in rows if str(item.get(ID_FIELDS[table], '')).strip() == identifier), None)
    if row is None:
        return (False, False, ())
    reading = project_member_elevation(data, table, identifier)
    valid = reading.is_set and type(reading.value_mm) is int
    relation = valid if table == 'walers' else relation_eligible(data, table, row)
    duplicates = tuple(sorted(issue.message for issue in elevation_issues(data)
        if issue.table == table and '同高程重複構件' in issue.message
        and (identifier == str(rows[issue.row_index-1].get(ID_FIELDS[table], '')).strip()
             or f'與 {identifier} 為' in issue.message)))
    shared = True
    if table == 'struts' and row.get('SharedLayoutGroup'):
        partners = [item for item in data.struts if item.get('SharedLayoutGroup') == row['SharedLayoutGroup']]
        shared = len(partners) == 2 and all(type(project_member_elevation(data, 'struts',
            str(item.get('StrutID', '')).strip()).value_mm) is int and
            project_member_elevation(data, 'struts', str(item.get('StrutID', '')).strip()).value_mm == reading.value_mm
            for item in partners)
        from .member_design_projection import shared_design_zone_valid
        shared = shared and shared_design_zone_valid(data, tuple(str(item.get('StrutID', '')).strip() for item in partners))
    return valid, relation, duplicates, shared


def require_valid_project(data: ProjectDataModel) -> None:
    from .project_validation import ProjectDataValidator
    from .solver_input_builder import SolverInputBuildError
    report = ProjectDataValidator().validate(data)
    if not report.valid:
        def describe(item):
            rows = data.rows(item.table)
            identifier = ''
            if item.table in ID_FIELDS and 0 < item.row_index <= len(rows):
                identifier = str(rows[item.row_index-1].get(ID_FIELDS[item.table], ''))
            return f'{item.table}[{item.row_index}] {identifier}: {item.message}'
        raise SolverInputBuildError(tuple(describe(item) for item in report.errors))
