"""Shared input schema and the single project-data model used by the Solver."""

from __future__ import annotations

import copy
import re
import math
from collections.abc import Mapping, Sequence
from typing import Any

from bracing_optimizer.domain.project_domain import ProjectDomainModel
from bracing_optimizer.domain.support_design import SupportDesignSettings
from bracing_optimizer.domain.member_design import MemberDesignSettings
from .auxiliary_design_members import AuxiliaryDesignMembers, auxiliary_members_from_data, validate_auxiliary_members
from bracing_optimizer.domain.support_jack_configuration import (
    canonical_jack_regions,
    DEFAULT_JACK_COUNT,
    DEFAULT_TARGET_JACK_REGIONS,
)
from bracing_optimizer.application.project_mapper import ProjectRowMapper
from bracing_optimizer.domain.support_required_joints import (
    RequiredJointSetting, empty_required_joint_data, required_joints_to_data,
    validate_required_joints, JACK_SIDES, RequiredJointInputError,
)


TABLE_SPECS = {
    "walers": {
        "id_field": "WalerID",
        "id_prefix": "W",
        "columns": (
            "WalerID",
            "SharedLayoutGroup",
            "StartX",
            "StartY",
            "EndX",
            "EndY",
            "material_spec",
            "Remark",
        ),
        "defaults": {
            "SharedLayoutGroup": "",
            "StartX": "",
            "StartY": "",
            "EndX": "",
            "EndY": "",
            "material_spec": "",
            "Remark": "",
        },
    },
    "struts": {
        "id_field": "StrutID",
        "id_prefix": "S",
        "columns": (
            "StrutID",
            "SharedLayoutGroup",
            "FromWaler",
            "ToWaler",
            "StartX",
            "StartY",
            "EndX",
            "EndY",
            "material_spec",
            "BeamPositions",
            "ColumnPositions",
            "AssociatedColumnIDs",
            "AssociatedBeamIDs",
            "FromBraceToWalerStartLen",
            "FromBraceToWalerEndLen",
            "ToBraceToWalerStartLen",
            "ToBraceToWalerEndLen",
            "JackCount",
            "TargetJackRegions",
            "RequiredJoints",
            "Zoning",
        ),
        "defaults": {
            "SharedLayoutGroup": "",
            "FromWaler": "",
            "ToWaler": "",
            "StartX": "",
            "StartY": "",
            "EndX": "",
            "EndY": "",
            "material_spec": "",
            "BeamPositions": "",
            "ColumnPositions": "",
            "AssociatedColumnIDs": "",
            "AssociatedBeamIDs": "",
            "FromBraceToWalerStartLen": 0,
            "FromBraceToWalerEndLen": 0,
            "ToBraceToWalerStartLen": 0,
            "ToBraceToWalerEndLen": 0,
            "JackCount": DEFAULT_JACK_COUNT,
            "TargetJackRegions": list(DEFAULT_TARGET_JACK_REGIONS),
            "RequiredJoints": empty_required_joint_data(),
            "Zoning": "",
        },
    },
    "braces": {
        "id_field": "BraceID",
        "id_prefix": "B",
        "columns": (
            "BraceID",
            "FromWaler",
            "ToWaler",
            "StartX",
            "StartY",
            "EndX",
            "EndY",
        ),
        "defaults": {
            "FromWaler": "",
            "ToWaler": "",
            "StartX": "",
            "StartY": "",
            "EndX": "",
            "EndY": "",
        },
    },
    "inventory": {
        "id_field": None,
        "id_prefix": None,
        "columns": ("ItemCode", "Spec", "Usage", "Length", "Qty"),
        "defaults": {
            "ItemCode": "",
            "Spec": "",
            "Usage": "支撐",
            "Length": "",
            "Qty": "",
        },
    },
    "material_specs": {
        "id_field": None,
        "id_prefix": None,
        "columns": ("Usage", "Spec"),
        "defaults": {
            "Usage": "支撐",
            "Spec": "",
        },
    },
}

