"""Parse one member's complete editing draft without applying solver gates."""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field as dataclass_field
from typing import Callable, Mapping

from bracing_optimizer.domain.member_elevation import parse_elevation_m
from .project_data import (
    GEOMETRY_TABLES, TABLE_SPECS, ProjectDataModel,
    normalize_project_row, stage_support_jack_configuration,
    stage_support_required_joints,
)
from .project_validation import parse_position_list, STRUT_BRACE_LENGTH_FIELDS
from .input_issue_locations import LocatedText, located, error_locations
from .project_validation import ValidationIssue
from .member_input_validation import known_member_length, position_within_member


@dataclass(frozen=True)
class ParsedEngineeringDraft:
    row: dict
    elevation_mm: int | None
    errors: tuple[str, ...] = ()
    issues: tuple[ValidationIssue, ...] = dataclass_field(default=(), compare=False)

    @property
    def valid(self) -> bool:
        return not self.errors


def parse_engineering_draft(
    data: ProjectDataModel,
    table: str,
    baseline: Mapping,
    values: Mapping,
    elevation_text: str,
    *,
    field_label: Callable[[str, str], str] = lambda _table, field: field,
) -> ParsedEngineeringDraft:
    """Validate the final own row, preserving editable incomplete input.

    Shared contracts and solver readiness belong to project validation.  In
    particular, this function never invokes a builder or compares lane targets.
    """
    if table not in GEOMETRY_TABLES:
        raise ValueError("此編輯流程只接受圍令、支撐或斜撐。")
    row = normalize_project_row(table, baseline)
    errors: list[str] = []
    numeric = {"StartX", "StartY", "EndX", "EndY"}
    brace_fields = {name for name, _label in STRUT_BRACE_LENGTH_FIELDS}
    if table == "struts":
        numeric |= brace_fields
    for field in TABLE_SPECS[table]["columns"]:
        if field not in values or field in ("JackCount", "TargetJackRegions", "RequiredJoints"):
            continue
        raw = values[field]
        text = str(raw if raw is not None else "").strip()
        label = field_label(table, field)
        if field in numeric:
            # A pre-existing blank remains editable; clearing a filled numeric
            # field still follows the old local rejection policy.
            if not text and baseline.get(field, "") == "":
                row[field] = ""
                continue
            try:
                number = float(text)
                if not math.isfinite(number):
                    raise ValueError
                row[field] = int(number) if number.is_integer() else number
                if field in brace_fields and number < 0:
                    errors.append(located(f"{label}不可為負數。", field))
            except (ValueError, OverflowError):
                row[field] = text
                errors.append(located(f"{label}必須是有限數字。", field))
        elif field in ("ColumnPositions", "BeamPositions"):
            _positions, error = parse_position_list(text)
            row[field] = text.replace("，", ",")
            if error:
                errors.append(located(f"{label}格式錯誤：{error}。", field))
        else:
            row[field] = text

    length = known_member_length(row)
    if length is not None and length <= 0:
        errors.append(located("構件長度必須大於 0。", "StartX", "StartY", "EndX", "EndY"))
    if table == "struts":
        for field in ("ColumnPositions", "BeamPositions"):
            positions, error = parse_position_list(row[field])
            if error:
                continue
            for position in positions:
                limit = length if length is not None and length > 0 else None
                if not position_within_member(position, limit):
                    label = field_label(table, field)
                    errors.append(located(f"{label} {position:g} 不在 0 ~ {limit:g} mm 範圍內。"
                                  if limit is not None else f"{label}不可為負數。", field))

    id_field = TABLE_SPECS[table]["id_field"]
    old_id = str(baseline.get(id_field, "") or "").strip()
    new_id = str(row[id_field] or "").strip()
    if new_id != old_id:
        if not new_id:
            errors.append(located(f"{field_label(table, id_field)}不可空白。", id_field))
        elif any(str(item.get(id_field, "") or "").strip() == new_id for item in data.rows(table)):
            errors.append(located(f"{field_label(table, id_field)}「{new_id}」已存在。", id_field))
    if table in ("struts", "braces"):
        if row["FromWaler"] and row["FromWaler"] == row["ToWaler"]:
            errors.append(located("起點圍令與終點圍令不可相同。", "FromWaler", "ToWaler"))
    if table == "struts":
        try:
            row = stage_support_jack_configuration(
                row, values.get("JackCount", row["JackCount"]),
                values.get("TargetJackRegions", row["TargetJackRegions"]),
            )
        except ValueError as exc:
            errors.append(located(str(exc), "JackCount", "TargetJackRegions"))
        try:
            # No fallback to old geometry when coordinates are invalid.
            row = stage_support_required_joints(
                row, copy.deepcopy(values.get("RequiredJoints", row["RequiredJoints"])),
            )
        except ValueError as exc:
            errors.append(LocatedText(str(exc), error_locations(exc, "RequiredJoints")))
    elevation = None
    try:
        elevation = parse_elevation_m(elevation_text)
    except ValueError as exc:
        errors.append(located(f"中心高程：{exc}", "CenterElevation"))
    return ParsedEngineeringDraft(row, elevation, tuple(str(message) for message in errors), tuple(
        ValidationIssue("error", table, 0, str(message), locations=tuple(
            location.resolve(table, 0) for location in getattr(message, "locations", ())))
        for message in errors))
