"""One read-only report for explicit validation and scoped automatic operations."""
from __future__ import annotations

from dataclasses import dataclass
from .optimize_waler import is_rc_waler_material
from .project_data import ProjectDataModel
from .project_validation import ProjectDataValidator, ProjectValidationReport, ValidationIssue
from .project_solver_readiness import CalculationOperation, ProjectSolverReadiness, ScopedReadinessIssue


@dataclass(frozen=True)
class ProjectCheckReport:
    basic: ProjectValidationReport
    preparation: tuple[ScopedReadinessIssue, ...]
    waler_ids: tuple[str, ...]
    supports: tuple[tuple[str, str, str], ...]
    waler_zones: tuple[tuple[str, tuple[str, ...]], ...] = ()

    @property
    def basic_valid(self) -> bool:
        return self.basic.valid

    def blockers(self, operation: CalculationOperation, target: str = "") -> tuple[ValidationIssue, ...]:
        operation = CalculationOperation(operation)
        if not self.basic.valid:
            return self.basic.errors
        zoning = ""
        members: tuple[str, ...] = ()
        if operation == CalculationOperation.GLOBAL_WALER:
            members = self.waler_ids
        elif operation == CalculationOperation.WALER_ZONE:
            members = next((ids for zone_id, ids in self.waler_zones if zone_id == target), ())
        elif operation == CalculationOperation.SINGLE_WALER:
            members = (target,) if target in self.waler_ids else ()
        elif operation == CalculationOperation.SUPPORT_ZONE:
            zoning = target
            members = tuple(identifier for identifier, zone, _ in self.supports if zone == target and zone)
        else:
            own = next((row for row in self.supports if row[0] == target), None)
            if own:
                _, zoning, group = own
                members = tuple(identifier for identifier, _, shared in self.supports
                                if identifier == target or group and shared == group)
        if not members:
            return (ValidationIssue("readiness", "", 0, "沒有符合本次計算的有效目標。"),)
        return tuple(item.issue for item in self.preparation if item.blocks(operation, members, zoning))

    def can_execute(self, operation: CalculationOperation, target: str = "") -> bool:
        return not self.blockers(operation, target)


def check_project(data: ProjectDataModel, *,
                  validator: ProjectDataValidator | None = None,
                  readiness: ProjectSolverReadiness | None = None) -> ProjectCheckReport:
    basic = (validator or ProjectDataValidator()).validate(data)
    preparation = (readiness or ProjectSolverReadiness()).scoped_check(data, basic_checked=True) if basic.valid else ()
    from .waler_solve_scope import waler_scope_choices
    scopes = waler_scope_choices(data) if basic.valid else ()
    return ProjectCheckReport(
        basic, preparation,
        tuple(str(row.get("WalerID", "")).strip() for row in data.walers
              if not is_rc_waler_material(row.get("material_spec", ""))),
        tuple((str(row.get("StrutID", "")).strip(), str(row.get("Zoning", "") or "").strip(),
               str(row.get("SharedLayoutGroup", "") or "").strip()) for row in data.struts),
        tuple((scope.zone_id, scope.eligible_ids + tuple(identifier for identifier, _ in scope.issues))
              for scope in scopes),
    )
