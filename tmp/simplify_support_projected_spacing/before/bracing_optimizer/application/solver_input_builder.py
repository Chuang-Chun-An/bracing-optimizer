"""Build GUI-independent Solver inputs from normalized project data.

The builders in this module are read-only adapters.  They translate the
project model's geometry and inventory rows into application-level Solver
problems without mutating the project or depending on Tkinter.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from collections import Counter
from functools import cmp_to_key
import math
from typing import Mapping, Sequence

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_mapper import ProjectDomainMappingError
from bracing_optimizer.algorithms import support
from bracing_optimizer.domain.project_domain import Point, ProjectDomainModel, Strut
from bracing_optimizer.domain.support_adjacency import (
    LENGTH_TOLERANCE_MM,
    SupportGeometryIssue,
    build_axis_fact,
    project_support_units,
    validate_support_axes,
    validate_support_orientation,
)
from bracing_optimizer.domain.support_common_regions import (
    SupportLongitudinalFrame, SupportCommonRegionError, build_longitudinal_frame,
    SupportCommonRegions, SupportColumnSource, SupportTargetMapping, build_common_regions,
    expression_order,
)
from bracing_optimizer.domain.support_projection_numeric import ProjectionNumericUnresolved, certified_compare, expression


UNLIMITED_INVENTORY_QTY = 99
SUPPORT_USAGE = "支撐"
WALER_USAGE = "圍令"
SUPPORT_STATION_DEDUP_TOLERANCE_MM = 1.0


class SolverInputBuildError(ValueError):
    """Raised when project rows cannot form a valid Solver input."""

    def __init__(
        self,
        issues: Sequence[str],
        *,
        geometry_issues: Sequence[SupportGeometryIssue] = (),
    ):
        self.issues = tuple(str(issue) for issue in issues if str(issue).strip())
        self.geometry_issues = tuple(geometry_issues)
        super().__init__("\n".join(self.issues))

    def to_diagnostics(self) -> dict[str, object]:
        """Return JSON-safe, pre-Phase-2 validation diagnostics."""

        return {
            "solver_type": "support",
            "search_status": "validation_failed",
            "legal_solution_found": False,
            "phase2_executed": False,
            "validation_issues": [
                {
                    "code": issue.code,
                    "zoning": issue.zoning,
                    "member_ids": list(issue.member_ids),
                    "unit_ids": list(issue.unit_ids),
                    "actual_value": issue.actual_value,
                    "tolerance": issue.tolerance,
                    **({"facts": issue.facts} if issue.facts is not None else {}),
                    **({
                        "member_directions": [list(item) for item in issue.member_directions],
                        "member_waler_pairs": [list(item) for item in issue.member_waler_pairs],
                    } if issue.member_directions else {}),
                }
                for issue in self.geometry_issues
            ],
        }


def format_support_input_build_error(error: SolverInputBuildError) -> str:
    """Format Application validation without duplicating geometry rules."""

    if error.geometry_issues:
        return "Zoning 幾何驗證失敗（未進入 Phase 2）：\n" + str(error)
    return str(error)


@dataclass(frozen=True)
class SupportZoneInput:
    """Prepared engineering problem for every support in one zoning."""

    zoning: str
    configs: tuple[support.SupportConfig, ...]
    adjacency_contract: "SupportAdjacencyContract | None" = None

    @property
    def units(self) -> tuple["SupportOptimizationUnit", ...]:
        if self.adjacency_contract is not None:
            return self.adjacency_contract.ordered_units
        raise SolverInputBuildError(
            ("SupportZoneInput 缺少 geometry-based adjacency contract，"
             "不得以 config input order 推導相鄰關係。",)
        )


@dataclass(frozen=True)
class SupportOptimizationUnit:
    """One Phase 2 position: one strut, or two struts sharing a layout."""

    unit_id: str
    configs: tuple[support.SupportConfig, ...]
    require_shared_layout: bool = False
    member_ids: tuple[str, ...] = ()
    representative_position: tuple[float, float] | None = None
    projection: float | None = None
    mapped_target_regions: tuple[int,...] = ()


@dataclass(frozen=True)
class SupportAdjacencyPair:
    first_unit_id: str
    second_unit_id: str


@dataclass(frozen=True)
class SupportAdjacencyContract:
    """Transient geometry ordering consumed by Support Phase 2."""

    zoning: str
    common_direction: tuple[float, float]
    row_direction: tuple[float, float]
    ordered_units: tuple[SupportOptimizationUnit, ...]
    pairs: tuple[SupportAdjacencyPair, ...]
    common_frame: SupportLongitudinalFrame | None = None
    common_regions: SupportCommonRegions | None = None
    target_mappings: tuple[SupportTargetMapping,...] = ()


@dataclass(frozen=True)
class WalerProblemInput:
    """Prepared Waler problem used by both its dialog and optimization use case."""

    waler_id: str
    start_point: tuple[float, float]
    end_point: tuple[float, float]
    total_length: int
    forbidden_points: tuple[int, ...]
    material_spec: str
    stock_items: tuple[dict[str, object], ...]
    purchasable_lengths: tuple[int, ...]


def to_number(value):
    """Return a finite number, or ``None`` for blank/invalid input."""

    if isinstance(value, (int, float)):
        number = float(value)
    elif value is None:
        return None
    else:
        text = str(value).strip()
        if not text:
            return None
        try:
            number = float(text)
        except ValueError:
            return None
    if not math.isfinite(number):
        return None
    return int(number) if number.is_integer() else number


def line_length(x1, y1, x2, y2) -> float:
    return math.hypot(x2 - x1, y2 - y1)


def parse_position_list(value) -> tuple[list[int | float], str | None]:
    """Parse the current comma-separated position format without mutation."""

    if value is None:
        return [], None
    text = str(value).strip().replace("，", ",")
    if not text:
        return [], None
    parts = text.split(",")
    if any(not part.strip() for part in parts):
        return [], "位置清單中有空白項目"

    positions = []
    for part in parts:
        token = part.strip()
        number = to_number(token)
        if number is None:
            return [], f"{token} 不是有效數字"
        positions.append(number)
    return positions, None


def project_point_onto_segment(
    start_point: tuple[float, float],
    end_point: tuple[float, float],
    point: tuple[float, float],
    *,
    tolerance: float = 1e-6,
) -> int | None:
    """Return distance from segment start when ``point`` lies on the segment."""

    wx1, wy1 = start_point
    wx2, wy2 = end_point
    px, py = point
    segment_length = line_length(wx1, wy1, wx2, wy2)
    if segment_length <= 0:
        return None
    dx = wx2 - wx1
    dy = wy2 - wy1
    projection = ((px - wx1) * dx + (py - wy1) * dy) / segment_length
    distance_to_line = abs(dx * (wy1 - py) - dy * (wx1 - px)) / segment_length
    if distance_to_line > tolerance:
        return None
    if projection < -tolerance or projection - segment_length > tolerance:
        return None
    return int(round(projection))


class InventoryLookup:
    """Query an in-memory snapshot of normalized project inventory rows."""

    def __init__(self, rows: Sequence[Mapping[str, object]]):
        self._rows = tuple(dict(row) for row in rows)

    def _rows_for(self, material_spec: str, usage: str):
        spec_key = str(material_spec or "").strip().casefold()
        usage_key = str(usage or "").strip().casefold()
        if not spec_key:
            return []
        return [
            row
            for row in self._rows
            if str(row.get("Spec", "") or "").strip().casefold() == spec_key
            and str(row.get("Usage", "") or "").strip().casefold() == usage_key
        ]

    def purchasable_lengths(
        self,
        material_spec: str = "",
        usage: str = "",
    ) -> list[int]:
        material_spec = str(material_spec or "").strip()
        usage_key = str(usage or "").strip().casefold()
        rows = (
            self._rows_for(material_spec, usage)
            if material_spec
            else [
                row
                for row in self._rows
                if not usage_key
                or str(row.get("Usage", "") or "").strip().casefold()
                in ("", usage_key)
            ]
        )
        lengths = set()
        for row in rows:
            length = to_number(row.get("Length"))
            if length is None or length <= 0:
                continue
            lengths.add(int(round(length)))
        if not lengths and not material_spec:
            return list(support.STEEL_LENGTHS)
        return sorted(lengths)

    def stock_items(
        self,
        material_spec: str = "",
        usage: str = "",
    ) -> list[dict[str, object]]:
        material_spec = str(material_spec or "").strip()
        if not material_spec:
            return [
                {
                    "id": f"UNLIMITED-{length}",
                    "length": length,
                    "qty": UNLIMITED_INVENTORY_QTY,
                }
                for length in self.purchasable_lengths("", usage)
            ]

        stock_items = []
        for index, row in enumerate(self._rows_for(material_spec, usage), start=1):
            length = to_number(row.get("Length"))
            quantity = to_number(row.get("Qty"))
            if length is None or quantity is None or quantity <= 0:
                continue
            stock_items.append({
                "id": str(row.get("ItemCode", "") or "").strip()
                or f"{material_spec}-{length}-{index}",
                "length": length,
                "qty": quantity,
            })
        return stock_items

    def quantity(self, material_spec: str, usage: str, length: int) -> int | float:
        material_spec = str(material_spec or "").strip()
        if not material_spec:
            return UNLIMITED_INVENTORY_QTY
        target_length = int(round(length))
        total = 0
        for row in self._rows_for(material_spec, usage):
            row_length = to_number(row.get("Length"))
            quantity = to_number(row.get("Qty"))
            if row_length is None or quantity is None or quantity < 0:
                continue
            if int(round(row_length)) == target_length:
                total += quantity
        return total


class SupportInputBuilder:
    """Translate project strut rows into immutable zoning input containers."""

    def build_zone(
        self,
        project_data: ProjectDataModel,
        zoning: str,
        *,
        automatic_targets: bool = True,
    ) -> SupportZoneInput:
        normalized_zoning = str(zoning or "").strip()
        try:
            domain = project_data.to_domain(strict=True)
        except ProjectDomainMappingError as exc:
            raise SolverInputBuildError(exc.issues) from exc
        zoning_struts = tuple(
            strut for strut in domain.struts
            if strut.zoning == normalized_zoning
        )
        missing_geometry = [
            f"支撐 {strut.id or '<未命名>'} 缺少有效長度或完整座標"
            for strut in zoning_struts
            if strut.axis is None
        ]
        if missing_geometry:
            raise SolverInputBuildError(missing_geometry)
        geometry = validate_support_axes(
            (
                build_axis_fact(strut.id, strut.axis)
                for strut in zoning_struts
                if strut.axis is not None
            ),
            zoning=normalized_zoning,
        )
        if geometry.issues:
            raise _geometry_build_error(geometry.issues)
        orientation_issues = validate_support_orientation(
            geometry, zoning=normalized_zoning,
        )
        if orientation_issues:
            waler_pairs = tuple(sorted(
                (strut.id, strut.from_waler_id, strut.to_waler_id)
                for strut in zoning_struts
            ))
            raise _geometry_build_error(tuple(
                replace(issue, member_waler_pairs=waler_pairs)
                for issue in orientation_issues
            ))
        contract = self._build_adjacency_contract(
            domain,
            zoning_struts,
            normalized_zoning,
            tuple(self._build_configs(project_data, normalized_zoning)),
            automatic_targets=automatic_targets,
        )
        return SupportZoneInput(
            zoning=normalized_zoning,
            configs=tuple(
                config
                for unit in contract.ordered_units
                for config in unit.configs
            ),
            adjacency_contract=contract,
        )

    def build_geometry_zone(self, project_data: ProjectDataModel, zoning: str) -> SupportZoneInput:
        """Manual/analysis share geometry without automatic target restrictions."""
        return self.build_zone(project_data,zoning,automatic_targets=False)

    @staticmethod
    def validate_zone_orientation(project_data: ProjectDataModel,zoning: str) -> None:
        """Keep the established signed-direction guard on snapshot/no-op views.

        Does not construct common planes, map targets or upgrade assessment.
        """
        try:
            members=tuple(item for item in project_data.to_domain(strict=True).struts if item.zoning==zoning)
        except ProjectDomainMappingError as exc:
            raise SolverInputBuildError(exc.issues) from exc
        if any(item.axis is None for item in members):
            raise SolverInputBuildError((f"分區 {zoning} 支撐缺少完整幾何",))
        geometry=validate_support_axes((build_axis_fact(item.id,item.axis) for item in members),zoning=zoning)
        if geometry.issues:
            raise _geometry_build_error(geometry.issues)
        issues=validate_support_orientation(geometry,zoning=zoning)
        if issues:
            walers=tuple(sorted((item.id,item.from_waler_id,item.to_waler_id) for item in members))
            raise _geometry_build_error(tuple(replace(issue,member_waler_pairs=walers) for issue in issues))

    @staticmethod
    def _build_adjacency_contract(
        domain: ProjectDomainModel,
        zoning_struts: Sequence[Strut],
        zoning: str,
        configs: Sequence[support.SupportConfig],
        *,
        automatic_targets: bool = True,
    ) -> SupportAdjacencyContract:
        axes = []
        missing_geometry_issues = []
        for strut in zoning_struts:
            if strut.axis is None:
                missing_geometry_issues.append(
                    f"支撐 {strut.id or '<未命名>'} 缺少有效長度或完整座標"
                )
                continue
            axes.append(build_axis_fact(strut.id, strut.axis))
        if missing_geometry_issues:
            raise SolverInputBuildError(missing_geometry_issues)

        direction = validate_support_axes(axes, zoning=zoning)
        if direction.issues:
            raise _geometry_build_error(direction.issues)
        if direction.common_direction is None or direction.row_direction is None:
            raise SolverInputBuildError((f"分區 {zoning} 沒有可用的支撐幾何",))

        configs_by_id = {config.support_id: config for config in configs}
        axes_by_id = {fact.member_id: fact for fact in axes}
        grouped_struts: dict[str, list[Strut]] = {}
        for strut in zoning_struts:
            group_id = str(strut.shared_layout_group or "").strip()
            key = f"group:{group_id}" if group_id else f"support:{strut.id}"
            grouped_struts.setdefault(key, []).append(strut)

        draft_units = []
        projection_inputs = []
        for key, members in grouped_struts.items():
            if members[0].shared_layout_group:
                shared_geometry = validate_support_axes(
                    (axes_by_id[item.id] for item in members), zoning=zoning,
                    length_tolerance_mm=LENGTH_TOLERANCE_MM,
                )
                if shared_geometry.issues:
                    raise _geometry_build_error(shared_geometry.issues)
            member_ids = tuple(sorted(member.id for member in members))
            member_configs = tuple(configs_by_id[item] for item in member_ids)
            midpoints = [axes_by_id[item].midpoint for item in member_ids]
            representative = Point(
                sum(point.x for point in midpoints) / len(midpoints),
                sum(point.y for point in midpoints) / len(midpoints),
            )
            group_id = str(members[0].shared_layout_group or "").strip()
            unit_id = group_id if group_id else members[0].id
            draft_units.append((
                key,
                SupportOptimizationUnit(
                    unit_id=unit_id,
                    configs=member_configs,
                    require_shared_layout=bool(group_id),
                    member_ids=member_ids,
                    representative_position=representative.as_tuple(),
                ),
            ))
            projection_inputs.append((key, member_ids, representative))

        projection = project_support_units(
            projection_inputs,
            direction.row_direction,
            zoning=zoning,
        )
        if projection.issues:
            raise _geometry_build_error(projection.issues)

        unit_by_key = dict(draft_units)
        ordered_units = tuple(
            replace(
                unit_by_key[fact.unit_id],
                projection=fact.projection,
            )
            for fact in projection.projections
        )
        pairs = tuple(
            SupportAdjacencyPair(first.unit_id, second.unit_id)
            for first, second in zip(ordered_units, ordered_units[1:])
        )
        try:
            frame = build_longitudinal_frame(tuple(axes))
            common, mappings, ordered_units = _build_common_geometry(
                frame,zoning_struts,ordered_units,automatic_targets=automatic_targets,
            )
        except SupportCommonRegionError as exc:
            labels = {
                "ZONING_NO_COMMON_OVERLAP":"所有支撐沒有共同正長重疊區段",
                "COMMON_COLUMN_ALIGNMENT_AMBIGUOUS":"柱列鏈式匹配無法形成唯一共同柱列",
                "COMMON_COLUMN_SOURCE_UNRESOLVED":"合併柱位缺少可追溯的實際來源",
                "TARGET_COMMON_REGION_UNRESOLVED":"局部目標無法唯一對應共同區域",
                "SHARED_TARGET_COMMON_REGIONS_INCONSISTENT":"雙路支撐的共同目標不一致",
                "ZONING_TARGET_REGIONS_INCONSISTENT":"分組共同目標的區域／重複個數不一致",
            }
            raise SolverInputBuildError((f"分區 {zoning}，支撐 {', '.join(exc.member_ids)}："
                f"{labels.get(exc.code,exc.code)}。{exc.facts}；請修正設定，求解未執行。",), geometry_issues=(SupportGeometryIssue(
                exc.code,zoning,exc.member_ids,
                facts=exc.facts,
            ),)) from exc
        except ProjectionNumericUnresolved as exc:
            raise SolverInputBuildError((f"{zoning}: {exc.code}; {exc.outcome}",),
                geometry_issues=(SupportGeometryIssue(exc.code,zoning,tuple(axes_by_id)),)) from exc
        return SupportAdjacencyContract(
            zoning=zoning,
            common_direction=direction.common_direction,
            row_direction=direction.row_direction,
            ordered_units=ordered_units,
            pairs=pairs,
            common_frame=frame,
            common_regions=common,
            target_mappings=mappings,
        )

    def build_all(self, project_data: ProjectDataModel) -> tuple[support.SupportConfig, ...]:
        return tuple(self._build_configs(project_data, None))

    def build_one(
        self,
        project_data: ProjectDataModel,
        support_id: str,
    ) -> support.SupportConfig | None:
        target_id = str(support_id or "").strip()
        return next(
            (
                config
                for config in self._build_configs(project_data, None)
                if str(config.support_id).strip() == target_id
            ),
            None,
        )

    @staticmethod
    def _build_configs(
        project_data: ProjectDataModel,
        zoning: str | None,
    ) -> list[support.SupportConfig]:
        try:
            domain = project_data.to_domain(strict=True)
        except ProjectDomainMappingError as exc:
            raise SolverInputBuildError(exc.issues) from exc
        lookup = InventoryLookup(project_data.inventory)
        waler_type_by_id = {
            waler.id: support.normalize_waler_type(waler.material_spec)
            for waler in domain.walers
            if waler.id
        }
        configs = []
        issues = []
        for strut in domain.struts:
            if zoning is not None and strut.zoning != zoning:
                continue

            support_id = strut.id
            if strut.axis is None:
                issues.append(
                    f"支撐 {support_id or '<未命名>'} 缺少有效長度或完整座標"
                )
                continue
            total_length = strut.axis.length
            if total_length <= 0:
                issues.append(f"支撐 {support_id or '<未命名>'} 長度必須大於 0")
                continue
            group_id = str(strut.shared_layout_group or "").strip()
            pile_centers = [
                int(round(value)) for value in strut.column_positions
            ]
            waler_centers = [
                int(round(value)) for value in strut.beam_positions
            ]
            from_waler_type = waler_type_by_id.get(
                strut.from_waler_id,
                "Steel",
            )
            to_waler_type = waler_type_by_id.get(
                strut.to_waler_id,
                "Steel",
            )
            configs.append(support.SupportConfig(
                support_id=support_id,
                total_length=int(round(total_length)),
                pile_centers=pile_centers,
                waler_centers=waler_centers,
                jack_count=strut.jack_count,
                target_jack_regions=strut.target_jack_regions,
                required_joints=strut.required_joints,
                material_spec=strut.material_spec,
                from_waler_type=from_waler_type,
                to_waler_type=to_waler_type,
                steel_lengths=lookup.purchasable_lengths(
                    strut.material_spec,
                    SUPPORT_USAGE,
                ),
                shared_layout_group=group_id,
            ))

        if issues:
            raise SolverInputBuildError(issues)
        grouped_configs: dict[str, list[support.SupportConfig]] = {}
        ordered_keys: list[str] = []
        for config in configs:
            key = (
                f"group:{config.shared_layout_group}"
                if config.shared_layout_group
                else f"single:{config.support_id}"
            )
            if key not in grouped_configs:
                grouped_configs[key] = []
                ordered_keys.append(key)
            grouped_configs[key].append(config)
        for key, group_configs in grouped_configs.items():
            if not key.startswith("group:"):
                continue
            settings = {
                (config.jack_count, config.target_jack_regions)
                for config in group_configs
            }
            if len(settings) != 1:
                raise SolverInputBuildError((
                    f"雙路支撐群組 {key.removeprefix('group:')} 的 "
                    "JackCount 與 TargetJackRegions 必須完全相同。",
                ))
            # DXFImportResult.to_project_rows() has already aligned every
            # member's start/end and station values to the group's canonical
            # FromWaler -> ToWaler direction.  Union in that formal Project
            # station frame so old or manually edited rows cannot omit a
            # physical Column constraint from one lane.
            from bracing_optimizer.application.support_result_contract import merge_support_pile_centers
            shared_pile_centers = merge_support_pile_centers(
                [position for config in group_configs for position in config.pile_centers]
            )
            grouped_configs[key] = [
                replace(
                    config,
                    pile_centers=list(shared_pile_centers),
                )
                for config in group_configs
            ]
            members = tuple(grouped_configs[key])
            if any(item.position is not None for member in members for item in member.required_joints):
                grouped_configs[key] = [replace(member, required_joint_contexts=members) for member in members]
        return [
            config
            for key in ordered_keys
            for config in grouped_configs[key]
        ]


class WalerInputBuilder:
    """Translate all project Waler rows while preserving eager-build behavior."""

    @staticmethod
    def build_all(
        project_data: ProjectDataModel,
    ) -> dict[str, WalerProblemInput]:
        lookup = InventoryLookup(project_data.inventory)
        domain = project_data.to_domain(strict=False)
        prepared = {}
        issues = []
        for waler in domain.walers:
            waler_id = waler.id
            if not waler_id:
                continue
            if waler.axis is None:
                issues.append(f"圍令 {waler_id} 缺少完整座標")
                continue
            start_point = waler.axis.start.as_tuple()
            end_point = waler.axis.end.as_tuple()
            total_length = waler.axis.length
            if total_length <= 0:
                issues.append(f"圍令 {waler_id} 長度必須大於 0")
                continue
            prepared[waler_id] = {
                "start_point": start_point,
                "end_point": end_point,
                "total_length": int(round(total_length)),
                "forbidden_points": [],
                "material_spec": waler.material_spec,
            }

        if issues:
            raise SolverInputBuildError(issues)

        def add_projected_point(waler_id, point, before=None, after=None):
            if not waler_id or waler_id not in prepared or None in point:
                return
            data = prepared[waler_id]
            position = project_point_onto_segment(
                data["start_point"],
                data["end_point"],
                point,
            )
            if position is None:
                return
            data["forbidden_points"].append(position)
            if before is not None:
                data["forbidden_points"].append(position - before)
            if after is not None:
                data["forbidden_points"].append(position + after)

        for strut in domain.struts:
            start = strut.axis.start.as_tuple() if strut.axis is not None else (None, None)
            end = strut.axis.end.as_tuple() if strut.axis is not None else (None, None)
            add_projected_point(
                strut.from_waler_id,
                start,
                strut.from_brace_to_waler_start_len,
                strut.from_brace_to_waler_end_len,
            )
            add_projected_point(
                strut.to_waler_id,
                end,
                strut.to_brace_to_waler_start_len,
                strut.to_brace_to_waler_end_len,
            )

        for brace in domain.braces:
            start = brace.axis.start.as_tuple() if brace.axis is not None else (None, None)
            end = brace.axis.end.as_tuple() if brace.axis is not None else (None, None)
            add_projected_point(
                brace.from_waler_id,
                start,
            )
            add_projected_point(
                brace.to_waler_id,
                end,
            )

        results = {}
        for waler_id, data in prepared.items():
            material_spec = data["material_spec"]
            results[waler_id] = WalerProblemInput(
                waler_id=waler_id,
                start_point=data["start_point"],
                end_point=data["end_point"],
                total_length=data["total_length"],
                forbidden_points=tuple(sorted(set(data["forbidden_points"]))),
                material_spec=material_spec,
                stock_items=tuple(lookup.stock_items(material_spec, WALER_USAGE)),
                purchasable_lengths=tuple(
                    lookup.purchasable_lengths(material_spec, WALER_USAGE)
                ),
            )
        return results


__all__ = [
    "InventoryLookup",
    "SolverInputBuildError",
    "format_support_input_build_error",
    "SupportAdjacencyContract",
    "SupportAdjacencyPair",
    "SupportOptimizationUnit",
    "SupportInputBuilder",
    "SupportZoneInput",
    "UNLIMITED_INVENTORY_QTY",
    "WalerInputBuilder",
    "WalerProblemInput",
    "line_length",
    "parse_position_list",
    "project_point_onto_segment",
    "to_number",
]


def _build_common_geometry(
    frame: SupportLongitudinalFrame,
    struts: Sequence[Strut],
    units: tuple[SupportOptimizationUnit,...],
    *, automatic_targets: bool,
) -> tuple[SupportCommonRegions,tuple[SupportTargetMapping,...],tuple[SupportOptimizationUnit,...]]:
    """Preserve the local merge result while its original lane sources exist."""
    by_id = {item.id:item for item in struts}
    sources = []
    for unit in units:
        for config in unit.configs:
            member = by_id[config.support_id]
            for index,raw in enumerate(member.column_positions):
                rounded = int(round(raw))
                effective = rounded
                if unit.require_shared_layout:
                    effective = next((value for value in config.pile_centers
                        if abs(rounded-value)<=SUPPORT_STATION_DEDUP_TOLERANCE_MM),None)
                if effective is None or effective not in config.pile_centers:
                    raise SupportCommonRegionError("COMMON_COLUMN_SOURCE_UNRESOLVED",unit.member_ids,
                        {"source_member":member.id,"source_index":index,"rounded_station":rounded})
                coverage = raw>=0 and bool(certified_compare(frame.axis(member.id).length-expression(raw)).verdict)
                sources.append(SupportColumnSource(member.id,index,raw,rounded,effective,coverage))
    common = build_common_regions(frame,tuple(sources))
    if not automatic_targets:
        return common,(),units
    mappings = []
    per_member = {}
    for unit in units:
        length = min((frame.axis(config.support_id).length for config in unit.configs),
                     key=cmp_to_key(expression_order))
        for config in unit.configs:
            current = tuple(common.map_target(config.support_id,unit.member_ids,tuple(config.pile_centers),
                target,length) for target in config.target_jack_regions)
            mappings.extend(current)
            per_member[config.support_id] = tuple(sorted(item.common_region for item in current))
    # Complete every lane mapping before reporting shared/whole-Zoning conflicts.
    mapped_units = []
    for unit in units:
        targets = {per_member[member] for member in unit.member_ids}
        if len(targets)!=1:
            raise SupportCommonRegionError("SHARED_TARGET_COMMON_REGIONS_INCONSISTENT",unit.member_ids,
                {"mapped_targets":{member:list(per_member[member]) for member in unit.member_ids}})
        mapped_units.append(replace(unit,mapped_target_regions=next(iter(targets))))
    maximum = max((unit.configs[0].jack_count for unit in mapped_units),default=0)
    full_targets = {unit.mapped_target_regions for unit in mapped_units if unit.configs[0].jack_count==maximum}
    if len(full_targets)!=1:
        raise SupportCommonRegionError("ZONING_TARGET_REGIONS_INCONSISTENT",tuple(sorted(by_id)),
            {"unit_targets":{unit.unit_id:list(unit.mapped_target_regions) for unit in mapped_units}})
    reference = Counter(next(iter(full_targets)))
    if any(not Counter(unit.mapped_target_regions)<=reference for unit in mapped_units):
        raise SupportCommonRegionError("ZONING_TARGET_REGIONS_INCONSISTENT",tuple(sorted(by_id)),
            {"maximum_count":maximum,"unit_targets":{unit.unit_id:list(unit.mapped_target_regions) for unit in mapped_units}})
    return common,tuple(mappings),tuple(mapped_units)


def _geometry_build_error(
    geometry_issues: Sequence[SupportGeometryIssue],
) -> SolverInputBuildError:
    messages = []
    for issue in geometry_issues:
        members = "、".join(issue.member_ids) or "<未知支撐>"
        if issue.code == "ZONING_ZERO_LENGTH_AXIS":
            message = f"分區 {issue.zoning} 的支撐 {members} 軸線長度為零"
        elif issue.code == "ZONING_ANGLE_OUT_OF_TOLERANCE":
            message = (
                f"分區 {issue.zoning} 的支撐 {members} 方向差 "
                f"{issue.actual_value:.3f}°，超過 {issue.tolerance:g}°"
            )
        elif issue.code == "ZONING_LENGTH_OUT_OF_TOLERANCE":
            message = (
                f"分區 {issue.zoning} 的支撐 {members} 長度差 "
                f"{issue.actual_value:.3f} mm，超過 {issue.tolerance:g} mm"
            )
        elif issue.code == "ZONING_DIRECTION_INCONSISTENT":
            endpoints = "、".join(
                f"{member_id}: {from_id or '<未指定>'}→{to_id or '<未指定>'}"
                for member_id, from_id, to_id in issue.member_waler_pairs
            )
            message = (
                f"分區 {issue.zoning} 的支撐 {members} From→To 方向不一致"
                f"（{endpoints}）；請統一此 Zoning 支撐的 From→To 方向後再求解。"
                "求解／Phase 2 未執行。"
            )
        elif issue.code == "ZONING_PROJECTION_TIE":
            units = "、".join(issue.unit_ids)
            message = (
                f"分區 {issue.zoning} 的支撐單元 {units} 橫向位置差 "
                f"{issue.actual_value:.3f} mm，不大於 {issue.tolerance:g} mm"
            )
        else:
            message = f"分區 {issue.zoning} 幾何無效：{issue.code}（{members}）"
        messages.append(message)
    return SolverInputBuildError(messages, geometry_issues=geometry_issues)