TABLE_COLUMNS = {
    table_name: tuple(spec["columns"])
    for table_name, spec in TABLE_SPECS.items()
}
GEOMETRY_TABLES = ("walers", "struts", "braces")
PROJECT_SETTING_TABLES = ("inventory", "material_specs")
DEFAULT_MATERIAL_SPECS = (
    {"Usage": "圍令", "Spec": "RC"},
    {"Usage": "圍令", "Spec": "H300x300"},
    {"Usage": "圍令", "Spec": "H350x350"},
    {"Usage": "圍令", "Spec": "H400x400"},
    {"Usage": "圍令", "Spec": "H400x408"},
    {"Usage": "圍令", "Spec": "H414x405"},
    {"Usage": "圍令", "Spec": "H428x407"},
    {"Usage": "圍令", "Spec": "H458x417"},
    {"Usage": "支撐", "Spec": "H300x300"},
    {"Usage": "支撐", "Spec": "H350x350"},
    {"Usage": "支撐", "Spec": "H400x400"},
    {"Usage": "支撐", "Spec": "H400x408"},
    {"Usage": "支撐", "Spec": "H414x405"},
    {"Usage": "支撐", "Spec": "H428x407"},
    {"Usage": "支撐", "Spec": "H458x417"},
)

REQUIRED_RC_SPEC = {"Usage": "圍令", "Spec": "RC"}


def next_identifier(
    rows: Sequence[Mapping[str, Any]],
    id_field: str,
    prefix: str,
) -> str:
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$", re.IGNORECASE)
    numbers = []
    for row in rows:
        match = pattern.fullmatch(str(row.get(id_field, "")).strip())
        if match:
            numbers.append(int(match.group(1)))
    return f"{prefix}{max(numbers, default=0) + 1}"


