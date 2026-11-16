"""Data-only validation for editable project input tables."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field as dataclass_field
from typing import Callable, Mapping

from .input_issue_locations import InputIssueLocation, LocatedText, located, error_locations
from .member_input_validation import line_length as _line_length, position_within_member

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_mapper import ProjectRowMapper
from bracing_optimizer.domain.project_domain import Strut
from bracing_optimizer.domain.support_jack_configuration import canonical_jack_regions
from bracing_optimizer.domain.support_required_joints import validate_required_joint_target_directions
from bracing_optimizer.domain.waler_connection import (
    MAIN_WALER_CONNECTION_TOLERANCE_MM,
    waler_connection_station,
)


STRUT_BRACE_LENGTH_FIELDS = (
    ("FromBraceToWalerStartLen", "起點角撐長度(靠圍令起點)"),
    ("FromBraceToWalerEndLen", "起點角撐長度(靠圍令終點)"),
    ("ToBraceToWalerStartLen", "終點角撐長度(靠圍令起點)"),
    ("ToBraceToWalerEndLen", "終點角撐長度(靠圍令終點)"),
)


@dataclass(frozen=True)
class ValidationIssue:
    severity: str
    table: str
    row_index: int
    message: str
    field: str | None = None
    locations: tuple[InputIssueLocation, ...] = dataclass_field(default=(), compare=False)


@dataclass(frozen=True)
class ProjectValidationReport:
    errors: tuple[ValidationIssue, ...] = ()
    warnings: tuple[ValidationIssue, ...] = ()

    @property
    def valid(self) -> bool:
        return not self.errors


def _support_direction_contexts(
    project_data: ProjectDataModel, errors: list[ValidationIssue],
) -> tuple[tuple[int, Strut, list[int]], ...]:
    """Project only safe rows; an incomplete shared unit has no own-pile fallback."""
    from .support_result_contract import effective_support_pile_centers

    invalid_rows = {issue.row_index for issue in errors if issue.table == "struts"}
    id_counts = Counter(str(row.get("StrutID", "")).strip() for row in project_data.struts)
    members = {}
    groups: dict[str, list[int]] = {}
    for index, row in enumerate(project_data.struts, start=1):
        group = str(row.get("SharedLayoutGroup", "") or "").strip()
        if group:
            groups.setdefault(group, []).append(index)
        identifier = str(row.get("StrutID", "")).strip()
        if index in invalid_rows or id_counts[identifier] != 1:
            continue
        member = ProjectRowMapper.strut(row)
        if member.axis is not None and round(member.axis.length) > 0:
            members[index] = member
    for indices in groups.values():
        if len(indices) != 2 or any(index not in members for index in indices):
            for index in indices:
                members.pop(index, None)
    piles = effective_support_pile_centers(tuple(members.values()))
    return tuple((index, member, piles[member.id]) for index, member in members.items())


def _number(value):
    if isinstance(value, (int, float)):
        number = float(value)
    elif value is None or str(value).strip() == "":
        return None
    else:
        try:
            number = float(str(value).strip())
        except ValueError:
            return None
    if not math.isfinite(number):
        return None
    return int(number) if number.is_integer() else number


def _position_list(value) -> tuple[list[int | float], str | None]:
    if value is None:
        return [], None
    text = str(value).strip().replace("，", ",")
    if not text:
        return [], None
    parts = text.split(",")
    if any(not part.strip() for part in parts):
        return [], "位置格式錯誤"
    positions = []
    for part in parts:
        token = part.strip()
        number = _number(token)
        if number is None:
            return [], f"{token} 不是有效數字"
        positions.append(number)
    return positions, None


def _has_duplicates(values) -> bool:
    normalized = [round(float(value), 6) for value in values]
    return len(normalized) != len(set(normalized))


def parse_position_list(value: object) -> tuple[list[int | float], str | None]:
    """Share the existing station parser with complete member editing."""
    return _position_list(value)


def _waler_coordinates(row: Mapping):
    values = tuple(
        _number(row.get(field))
        for field in ("StartX", "StartY", "EndX", "EndY")
    )
    if any(value is None for value in values):
        return None
    if _line_length(*values) <= 0:
        return None
    return values


def _point_on_waler(
    row: Mapping, point_x, point_y,
    tolerance=MAIN_WALER_CONNECTION_TOLERANCE_MM,
) -> bool:
    coordinates = _waler_coordinates(row)
    if coordinates is None or point_x is None or point_y is None:
        return True
    start_x, start_y, end_x, end_y = coordinates
    return waler_connection_station(
        (start_x, start_y), (end_x, end_y), (point_x, point_y),
        tolerance_mm=tolerance,
    ) is not None


def _walers_nearly_parallel(first: Mapping, second: Mapping, tolerance=15) -> bool:
    first_coordinates = _waler_coordinates(first)
    second_coordinates = _waler_coordinates(second)
    if first_coordinates is None or second_coordinates is None:
        return False
    first_x1, first_y1, first_x2, first_y2 = first_coordinates
    second_x1, second_y1, second_x2, second_y2 = second_coordinates
    first_angle = math.degrees(
        math.atan2(first_y2 - first_y1, first_x2 - first_x1)
    )
    second_angle = math.degrees(
        math.atan2(second_y2 - second_y1, second_x2 - second_x1)
    )
    difference = abs((first_angle - second_angle + 180) % 360 - 180)
    return min(difference, 180 - difference) <= tolerance


def _line_nearly_perpendicular_to_waler(
    start_x,
    start_y,
    end_x,
    end_y,
    waler: Mapping,
    tolerance=30,
) -> bool:
    coordinates = _waler_coordinates(waler)
    if coordinates is None or None in (start_x, start_y, end_x, end_y):
        return True
    waler_x1, waler_y1, waler_x2, waler_y2 = coordinates
    line_delta_x = end_x - start_x
    line_delta_y = end_y - start_y
    waler_delta_x = waler_x2 - waler_x1
    waler_delta_y = waler_y2 - waler_y1
    line_length = math.hypot(line_delta_x, line_delta_y)
    waler_length = math.hypot(waler_delta_x, waler_delta_y)
    if line_length <= 0 or waler_length <= 0:
        return True
    dot_ratio = abs(
        (
            line_delta_x * waler_delta_x
            + line_delta_y * waler_delta_y
        )
        / (line_length * waler_length)
    )
    return dot_ratio <= math.sin(math.radians(tolerance))


class ProjectDataValidator:
    """Validate project rows without touching Tk widgets or mutating rows."""

    def __init__(
        self,
        field_label: Callable[[str, str], str] | None = None,
    ) -> None:
        self._field_label = field_label or (lambda _table, field: field)

    def validate(self, project_data: ProjectDataModel) -> ProjectValidationReport:
        errors = []
        warnings = []
        material_options = self._material_options(project_data)
        try:
            project_data.validate_support_design_settings()
        except (ValueError, TypeError) as exc:
            errors.append(ValidationIssue("error", "struts", 0, str(exc), "Zoning"))
        waler_ids = set()
        waler_by_id = {}

        for row_index, row in enumerate(project_data.walers, start=1):
            row_errors = []
            waler_id = str(row.get("WalerID", "")).strip()
            if not waler_id:
                row_errors.append(located(self._required("walers", "WalerID"), "WalerID"))
            elif waler_id in waler_ids:
                row_errors.append(
                    located(f"{self._field_label('walers', 'WalerID')} 不可重複", "WalerID")
                )
            else:
                waler_ids.add(waler_id)
                waler_by_id[waler_id] = row

            coordinates, coordinate_errors = self._coordinates("walers", row)
            row_errors.extend(coordinate_errors)
            if coordinates is not None:
                start_x, start_y, end_x, end_y = coordinates
                if _line_length(start_x, start_y, end_x, end_y) <= 0:
                    row_errors.append(located("圍令長度必須大於 0", "StartX", "StartY", "EndX", "EndY"))
            material_spec = str(row.get("material_spec", "") or "").strip()
            if not isinstance(row.get("SharedLayoutGroup", ""), str):
                row_errors.append(located("雙圍令群組必須是字串。", "SharedLayoutGroup"))
            if material_spec and material_spec not in material_options["圍令"]:
                row_errors.append(located("材料規格必須從設定頁的圍令規格選擇", "material_spec"))
            errors.extend(self._issues("error", "walers", row_index, row_errors))

        strut_ids = set()
        strut_group_rows: dict[str, list[tuple[int, Mapping]]] = {}
        for row_index, row in enumerate(project_data.struts, start=1):
            row_errors = []
            row_warnings = []
            strut_id = str(row.get("StrutID", "")).strip()
            if not strut_id:
                row_errors.append(located(self._required("struts", "StrutID"), "StrutID"))
            elif strut_id in strut_ids:
                row_errors.append(
                    located(f"{self._field_label('struts', 'StrutID')} 不可重複", "StrutID")
                )
            else:
                strut_ids.add(strut_id)

            shared_layout_group = str(
                row.get("SharedLayoutGroup", "") or ""
            ).strip()
            if shared_layout_group:
                strut_group_rows.setdefault(shared_layout_group, []).append(
                    (row_index, row)
                )

            for endpoint in ("FromWaler", "ToWaler"):
                value = str(row.get(endpoint, "")).strip()
                if value and value not in waler_ids:
                    row_errors.append(
                        located(f"{self._field_label('struts', endpoint)} 必須存在於圍令表", endpoint)
                    )
            from_waler = str(row.get("FromWaler", "") or "").strip()
            to_waler = str(row.get("ToWaler", "") or "").strip()
            if from_waler and from_waler == to_waler:
                row_errors.append(
                    located(f"❌ 支撐 {strut_id or row_index} 起點圍令與終點圍令不可相同", "FromWaler", "ToWaler")
                )

            coordinates, coordinate_errors = self._coordinates("struts", row)
            row_errors.extend(coordinate_errors)
            length = None
            if coordinates is not None:
                length = _line_length(*coordinates)
                if length <= 0:
                    row_errors.append(located("支撐長度必須大於 0", "StartX", "StartY", "EndX", "EndY"))
                start_x, start_y, end_x, end_y = coordinates
                if from_waler in waler_by_id and not _point_on_waler(
                    waler_by_id[from_waler],
                    start_x,
                    start_y,
                ):
                    row_errors.append(
                        located(f"❌ 支撐 {strut_id or row_index} 起點未落於圍令 {from_waler} 上", "FromWaler", "StartX", "StartY")
                    )
                if to_waler in waler_by_id and not _point_on_waler(
                    waler_by_id[to_waler],
                    end_x,
                    end_y,
                ):
                    row_errors.append(
                        located(f"❌ 支撐 {strut_id or row_index} 終點未落於圍令 {to_waler} 上", "ToWaler", "EndX", "EndY")
                    )
                if (
                    from_waler
                    and to_waler
                    and from_waler != to_waler
                    and from_waler in waler_by_id
                    and to_waler in waler_by_id
                    and _walers_nearly_parallel(
                        waler_by_id[from_waler],
                        waler_by_id[to_waler],
                    )
                    and not _line_nearly_perpendicular_to_waler(
                        *coordinates,
                        waler_by_id[from_waler],
                    )
                ):
                    row_warnings.append(
                        located(f"⚠ 支撐 {strut_id or row_index} 與所選圍令方向可能不一致", "FromWaler", "ToWaler", "StartX", "StartY", "EndX", "EndY")
                    )

            for field in ("BeamPositions", "ColumnPositions"):
                positions, position_error = _position_list(row.get(field, ""))
                position_label = (
                    "托梁位置" if field == "BeamPositions" else "中間柱位置"
                )
                if position_error:
                    row_errors.append(
                        located(f"❌ {position_label}格式錯誤：{position_error}", field)
                    )
                    continue
                if _has_duplicates(positions):
                    row_warnings.append(
                        located(f"⚠ 支撐 {strut_id or row_index} {position_label}重複", field)
                    )
                for position in positions:
                    if not position_within_member(position, length):
                        row_errors.append(
                            located(f"{self._field_label('struts', field)} "
                            + (f"{self._format_position(position)} 不在 0 ~ "
                               f"{self._format_position(length)} mm 範圍內"
                               if length is not None else "不可為負數"), field)
                        )

            for field, label in STRUT_BRACE_LENGTH_FIELDS:
                value = _number(row.get(field, ""))
                if value is None:
                    row_errors.append(located(f"{label} 必須是數字且不可為負數", field))
                elif value < 0:
                    row_errors.append(
                        located(f"❌ {strut_id or row_index} {label}不可為負數", field)
                    )

            try:
                canonical_jack_regions(
                    row.get("JackCount"),
                    row.get("TargetJackRegions"),
                    require_canonical=True,
                )
            except ValueError as exc:
                row_errors.append(located(str(exc), "JackCount", "TargetJackRegions"))

            material_spec = str(row.get("material_spec", "") or "").strip()
            if material_spec and material_spec not in material_options["支撐"]:
                row_errors.append(located("材料規格必須從設定頁的支撐規格選擇", "material_spec"))
            from bracing_optimizer.domain.support_required_joints import required_joints_from_data
            try:
                required_joints_from_data(row.get("RequiredJoints"), total_length=int(round(length)) if length and round(length) > 0 else None)
            except ValueError as exc:
                row_errors.append(LocatedText(str(exc), error_locations(exc, "RequiredJoints")))
            errors.extend(self._issues("error", "struts", row_index, row_errors))
            warnings.extend(
                self._issues("warning", "struts", row_index, row_warnings)
            )

        for group_id, grouped_rows in strut_group_rows.items():
            group_errors = []
            if len(grouped_rows) != 2:
                group_errors.append(
                    located(f"雙路支撐群組 {group_id} 必須剛好包含兩支支撐", "SharedLayoutGroup")
                )
            else:
                (_first_index, first), (_second_index, second) = grouped_rows
                from .member_design_projection import shared_design_zone_valid
                same_design_zone = shared_design_zone_valid(project_data, tuple(str(row.get("StrutID", "")).strip()
                                                                                 for row in (first, second)))
                if str(first.get("Zoning", "") or "").strip() != str(
                    second.get("Zoning", "") or ""
                ).strip() or not same_design_zone:
                    details = (f"（{first.get('StrutID', '')}：{first.get('Zoning', '') or '未分區'}；"
                        f"{second.get('StrutID', '')}：{second.get('Zoning', '') or '未分區'}）"
                        if project_data.support_design_settings is not None else "")
                    group_errors.append(
                        located(f"雙路支撐群組 {group_id} 的兩支支撐必須位於相同分區{details}", "Zoning")
                    )
                if str(first.get("material_spec", "") or "").strip() != str(
                    second.get("material_spec", "") or ""
                ).strip():
                    group_errors.append(
                        located(f"雙路支撐群組 {group_id} 的材料規格必須相同", "material_spec")
                    )
                try:
                    jack_settings = {
                        (
                            member.get("JackCount"),
                            canonical_jack_regions(
                                member.get("JackCount"),
                                member.get("TargetJackRegions"),
                                require_canonical=True,
                            ),
                        )
                        for member in (first, second)
                    }
                except ValueError:
                    # Invalid individual settings already have row issues.
                    pass
                else:
                    if len(jack_settings) != 1:
                        group_errors.append(
                            located(f"雙路支撐群組 {group_id} 的 JackCount 與 "
                            "TargetJackRegions 必須完全相同", "JackCount", "TargetJackRegions")
                        )
                if (
                    str(first.get("FromWaler", "") or "").strip(),
                    str(first.get("ToWaler", "") or "").strip(),
                ) != (
                    str(second.get("FromWaler", "") or "").strip(),
                    str(second.get("ToWaler", "") or "").strip(),
                ):
                    group_errors.append(
                        located(f"雙路支撐群組 {group_id} 的兩支支撐必須使用相同圍令方向", "FromWaler", "ToWaler")
                    )
            for row_index, _row in grouped_rows:
                errors.extend(
                    ValidationIssue(
                        "error",
                        "struts",
                        row_index,
                        str(message),
                        "SharedLayoutGroup",
                        tuple(location.resolve("struts", other_index)
                              for other_index, _ in grouped_rows
                              for location in getattr(message, "locations", ())),
                    )
                    for message in group_errors
                )

        brace_ids = set()
        for row_index, row in enumerate(project_data.braces, start=1):
            row_errors = []
            brace_id = str(row.get("BraceID", "")).strip()
            if not brace_id:
                row_errors.append(located(self._required("braces", "BraceID"), "BraceID"))
            elif brace_id in brace_ids:
                row_errors.append(
                    located(f"{self._field_label('braces', 'BraceID')} 不可重複", "BraceID")
                )
            else:
                brace_ids.add(brace_id)
            for endpoint in ("FromWaler", "ToWaler"):
                value = str(row.get(endpoint, "")).strip()
                if value and value not in waler_ids:
                    row_errors.append(
                        located(f"{self._field_label('braces', endpoint)} "
                        "若有填值，應存在於圍令表", endpoint)
                    )
            from_waler = str(row.get("FromWaler", "") or "").strip()
            to_waler = str(row.get("ToWaler", "") or "").strip()
            if from_waler and from_waler == to_waler:
                row_errors.append(
                    located(f"❌ 斜撐 {brace_id or row_index} 起點圍令與終點圍令不可相同", "FromWaler", "ToWaler")
                )
            coordinates, coordinate_errors = self._coordinates("braces", row)
            row_errors.extend(coordinate_errors)
            if coordinates is not None:
                if _line_length(*coordinates) <= 0:
                    row_errors.append(located("斜撐長度必須大於 0", "StartX", "StartY", "EndX", "EndY"))
                start_x, start_y, end_x, end_y = coordinates
                if from_waler in waler_by_id and not _point_on_waler(
                    waler_by_id[from_waler],
                    start_x,
                    start_y,
                ):
                    row_errors.append(
                        located(f"❌ 斜撐 {brace_id or row_index} 起點未落於圍令 {from_waler} 上", "FromWaler", "StartX", "StartY")
                    )
                if to_waler in waler_by_id and not _point_on_waler(
                    waler_by_id[to_waler],
                    end_x,
                    end_y,
                ):
                    row_errors.append(
                        located(f"❌ 斜撐 {brace_id or row_index} 終點未落於圍令 {to_waler} 上", "ToWaler", "EndX", "EndY")
                    )
            errors.extend(self._issues("error", "braces", row_index, row_errors))

        for row_index, row in enumerate(project_data.inventory, start=1):
            row_errors = []
            usage = str(row.get("Usage", "") or "").strip()
            material_spec = str(row.get("Spec", "") or "").strip()
            if usage and usage not in ("支撐", "圍令"):
                row_errors.append("用途必須是支撐或圍令")
            if (
                material_spec
                and usage
                and material_spec not in material_options.get(usage, set())
            ):
                row_errors.append("規格必須存在於材料規格表")
            for field in ("Length", "Qty"):
                raw_value = row.get(field, "")
                value = _number(raw_value)
                label = self._field_label("inventory", field)
                message = None
                if value is None:
                    message = f"{label} 必須是有限數字"
                elif isinstance(raw_value, bool) or not isinstance(value, int):
                    message = f"{label} 必須是整數，不接受布林值或自動取整"
                elif field == "Length" and value <= 0:
                    message = f"{label} 必須大於 0"
                elif field == "Qty" and value < 0:
                    message = f"{label} 不可為負數"
                if message:
                    errors.append(ValidationIssue(
                        "error", "inventory", row_index, message, field,
                    ))
            errors.extend(self._issues("error", "inventory", row_index, row_errors))

        material_keys = set()
        for row_index, row in enumerate(project_data.material_specs, start=1):
            row_errors = []
            usage = str(row.get("Usage", "") or "").strip()
            material_spec = str(row.get("Spec", "") or "").strip()
            if usage not in ("支撐", "圍令"):
                row_errors.append("用途必須是支撐或圍令")
            if not material_spec:
                row_errors.append("材料規格不可空白")
            key = usage, material_spec.casefold()
            if material_spec and key in material_keys:
                row_errors.append("用途與材料規格不可重複")
            material_keys.add(key)
            errors.extend(
                self._issues("error", "material_specs", row_index, row_errors)
            )

        from .elevation_validation import elevation_issues
        errors.extend(elevation_issues(project_data))
        from .waler_group_contract import build_waler_group_contract
        for issue in build_waler_group_contract(project_data).issues:
            for row_index, row in enumerate(project_data.walers, start=1):
                if str(row.get("WalerID", "")).strip() in issue.member_ids:
                    errors.append(ValidationIssue("error", "walers", row_index, issue.message, "SharedLayoutGroup"))
        for row_index, member, piles in _support_direction_contexts(project_data, errors):
            for conflict in validate_required_joint_target_directions(
                member.required_joints, member.target_jack_regions, piles,
            ):
                errors.append(ValidationIssue(
                    "error", "struts", row_index,
                    f"支撐 {member.id}：{conflict.message}", "RequiredJoints",
                    (InputIssueLocation("RequiredJoints", "struts", row_index, conflict.slot_index, "position"),
                     InputIssueLocation("RequiredJoints", "struts", row_index, conflict.slot_index, "jack_side"),
                     InputIssueLocation("TargetJackRegions", "struts", row_index)),
                ))
        return ProjectValidationReport(tuple(errors), tuple(warnings))

    def _coordinates(self, table: str, row: Mapping):
        values = []
        errors = []
        for field in ("StartX", "StartY", "EndX", "EndY"):
            value = _number(row.get(field, ""))
            if value is None:
                errors.append(located(f"{self._field_label(table, field)} 必須是數字", field))
            else:
                values.append(value)
        return (tuple(values) if len(values) == 4 else None), errors

    def _required(self, table: str, field: str) -> str:
        return f"{self._field_label(table, field)} 不可空白"

    @staticmethod
    def _issues(severity, table, row_index, messages):
        return [
            ValidationIssue(severity, table, row_index, str(message), locations=tuple(
                location.resolve(table, row_index) for location in getattr(message, "locations", ())))
            for message in messages
        ]

    @staticmethod
    def _material_options(project_data: ProjectDataModel):
        options = {"支撐": set(), "圍令": set()}
        for row in project_data.material_specs:
            usage = str(row.get("Usage", "") or "").strip()
            material_spec = str(row.get("Spec", "") or "").strip()
            if usage in options and material_spec:
                options[usage].add(material_spec)
        return options

    @staticmethod
    def _format_position(value) -> str:
        number = float(value)
        return str(int(number)) if number.is_integer() else f"{number:g}"


__all__ = [
    "ProjectDataValidator",
    "ProjectValidationReport",
    "ValidationIssue",
]
