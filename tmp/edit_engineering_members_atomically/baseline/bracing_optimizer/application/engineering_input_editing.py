"""Plan and prepare engineering edits without mutating committed state."""

from __future__ import annotations

import copy
from dataclasses import dataclass

from .engineering_facts import (
    UnknownFacts, connected_walers, member_id, shared_closure,
    support_layout_facts, support_search_facts, waler_layout_facts, zone_geometry_facts,
)
from .project_data import GEOMETRY_TABLES, ProjectDataModel, normalize_project_row
from .project_results import ProjectResultModel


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

    @property
    def has_result_effects(self) -> bool:
        return bool(self.removed_plans or self.status_changes)

    @property
    def confirmation_token(self) -> tuple:
        # Visibility is intentionally excluded: it cannot change deletion scope.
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
        walers: set[str] = set()
        supports: set[str] = set()
        engineering_zones: set[str] = set()
        optimization_zones: set[str] = set()
        candidates: set[str] = set()
        waler_candidates: set[str] = set()
        changed = set(fields)
        # Reprojected conditions can affect a different host than the edited row.
        for before, after in zip(aligned.struts, staged.struts):
            if before != after:
                candidates.add(member_id(after, 'struts'))
                waler_candidates.update(connected_walers(before) | connected_walers(after))
        if request.table == "walers":
            if changed - {"Remark"}:
                waler_candidates.add(new_id)
            if changed & {'material_spec', 'CenterElevation'}:
                candidates.update(member_id(item, "struts") for item in aligned.struts + staged.struts
                                  if new_id in connected_walers(item))
            from .elevation_validation import relation_eligible
            candidates.update(member_id(after, 'struts') for before, after in zip(aligned.struts, staged.struts)
                if relation_eligible(aligned, 'struts', before) != relation_eligible(staged, 'struts', after))
        elif request.table == "struts":
            layout_fields = {"StartX", "StartY", "EndX", "EndY", "FromWaler", "ToWaler",
                             "material_spec", "ColumnPositions", "BeamPositions", "JackCount",
                             "TargetJackRegions", "RequiredJoints", "Zoning", "SharedLayoutGroup", 'CenterElevation'}
            if changed & layout_fields:
                candidates.add(new_id)
            projection_fields = {"StartX", "StartY", "EndX", "EndY", "FromWaler", "ToWaler", 'CenterElevation'}
            if changed & projection_fields or any("BraceToWaler" in key for key in changed):
                waler_candidates.update(connected_walers(before_row) | connected_walers(row))
        elif changed:
            waler_candidates.update(connected_walers(before_row) | connected_walers(row))
        if elevation_changed or changed & {'StartX', 'StartY', 'EndX', 'EndY'}:
            from .elevation_validation import member_eligibility_facts
            for item in staged.rows(request.table):
                identifier = member_id(item, request.table)
                if member_eligibility_facts(aligned, request.table, identifier) != member_eligibility_facts(staged, request.table, identifier):
                    if request.table == 'walers':
                        waler_candidates.add(identifier)
                    elif request.table == 'struts':
                        candidates.add(identifier)
                    else:
                        waler_candidates.update(connected_walers(item))
        candidates = shared_closure(staged, shared_closure(aligned, candidates))
        for identifier in candidates:
            before = support_layout_facts(aligned, identifier)
            after = support_layout_facts(staged, identifier)
            if isinstance(before, UnknownFacts) or isinstance(after, UnknownFacts) or before != after:
                supports.add(identifier)
            search_changed = support_search_facts(aligned, identifier) != support_search_facts(staged, identifier)
            for model in (aligned, staged):
                for item in model.struts:
                    if member_id(item, "struts") != identifier:
                        continue
                    zone = str(item.get("Zoning", "") or "").strip()
                    if identifier in supports or zone_geometry_facts(aligned, zone) != zone_geometry_facts(staged, zone):
                        engineering_zones.add(zone)
                    if search_changed or zone in engineering_zones:
                        optimization_zones.add(zone)
        # Comparing both lanes is insufficient: an own-only fact (length or
        # BeamPositions) can change just one config, but the saved layout unit
        # must still be removed whole, including old/new group partners.
        supports = shared_closure(staged, shared_closure(aligned, supports))
        for model in (aligned, staged):
            for item in model.struts:
                if member_id(item, "struts") in supports:
                    zone = str(item.get("Zoning", "") or "").strip()
                    engineering_zones.add(zone)
                    optimization_zones.add(zone)
        for identifier in waler_candidates:
            before, after = waler_layout_facts(aligned, identifier), waler_layout_facts(staged, identifier)
            if isinstance(before, UnknownFacts) or isinstance(after, UnknownFacts) or before != after:
                walers.add(identifier)
        return EngineeringImpactPlan(
            request, staged, aligned, fields, tuple(sorted(walers)), tuple(sorted(supports)),
            tuple(sorted(engineering_zones)), tuple(sorted(optimization_zones)), bool(walers),
            rename, tuple(rewrites),
        )

    def prepare(self, data: ProjectDataModel, results: ProjectResultModel,
                request: EngineeringEditRequest) -> PreparedEngineeringEdit:
        from .engineering_result_changes import stage_result_changes
        return stage_result_changes(self.plan(data, request), results)