def build_input_row(
    table_name: str,
    values: Mapping[str, Any],
    existing_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    spec = TABLE_SPECS[table_name]
    row = copy.deepcopy(spec["defaults"])
    id_field = spec["id_field"]
    if id_field is not None:
        row[id_field] = next_identifier(
            existing_rows,
            id_field,
            spec["id_prefix"],
        )
    for column in spec["columns"]:
        if column != id_field and column in values:
            row[column] = copy.deepcopy(values[column])
    return {column: row.get(column, "") for column in spec["columns"]}


def normalize_project_row(
    table_name: str,
    source: Mapping[str, Any],
) -> dict[str, Any]:
    if table_name not in TABLE_SPECS:
        raise ValueError(f"不支援的資料表：{table_name}")
    if not isinstance(source, Mapping):
        raise ValueError(f"{table_name} 的資料列必須是物件。")
    spec = TABLE_SPECS[table_name]
    normalized = copy.deepcopy(dict(source))
    for column in spec["columns"]:
        normalized.setdefault(column, copy.deepcopy(spec["defaults"].get(column, "")))
    return {
        column: normalized.get(column, copy.deepcopy(spec["defaults"].get(column, "")))
        for column in spec["columns"]
    }


def stage_support_jack_configuration(
    row: Mapping[str, Any],
    jack_count: int,
    target_regions: Sequence[int],
) -> dict[str, Any]:
    """Return one complete canonical draft without mutating the input row."""

    regions = canonical_jack_regions(jack_count, target_regions)
    draft = copy.deepcopy(dict(row))
    draft.update(JackCount=jack_count, TargetJackRegions=list(regions))
    return normalize_project_row("struts", draft)


def stage_support_required_joints(
    row: Mapping[str, Any], slots: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Parse and adopt all three UI slots atomically; no geometry is invented."""
    if not isinstance(slots, (list, tuple)) or len(slots) != 3:
        raise ValueError("請完整提供三組斷點設定。")
    settings = []
    for slot, values in enumerate(slots, start=1):
        if not isinstance(values, Mapping) or set(values) != {"position", "jack_side"}:
            raise RequiredJointInputError(f"斷點 {slot} 欄位不完整。", (slot - 1,))
        side = values["jack_side"]
        if side == "":
            side = "any"
        if not isinstance(side, str) or side not in JACK_SIDES:
            raise RequiredJointInputError(f"斷點 {slot} 的 Jack 側別不合法。", (slot - 1,), "jack_side")
        raw = values["position"]
        if raw is None or isinstance(raw, str) and not raw.strip():
            settings.append(RequiredJointSetting())
            continue
        if type(raw) is int:
            position = raw
        elif isinstance(raw, str) and re.fullmatch(r"[0-9]+", raw.strip()):
            position = int(raw.strip())
        else:
            raise RequiredJointInputError(f"斷點 {slot} 請輸入單一正整數 mm。", (slot - 1,), "position")
        try:
            settings.append(RequiredJointSetting(position, side))
        except RequiredJointInputError as exc:
            raise RequiredJointInputError(str(exc), (slot - 1,), exc.subfield) from exc
    length = None
    try:
        coordinates = [float(row[key]) for key in ("StartX", "StartY", "EndX", "EndY")]
        if all(math.isfinite(value) for value in coordinates):
            raw_length = math.hypot(coordinates[2] - coordinates[0], coordinates[3] - coordinates[1])
            if raw_length > 0 and round(raw_length) > 0:
                length = int(round(raw_length))
    except (ValueError, TypeError, KeyError, OverflowError):
        pass
    settings = validate_required_joints(settings, total_length=length)
    draft = copy.deepcopy(dict(row))
    draft["RequiredJoints"] = required_joints_to_data(settings)
    return normalize_project_row("struts", draft)


def ensure_required_material_specs(
    rows: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    normalized = [normalize_project_row("material_specs", row) for row in rows]
    has_rc = any(
        str(row.get("Usage", "") or "").strip() == REQUIRED_RC_SPEC["Usage"]
        and str(row.get("Spec", "") or "").strip().upper() == "RC"
        for row in normalized
    )
    if not has_rc:
        normalized.insert(0, copy.deepcopy(REQUIRED_RC_SPEC))
    return normalized


class ProjectDataModel:
    """Own the Solver's only mutable copy of all input tables."""

    def __init__(
        self,
        *,
        walers: Sequence[Mapping[str, Any]] = (),
        struts: Sequence[Mapping[str, Any]] = (),
        braces: Sequence[Mapping[str, Any]] = (),
        inventory: Sequence[Mapping[str, Any]] = (),
        material_specs: Sequence[Mapping[str, Any]] = DEFAULT_MATERIAL_SPECS,
        member_elevations: Mapping[str, Any] | None = None,
        engineering_constraint_sources: Mapping[str, Any] | None = None,
        support_design_settings: SupportDesignSettings | MemberDesignSettings | Mapping[str, Any] | None = None,
        auxiliary_design_members: AuxiliaryDesignMembers | Mapping[str, Any] | None = None,
    ) -> None:
        self.walers: list[dict[str, Any]] = []
        self.struts: list[dict[str, Any]] = []
        self.braces: list[dict[str, Any]] = []
        self.inventory: list[dict[str, Any]] = []
        self.material_specs: list[dict[str, Any]] = []
        self.replace_table("walers", walers)
        self.replace_table("struts", struts)
        self.replace_table("braces", braces)
        self.replace_table("inventory", inventory)
        self.replace_table("material_specs", material_specs)
        from .member_elevations import empty_member_elevations, validate_member_elevations
        self.member_elevations = validate_member_elevations(
            empty_member_elevations() if member_elevations is None else member_elevations,
            self.geometry_rows(),
        )
        from .engineering_constraints import validate_constraint_sources
        self.engineering_constraint_sources = (None if engineering_constraint_sources is None else
            validate_constraint_sources(engineering_constraint_sources, self.geometry_rows()))
        from .support_design_settings import SupportDesignSettings, settings_from_data
        from bracing_optimizer.domain.member_design import MemberDesignSettings
        self.support_design_settings = (support_design_settings if isinstance(support_design_settings, (SupportDesignSettings, MemberDesignSettings))
            else None if support_design_settings is None else settings_from_data(support_design_settings))
        self.auxiliary_design_members = (auxiliary_design_members if isinstance(auxiliary_design_members, AuxiliaryDesignMembers)
            else AuxiliaryDesignMembers() if auxiliary_design_members is None else auxiliary_members_from_data(auxiliary_design_members))
        if auxiliary_design_members is not None:
            self.validate_auxiliary_design_members()
        self.validate_support_design_settings()

    @classmethod
    def new_project(
        cls, *, inventory: Sequence[Mapping[str, Any]] = (),
        material_specs: Sequence[Mapping[str, Any]] = DEFAULT_MATERIAL_SPECS,
    ) -> "ProjectDataModel":
        """Create empty v2 explicitly; generic construction and load stay legacy."""
        return cls(inventory=inventory, material_specs=material_specs,
                   support_design_settings=MemberDesignSettings())

    def validate_support_design_settings(self) -> None:
        from .support_design_settings import SupportDesignSettings, validate_settings_projection
        from bracing_optimizer.domain.member_design import MemberDesignSettings
        if self.support_design_settings is not None:
            if not isinstance(self.support_design_settings, (SupportDesignSettings, MemberDesignSettings)):
                raise ValueError("設計分區設定必須使用已驗證的不可變 state。")
            if isinstance(self.support_design_settings, MemberDesignSettings):
                from .member_design_projection import validate_design_projection
                validate_design_projection(self)
            else:
                validate_settings_projection(self.support_design_settings, self.struts, self.material_specs)

    def validate_auxiliary_design_members(self) -> None:
        validate_auxiliary_members(self.auxiliary_design_members, self.engineering_constraint_sources)

    @property
    def uses_member_design(self) -> bool:
        return isinstance(self.support_design_settings, MemberDesignSettings)

    @classmethod
    def from_case_data(
        cls,
        input_data: Mapping[str, Any],
        *,
        default_inventory: Sequence[Mapping[str, Any]] = (),
        member_elevations: Mapping[str, Any] | None = None,
        engineering_constraint_sources: Mapping[str, Any] | None = None,
        support_design_settings: SupportDesignSettings | MemberDesignSettings | Mapping[str, Any] | None = None,
        auxiliary_design_members: AuxiliaryDesignMembers | Mapping[str, Any] | None = None,
    ) -> "ProjectDataModel":
        """Build a complete project model from one persisted input payload."""

        if not isinstance(input_data, Mapping):
            raise ValueError("input_data 必須是物件。")
        return cls(
            walers=input_data.get("walers", ()),
            struts=input_data.get("struts", ()),
            braces=input_data.get("braces", ()),
            inventory=input_data.get("inventory", default_inventory),
            material_specs=input_data.get(
                "material_specs",
                DEFAULT_MATERIAL_SPECS,
            ),
            member_elevations=member_elevations,
            engineering_constraint_sources=engineering_constraint_sources,
            support_design_settings=support_design_settings,
            auxiliary_design_members=auxiliary_design_members,
        )

    def rows(self, table_name: str) -> list[dict[str, Any]]:
        if table_name not in TABLE_SPECS:
            raise ValueError(f"不支援的資料表：{table_name}")
        return getattr(self, table_name)

    def replace_table(
        self,
        table_name: str,
        rows: Sequence[Mapping[str, Any]],
    ) -> None:
        if not isinstance(rows, Sequence) or isinstance(rows, (str, bytes)):
            raise ValueError(f"{table_name} 必須是資料列陣列。")
        normalized = [normalize_project_row(table_name, row) for row in rows]
        if table_name == "material_specs":
            normalized = ensure_required_material_specs(normalized)
        previous_rows = self.rows(table_name)
        setattr(self, table_name, normalized)
        # Explicit whole-table replacement retires removed IDs only. Unknown
        # metadata references already present remain visible to save validation.
        if table_name in GEOMETRY_TABLES and hasattr(self, "member_elevations"):
            from .member_elevations import ID_FIELDS
            field = ID_FIELDS[table_name]
            before_ids = {str(row.get(field, "")).strip() for row in previous_rows}
            after_ids = {str(row.get(field, "")).strip() for row in normalized}
            for identifier in before_ids - after_ids:
                self.member_elevations[table_name].pop(identifier, None)
                from .engineering_constraints import sync_constraint_references
                sync_constraint_references(self, table_name, identifier)
                from .member_design_projection import sync_design_member_reference
                sync_design_member_reference(self, table_name, identifier)
            if table_name == 'struts':
                from .engineering_constraints import mark_constraint_fields_manual, CONSTRAINT_FIELDS
                for row in normalized:
                    mark_constraint_fields_manual(self, str(row.get('StrutID', '')).strip(),
                        {key: row[key] for key in CONSTRAINT_FIELDS})

    def replace_row(
        self,
        table_name: str,
        index: int,
        row: Mapping[str, Any],
    ) -> dict[str, Any]:
        """Normalize and replace one row while preserving the owned table list."""

        rows = self.rows(table_name)
        if not 0 <= index < len(rows):
            raise IndexError(f"{table_name} 資料列索引超出範圍：{index}")
        normalized = normalize_project_row(table_name, row)
        if table_name in GEOMETRY_TABLES and isinstance(self.support_design_settings, MemberDesignSettings):
            from .member_design_projection import stage_design_row_replace
            staged = stage_design_row_replace(self, table_name, index, normalized)
            for name in GEOMETRY_TABLES:
                self.rows(name)[:] = staged.rows(name)
            for name, value in staged.__dict__.items():
                if name not in GEOMETRY_TABLES:
                    setattr(self, name, value)
            return self.rows(table_name)[index]
        if table_name in GEOMETRY_TABLES:
            from .member_elevations import ID_FIELDS
            field = ID_FIELDS[table_name]
            old_id = str(rows[index].get(field, "")).strip()
            new_id = str(normalized.get(field, "")).strip()
            if old_id != new_id and hasattr(self, "member_elevations"):
                self.rename_elevation_id(table_name, old_id, new_id)
        pending = getattr(self, "_new_member_elevation_rows", ())
        was_new = any(table == table_name and original is rows[index] for table, original in pending)
        if was_new:
            self._new_member_elevation_rows = [(table, original) for table, original in pending
                                               if not (table == table_name and original is rows[index])]
        rows[index] = normalized
        if table_name == 'struts':
            from .engineering_constraints import mark_constraint_fields_manual, CONSTRAINT_FIELDS
            mark_constraint_fields_manual(self, str(normalized.get('StrutID', '')).strip(),
                {key: normalized[key] for key in CONSTRAINT_FIELDS})
        if was_new:
            self.initialize_new_member_elevation(table_name, normalized)
        return normalized

    def initialize_new_member_elevation(self, table_name: str, row: dict[str, Any]) -> None:
        """Explicit creation boundary; never called by load or generic mapping.

        Main initially adds a row without an ID. Keep that exact row's creation
        fact in memory until its ID is entered; do not infer it from a row index
        or from missing elevation metadata in an existing Project.
        """
        if table_name not in GEOMETRY_TABLES:
            return
        if isinstance(self.support_design_settings, MemberDesignSettings):
            from .member_design_projection import apply_design_projection
            apply_design_projection(self, self.support_design_settings)
            return
        from .member_elevations import ID_FIELDS
        from bracing_optimizer.domain.member_elevation import DEFAULT_NEW_MEMBER_ELEVATION_MM
        identifier = str(row.get(ID_FIELDS[table_name], "") or "").strip()
        if identifier:
            self.member_elevations[table_name].setdefault(identifier, DEFAULT_NEW_MEMBER_ELEVATION_MM)
        else:
            pending = getattr(self, "_new_member_elevation_rows", [])
            if not any(table == table_name and original is row for table, original in pending):
                self._new_member_elevation_rows = [*pending, (table_name, row)]

    def validate_member_elevations(self) -> None:
        from .member_elevations import validate_member_elevations
        validate_member_elevations(self.member_elevations, {table: self.rows(table) for table in GEOMETRY_TABLES})

    def validate_engineering_constraint_sources(self) -> None:
        from .engineering_constraints import EngineeringConstraintSources, validate_constraint_sources
        state = self.engineering_constraint_sources
        if state is not None:
            if not isinstance(state, EngineeringConstraintSources):
                raise ValueError('限制來源必須使用已驗證的 typed state。')
            validate_constraint_sources(state.to_data(), {table: self.rows(table) for table in GEOMETRY_TABLES})

    def rename_elevation_id(self, table_name: str, old_id: str, new_id: str) -> None:
        """Transfer only one explicitly renamed row, never infer identity."""
        from .member_elevations import ID_FIELDS
        if not new_id or any(str(row.get(ID_FIELDS[table_name], "")).strip() == new_id
                             for row in self.rows(table_name)):
            raise ValueError(f"{table_name} 的新 ID 空白或重複：{new_id}")
        values = self.member_elevations[table_name]
        if new_id in values:
            raise ValueError(f"高程已有無法安全覆蓋的引用：{table_name}/{new_id}")
        if old_id in values:
            values[new_id] = values.pop(old_id)
        from .engineering_constraints import sync_constraint_references
        sync_constraint_references(self, table_name, old_id, new_id)
        from .member_design_projection import sync_design_member_reference
        sync_design_member_reference(self, table_name, old_id, new_id)

    def delete_member_elevation(self, table_name: str, identifier: str) -> None:
        if table_name in GEOMETRY_TABLES:
            self.member_elevations[table_name].pop(identifier, None)
            from .engineering_constraints import sync_constraint_references
            sync_constraint_references(self, table_name, identifier)
            from .member_design_projection import sync_design_member_reference
            sync_design_member_reference(self, table_name, identifier)

    def geometry_rows(self) -> dict[str, list[dict[str, Any]]]:
        return {
            table_name: copy.deepcopy(self.rows(table_name))
            for table_name in GEOMETRY_TABLES
        }

    def to_domain(self, *, strict: bool = True) -> ProjectDomainModel:
        return ProjectRowMapper.project(
            walers=self.walers,
            struts=self.struts,
            braces=self.braces,
            strict=strict,
        )

    def to_case_data(self) -> dict[str, list[dict[str, Any]]]:
        return {
            table_name: copy.deepcopy(self.rows(table_name))
            for table_name in (*GEOMETRY_TABLES, *PROJECT_SETTING_TABLES)
        }


__all__ = [
    "GEOMETRY_TABLES",
    "PROJECT_SETTING_TABLES",
    "DEFAULT_MATERIAL_SPECS",
    "REQUIRED_RC_SPEC",
    "TABLE_COLUMNS",
    "TABLE_SPECS",
    "ProjectDataModel",
    "build_input_row",
    "next_identifier",
    "normalize_project_row",
    "stage_support_jack_configuration",
    "stage_support_required_joints",
    "ensure_required_material_specs",
]
