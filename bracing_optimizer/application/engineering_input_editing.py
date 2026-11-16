"""Plan and prepare engineering edits without mutating committed state."""

from __future__ import annotations

import copy
from dataclasses import dataclass, replace

from .engineering_facts import (
    UnknownFacts, connected_walers, member_id, shared_closure,
    support_layout_facts, support_search_facts, waler_layout_facts, zone_geometry_facts,
)
from .project_data import GEOMETRY_TABLES, ProjectDataModel, normalize_project_row
from .project_results import ProjectResultModel
from bracing_optimizer.domain.member_design import MemberDesignSettings


class StaleEngineeringEdit(ValueError):
    """The row or a rename destination changed while confirmation was open."""


@dataclass(frozen=True)
class EngineeringEditRequest:
    table: str
    index: int
    expected_row: dict
    proposed_row: dict
    elevation_mm: int | None = None
    expected_elevation_mm: int | None = None


@dataclass(frozen=True)
class EngineeringImpactPlan:
    request: EngineeringEditRequest
    project_data: ProjectDataModel
    aligned_before: ProjectDataModel
    changed_fields: tuple[str, ...]
    affected_walers: tuple[str, ...] = ()
    affected_supports: tuple[str, ...] = ()
    engineering_zones: tuple[str, ...] = ()
    optimization_zones: tuple[str, ...] = ()
    global_inputs_changed: bool = False
    rename: tuple[str, str, str] | None = None
    reference_updates: tuple[tuple[str, str, str], ...] = ()
    original_before: ProjectDataModel | None = None

    @property
    def engineering_changed(self) -> bool:
        from .result_validation import semantic_input
        return semantic_input(self.aligned_before) != semantic_input(self.project_data)

    @property
    def changed(self) -> bool:
        return bool(self.changed_fields or self.rename)


@dataclass(frozen=True)
class PreparedEngineeringEdit:
    plan: EngineeringImpactPlan
    project_results: ProjectResultModel
    removed_plans: tuple[tuple[str, str, str], ...]
    status_changes: tuple[str, ...]
    effect_baseline: tuple = ()
    removed_hidden: tuple[tuple[str, str, bool], ...] = ()
    support_design_change: bool = False

    @property
    def has_result_effects(self) -> bool:
        return bool(self.removed_plans or self.status_changes)

    @property
    def confirmation_token(self) -> tuple:
        # Visibility is intentionally excluded: it cannot change deletion scope.
        if self.support_design_change:
            # Every original fact is frozen. Fresh opaque fragment IDs created
            # while re-staging the same design edit do not change its effects.
            return "support_design", self.effect_baseline
        return self.removed_plans, self.status_changes, self.effect_baseline


class EngineeringInputEditing:
    """Compare old/new actual dependencies, then stage the same effects."""

    def plan(self, data: ProjectDataModel, request: EngineeringEditRequest) -> EngineeringImpactPlan:
        if request.table not in GEOMETRY_TABLES:
            raise ValueError("此修改流程只接受工程構件資料。")
        rows = data.rows(request.table)
        if not 0 <= request.index < len(rows) or rows[request.index] != request.expected_row:
            raise StaleEngineeringEdit("工程資料已變更，請重新編輯。")
        row = normalize_project_row(request.table, request.proposed_row)
        old = rows[request.index]
        if isinstance(data.support_design_settings, MemberDesignSettings) and request.elevation_mm is not None:
            raise ValueError("構件中心高程由設計分區統一設定，不可逐支覆寫。")
        if (request.table == "struts" and data.support_design_settings is not None
                and not isinstance(data.support_design_settings, MemberDesignSettings)):
            from .support_design_settings import resolve_design
            expected_material = resolve_design(data.support_design_settings, row.get("Zoning", "")).material_spec
            allowed = {expected_material}
            if row.get("Zoning") != old.get("Zoning"):
                allowed.add(old.get("material_spec", ""))
            if row.get("material_spec", "") not in allowed:
                raise ValueError("支撐材料由設計分區的型式指定，不可逐支覆寫。")
            row["material_spec"] = expected_material
        if request.table == 'struts':
            from .engineering_constraints import CONSTRAINT_FIELDS, _equivalent
            for field in CONSTRAINT_FIELDS:
                if _equivalent(field, old.get(field), row.get(field)):
                    row[field] = old.get(field)
        old_id, new_id = member_id(old, request.table), member_id(row, request.table)
        if request.elevation_mm is not None:
            from bracing_optimizer.domain.member_elevation import validate_elevation_mm
            validate_elevation_mm(request.elevation_mm)
            if data.member_elevations[request.table].get(old_id) != request.expected_elevation_mm:
                raise StaleEngineeringEdit('中心高程已變更，請重新編輯。')
        aligned = copy.deepcopy(data)
        rename = None
        rewrites = []
        if old_id != new_id:
            if request.table == "walers" and any(new_id in connected_walers(dependent)
                                                 for dependent in data.struts + data.braces):
                raise ValueError(f"新 ID 已被既有連接引用占用：{new_id}")
            rename = (request.table, old_id, new_id)
            id_field = {"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[request.table]
            aligned.replace_row(request.table, request.index, {**old, id_field: new_id})
            if request.table == "walers":
                for table in ("struts", "braces"):
                    for dependent in aligned.rows(table):
                        for field in ("FromWaler", "ToWaler"):
                            if str(dependent.get(field, "") or "").strip() == old_id:
                                dependent[field] = new_id
                                rewrites.append((table, member_id(dependent, table), field))
        staged = copy.deepcopy(aligned)
        staged.replace_row(request.table, request.index, row)
        elevation_changed = request.elevation_mm is not None and staged.member_elevations[request.table].get(new_id) != request.elevation_mm
        if elevation_changed:
            staged.member_elevations[request.table][new_id] = request.elevation_mm
        from .engineering_constraint_projection import rebuild_traced_constraints
        rebuild_traced_constraints(staged)
        before_row = aligned.rows(request.table)[request.index]
        fields = tuple(sorted(key for key in row if row.get(key) != before_row.get(key)))
        if elevation_changed:
            fields = (*fields, 'CenterElevation')
        return EngineeringImpactPlan(request, staged, aligned, fields, rename=rename,
                                     reference_updates=tuple(rewrites), original_before=copy.deepcopy(data))

    def prepare(self, data: ProjectDataModel, results: ProjectResultModel,
                request: EngineeringEditRequest) -> PreparedEngineeringEdit:
        from .engineering_result_changes import stage_result_changes
        plan = self.plan(data, request)
        if (data.support_design_settings is not None and request.table == "struts"
                and set(plan.changed_fields) <= {"Zoning", "material_spec"} and plan.rename is None):
            from .support_design_editing import SupportDesignEditing, SupportDesignEditRequest, support_design_baseline
            from .support_design_settings import resolve_design
            row = plan.project_data.struts[request.index]
            if isinstance(data.support_design_settings, MemberDesignSettings):
                prepared = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(
                    support_design_baseline(data, results), plan.project_data.support_design_settings))
                return PreparedEngineeringEdit(replace(plan, project_data=prepared.project_data), prepared.project_results,
                                               (), prepared.status_changes, prepared.baseline, support_design_change=True)
            zone_id = resolve_design(data.support_design_settings, row.get("Zoning", "")).zone_id
            prepared = SupportDesignEditing().prepare(data, results, SupportDesignEditRequest(
                support_design_baseline(data, results), data.support_design_settings, {row["StrutID"]: zone_id}))
            return PreparedEngineeringEdit(replace(plan, project_data=prepared.project_data,
                                                  affected_supports=(), affected_walers=()),
                                           prepared.project_results, (), prepared.status_changes, prepared.baseline,
                                           support_design_change=True)
        return stage_result_changes(plan, results)
