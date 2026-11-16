"""Application service for the project save, load, and DXF relink workflows.

The service coordinates persistence components and returns data-only outcomes.
It deliberately has no Tkinter dependency; callers own file dialogs, user
confirmation, application-state mutation, and presentation.
"""

from __future__ import annotations

import copy
import hashlib
import json
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Mapping, Protocol, Sequence

from bracing_optimizer.application.project_data import ProjectDataModel
from bracing_optimizer.application.project_results import ProjectResultModel
from bracing_optimizer.application.solver_input_builder import (
    InventoryLookup,
    UNLIMITED_INVENTORY_QTY,
)

from bracing_optimizer.infrastructure.project_persistence import (
    DxfAssetManager,
    DxfAssetStatusReport,
    DxfCompatibilityChecker,
    DxfCompatibilityReport,
    DxfStatus,
    DxfWorkflowStatus,
    PROJECT_SCHEMA_VERSION,
    ProjectPersistenceError,
    ProjectSerializer,
    dxf_workflow_status_from_payload,
)


PROJECT_DXF_BINDING_FIELDS = {
    "walers": frozenset(("WalerID", "SharedLayoutGroup", "StartX", "StartY", "EndX", "EndY")),
    "struts": frozenset((
        "StrutID",
        "FromWaler",
        "ToWaler",
        "StartX",
        "StartY",
        "EndX",
        "EndY",
    )),
    "braces": frozenset((
        "BraceID",
        "FromWaler",
        "ToWaler",
        "StartX",
        "StartY",
        "EndX",
        "EndY",
    )),
}


class ProjectRowsSource(Protocol):
    """Port implemented by a reviewed DXF result without importing its adapter."""

    def to_project_rows(
        self,
        existing_rows: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
    ) -> dict[str, list[dict[str, Any]]]: ...


class PausedReviewRecoveryPlannerPort(Protocol):
    """DXF-owned changed-content recovery supplied at composition time."""

    def plan(
        self,
        candidate_path: str | Path,
        candidate_fingerprint: str,
        saved_state: Mapping[str, Any],
        base_state_token: str,
        *,
        material_specs: Sequence[Mapping[str, Any]] = (),
    ) -> Any: ...


@dataclass(frozen=True)
class ApplyDxfReviewRequest:
    current_project_data: ProjectDataModel
    current_workflow_status: DxfWorkflowStatus
    import_mode: str
    review_result: ProjectRowsSource
    review_state: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class ApplyDxfReviewResult:
    project_data: ProjectDataModel
    project_results: ProjectResultModel
    imported_rows: dict[str, list[dict[str, Any]]]
    workflow_status: DxfWorkflowStatus
    clear_solver_memory: bool
    clear_support_candidate_cache: bool
    dirty_reason: str
    dxf_import_state: dict[str, Any] | None = None


@dataclass(frozen=True)
class HydratedProject:
    project_path: Path | None
    project_data: ProjectDataModel
    project_results: ProjectResultModel
    workflow_status: DxfWorkflowStatus
    dxf_import_state: dict[str, Any] | None
    dxf_asset: dict[str, Any] | None


@dataclass(frozen=True)
class BuildProjectPayloadRequest:
    project_name: str
    project_data: ProjectDataModel
    project_results: ProjectResultModel
    workflow_status: DxfWorkflowStatus
    dxf_import_state: Mapping[str, Any] | None
    dxf_asset: Mapping[str, Any] | None


@dataclass(frozen=True)
class ProjectInputChangePlan:
    mark_dxf_binding_stale: bool
    invalidate_solver_results: bool
    update_material_summary: bool
    dirty_reason: str = "輸入資料已變更"


@dataclass(frozen=True)
class SaveProjectRequest:
    project_path: Path
    payload: Mapping[str, Any]
    current_project_path: Path | None
    existing_asset: Mapping[str, Any] | None
    import_state: Mapping[str, Any] | None
    current_dxf_report: DxfAssetStatusReport | None
    has_solver_result: bool


@dataclass(frozen=True)
class SaveProjectResult:
    project_path: Path
    payload: dict[str, Any]
    dxf_asset: dict[str, Any] | None
    dxf_status_report: DxfAssetStatusReport


@dataclass(frozen=True)
class LoadProjectResult:
    project_path: Path
    payload: dict[str, Any]
    dxf_status_report: DxfAssetStatusReport
    legacy_no_state: bool
    hydrated_project: HydratedProject


@dataclass(frozen=True)
class RelinkDxfRequest:
    candidate_path: Path
    saved_state: Mapping[str, Any] | None
    existing_asset: Mapping[str, Any] | None
    current_dxf_report: DxfAssetStatusReport | None
    project_rows: Mapping[str, Any]
    candidate_state: Mapping[str, Any] | None = None


@dataclass(frozen=True)
class RelinkDxfResult:
    accepted: bool
    relinked_state: dict[str, Any] | None
    dxf_status_report: DxfAssetStatusReport
    compatibility_report: DxfCompatibilityReport | None
    summary: str
    detail_lines: tuple[str, ...]


class PausedReviewRelinkStatus(str, Enum):
    """Outcomes for exact and staged-compatible paused Review relink."""

    EXACT_MATCH = "EXACT_MATCH"
    COMPATIBLE_RECOVERY_AVAILABLE = "COMPATIBLE_RECOVERY_AVAILABLE"
    INCOMPATIBLE_SOURCE = "INCOMPATIBLE_SOURCE"
    VALIDATION_FAILED = "VALIDATION_FAILED"


@dataclass(frozen=True)
class PausedReviewRelinkRequest:
    candidate_path: Path
    saved_state: Mapping[str, Any] | None
    workflow_status: DxfWorkflowStatus
    material_specs: Sequence[Mapping[str, Any]] = ()


@dataclass(frozen=True)
class PausedReviewRecoverySeed:
    candidate_path: Path
    candidate_fingerprint: str
    base_state_token: str


@dataclass(frozen=True)
class PausedReviewRelinkPlan:
    candidate_path: Path
    candidate_fingerprint: str
    base_state_token: str
    relinked_state: dict[str, Any]
    status: PausedReviewRelinkStatus = PausedReviewRelinkStatus.EXACT_MATCH
    recovery_summary: Any | None = None
    candidate_world_result: Any | None = None


@dataclass(frozen=True)
class PausedReviewRelinkEvaluation:
    status: PausedReviewRelinkStatus
    plan: PausedReviewRelinkPlan | None
    summary: str
    detail_lines: tuple[str, ...] = ()
    recovery_seed: PausedReviewRecoverySeed | None = None
    recovery_summary: Any | None = None


@dataclass(frozen=True)
class PausedReviewRelinkCommitResult:
    accepted: bool
    status: PausedReviewRelinkStatus
    relinked_state: dict[str, Any] | None
    dxf_status_report: DxfAssetStatusReport | None
    workflow_status: DxfWorkflowStatus
    dirty_reason: str
    summary: str
    detail_lines: tuple[str, ...] = ()
    recovery_summary: Any | None = None
    candidate_world_result: Any | None = None


class ProjectService:
    """Coordinate project use cases without depending on GUI state."""

    def __init__(
        self,
        dxf_asset_manager: DxfAssetManager | None = None,
        dxf_compatibility_checker: DxfCompatibilityChecker | None = None,
        paused_review_recovery_planner: PausedReviewRecoveryPlannerPort | None = None,
    ) -> None:
        self.dxf_asset_manager = dxf_asset_manager or DxfAssetManager()
        self.dxf_compatibility_checker = (
            dxf_compatibility_checker or DxfCompatibilityChecker()
        )
        self.paused_review_recovery_planner = paused_review_recovery_planner

    def inspect_dxf_state(
        self,
        project_path: str | Path | None,
        dxf_asset: Mapping[str, Any] | None,
        import_state: Mapping[str, Any] | None,
        *,
        has_solver_result: bool = False,
        legacy_no_state: bool = False,
        repair: bool = False,
    ) -> DxfAssetStatusReport:
        """Expose DXF status inspection through the project boundary."""

        return self.dxf_asset_manager.inspect(
            project_path,
            dxf_asset,
            import_state,
            has_solver_result=has_solver_result,
            legacy_no_state=legacy_no_state,
            repair=repair,
        )

    def runtime_dxf_report(self, source_path: str | Path) -> DxfAssetStatusReport:
        """Describe a DXF imported into memory before the project is saved."""

        return self.dxf_asset_manager.runtime_report(source_path)

    def stage_dxf_review_apply(
        self,
        request: ApplyDxfReviewRequest,
    ) -> ApplyDxfReviewResult:
        """Build the next Project state for one completed DXF review."""

        try:
            workflow_status = (
                request.current_workflow_status
                if isinstance(request.current_workflow_status, DxfWorkflowStatus)
                else DxfWorkflowStatus(
                    str(request.current_workflow_status).strip().upper()
                )
            )
        except ValueError as exc:
            raise ValueError("DXF workflow 狀態無效。") from exc
        if workflow_status != DxfWorkflowStatus.REVIEW:
            raise ValueError("只有 REVIEW 狀態可以完成 DXF 匯入。")

        import_mode = str(request.import_mode or "").strip().lower()
        if import_mode not in {"replace", "append"}:
            raise ValueError(f"不支援的 DXF 匯入方式：{request.import_mode}")

        current = request.current_project_data
        current.validate_support_design_settings()
        if current.support_design_settings is None and request.review_state and "support_design_settings" in request.review_state:
            raise ValueError("legacy 專案不能採用新 Review 設計設定，請另案導入。")
        case_data = current.to_case_data()
        existing_rows = current.geometry_rows() if import_mode == "append" else None
        review_result = request.review_result
        import_projection = getattr(type(review_result), 'project_import_result', None)
        if import_projection is not None:
            review_result = review_result.project_import_result()
        conversion = getattr(type(review_result), "to_project_rows_with_mapping", None)
        if conversion is not None:
            imported, id_mapping = review_result.to_project_rows_with_mapping(existing_rows)
        else:
            imported, id_mapping = review_result.to_project_rows(existing_rows), {}
        imported = copy.deepcopy(imported)

        from bracing_optimizer.domain.member_design import MemberDesignSettings
        if isinstance(current.support_design_settings, MemberDesignSettings):
            return self._stage_member_design_review(request, review_result, imported, id_mapping, import_mode)
        review_design = (request.review_state or {}).get("support_design_settings")
        if isinstance(review_design, Mapping) and type(review_design.get("format_version")) is int and review_design["format_version"] == 2:
            raise ValueError("Project 與 Review 的設計設定模式不一致，請先完成明確整理。")

        adopted_design = None
        if current.support_design_settings is not None:
            from .support_design_settings import SupportDesignSettings
            from .support_design_import import stage_design_import
            design_port = getattr(type(review_result), "project_support_design_values", None)
            if design_port is None:
                if request.review_state and "support_design_settings" in request.review_state:
                    raise ValueError("設計分區匯入缺少明確來源 mapping 介面。")
                incoming, assignments = SupportDesignSettings(), {}
            else:
                incoming, assignments = review_result.project_support_design_values(request.review_state or {})
            adopted_design = stage_design_import(current.support_design_settings, incoming, assignments,
                id_mapping.get("strut", {}), imported["struts"], append=import_mode == "append")

        if import_mode == "append":
            walers = [*case_data["walers"], *imported["walers"]]
            struts = [*case_data["struts"], *imported["struts"]]
            braces = [*case_data["braces"], *imported["braces"]]
        else:
            walers = imported["walers"]
            struts = imported["struts"]
            braces = imported["braces"]

        staged_project_data = ProjectDataModel(
            walers=walers,
            struts=struts,
            braces=braces,
            inventory=case_data["inventory"],
            material_specs=case_data["material_specs"],
            support_design_settings=adopted_design,
        )
        if import_mode == "append":
            staged_project_data.member_elevations = copy.deepcopy(current.member_elevations)
        if request.review_state and "center_elevations" in request.review_state:
            elevation_port = getattr(type(review_result), "project_elevation_values", None)
            if elevation_port is None:
                raise ValueError("高程匯入缺少明確的來源→正式 ID mapping 介面。")
            values = review_result.project_elevation_values(request.review_state)
            for role, table in (("waler", "walers"), ("strut", "struts"), ("brace", "braces")):
                for member_id, value in values[role].items():
                    identifier = id_mapping.get(role, {}).get(member_id)
                    if identifier is None:
                        # Only connected formal Braces are emitted by the DXF port.
                        if role == "brace":
                            continue
                        raise ValueError(f"高程無正式 ID 對應：{role}/{member_id}")
                    staged_project_data.member_elevations[table][identifier] = value
        staged_project_data.validate_member_elevations()
        staged_project_data.validate_support_design_settings()
        constraint_port = getattr(type(review_result), 'project_constraint_sources', None)
        if constraint_port is not None:
            from .engineering_constraints import validate_constraint_sources, merge_constraint_sources
            imported_sources = validate_constraint_sources(review_result.project_constraint_sources(
                request.review_state or {}, id_mapping, imported), staged_project_data.geometry_rows())
            staged_project_data.engineering_constraint_sources = merge_constraint_sources(
                current.engineering_constraint_sources if import_mode == 'append' else None,
                imported_sources, staged_project_data.geometry_rows())
            from .engineering_constraint_projection import rebuild_traced_constraints
            rebuild_traced_constraints(staged_project_data)
        elif any(str(row.get('BeamPositions', '') or '').strip()
                 or any(row.get(field, 0) not in (None, '', 0, '0', '0.0') for field in (
                     'FromBraceToWalerStartLen', 'FromBraceToWalerEndLen',
                     'ToBraceToWalerStartLen', 'ToBraceToWalerEndLen')) for row in imported['struts']):
            raise ValueError('新 DXF 衍生條件缺少可追溯來源介面，不能從 scalar 或 Associated IDs 猜配。')
        staged_dxf_state = copy.deepcopy(request.review_state)
        if isinstance(staged_dxf_state, dict):
            converted = staged_dxf_state.get("converted", {})
            if isinstance(converted, dict):
                for role, collection in (("waler", "walers"), ("strut", "struts"), ("brace", "braces"),
                                         ("column", "columns"), ("beam", "beams"), ("corner_brace", "corner_braces")):
                    for record in converted.get(collection, ()):
                        if isinstance(record, dict) and record.get("id") in id_mapping.get(role, {}):
                            record["project_id"] = id_mapping[role][record["id"]]
        return ApplyDxfReviewResult(
            project_data=staged_project_data,
            project_results=ProjectResultModel(),
            imported_rows=copy.deepcopy(imported),
            workflow_status=DxfWorkflowStatus.COMPLETED,
            clear_solver_memory=True,
            clear_support_candidate_cache=True,
            dirty_reason="輸入資料已變更",
            dxf_import_state=staged_dxf_state,
        )

    def _stage_member_design_review(self, request, review_result, imported, id_mapping, import_mode) -> ApplyDxfReviewResult:
        from .support_design_import import stage_member_design_import
        from .member_design_projection import apply_design_projection
        from .engineering_constraints import validate_constraint_sources, merge_constraint_sources
        current = request.current_project_data
        port = getattr(type(review_result), "project_member_design_values", None)
        if port is None:
            raise ValueError("新版設計設定缺少五類構件的正式來源 mapping 介面。")
        incoming, sources = review_result.project_member_design_values(request.review_state or {})
        settings, auxiliaries, auxiliary_ids, mapping = stage_member_design_import(
            current.support_design_settings, incoming, sources, id_mapping, current.auxiliary_design_members,
            append=import_mode == "append")
        rows = {table: (copy.deepcopy(current.rows(table)) if import_mode == "append" else []) + imported[table]
                for table in ("walers", "struts", "braces")}
        staged = ProjectDataModel(**rows, inventory=current.inventory, material_specs=current.material_specs)
        if getattr(type(review_result), "project_constraint_sources", None) is None:
            raise ValueError("新版設計設定缺少輔助來源交接介面。")
        imported_sources = validate_constraint_sources(review_result.project_constraint_sources(
            request.review_state or {}, mapping, imported, auxiliary_ids=auxiliary_ids), staged.geometry_rows())
        staged.engineering_constraint_sources = merge_constraint_sources(
            current.engineering_constraint_sources if import_mode == "append" else None,
            imported_sources, staged.geometry_rows())
        staged.auxiliary_design_members = auxiliaries
        apply_design_projection(staged, settings)
        staged.validate_support_design_settings()
        staged.validate_engineering_constraint_sources()
        state = copy.deepcopy(request.review_state)
        if isinstance(state, dict) and isinstance(state.get("converted"), dict):
            for role, collection in (("waler", "walers"), ("strut", "struts"), ("brace", "braces"),
                                     ("beam", "beams"), ("corner_brace", "corner_braces")):
                for record in state["converted"].get(collection, ()):
                    if isinstance(record, dict) and record.get("id") in mapping.get(role, {}):
                        record["project_id"] = mapping[role][record["id"]]
        imported_ids = {table: {row[{"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table]]
                                for row in imported[table]} for table in rows}
        adopted_rows = {table: [copy.deepcopy(row) for row in staged.rows(table)
                               if row[{"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table]] in imported_ids[table]]
                        for table in rows}
        return ApplyDxfReviewResult(project_data=staged, project_results=ProjectResultModel(), imported_rows=adopted_rows,
            workflow_status=DxfWorkflowStatus.COMPLETED, clear_solver_memory=True, clear_support_candidate_cache=True,
            dirty_reason="輸入資料已變更", dxf_import_state=state)

    def hydrate_project(
        self,
        payload: Mapping[str, Any],
        *,
        project_path: str | Path | None = None,
        default_inventory: Sequence[Mapping[str, Any]] = (),
    ) -> HydratedProject:
        """Create all application models before the caller adopts project state."""

        ProjectSerializer.validate_elevations(payload)
        from .support_result_contract import validate_support_result_contract
        from .result_lifecycle import validate_lifecycles
        validate_support_result_contract(payload["input_data"], payload.get("result"))
        validate_lifecycles(payload["input_data"], payload.get("result"))
        from .support_design_settings import settings_from_data
        project_data = ProjectDataModel.from_case_data(
            payload["input_data"],
            default_inventory=default_inventory,
            member_elevations=payload.get("member_elevations"),
            engineering_constraint_sources=payload.get('engineering_constraint_sources'),
            support_design_settings=(settings_from_data(payload["support_design_settings"])
                if "support_design_settings" in payload else None),
            auxiliary_design_members=payload.get("auxiliary_design_members"),
        )
        if "member_elevations" in payload:
            from .member_elevations import validate_member_elevations
            validate_member_elevations(payload["member_elevations"], project_data.geometry_rows())
        project_results = ProjectResultModel.from_payload(payload.get("result"))
        project_results.enable_history()
        from .result_validation import ensure_validation_fresh
        from .result_history import ResultHistory
        from .history_input_changes import owners
        ResultHistory.from_data(project_results._history.to_data(), owners=owners(project_data))
        ensure_validation_fresh(project_data, project_results)
        project_results.refresh_history_projection(project_data)
        import_state = payload.get("dxf_import_state")
        asset = payload.get("dxf_asset")
        return HydratedProject(
            project_path=(
                Path(project_path).resolve()
                if project_path is not None
                else None
            ),
            project_data=project_data,
            project_results=project_results,
            workflow_status=dxf_workflow_status_from_payload(payload),
            dxf_import_state=(
                copy.deepcopy(dict(import_state))
                if isinstance(import_state, Mapping)
                else None
            ),
            dxf_asset=(
                copy.deepcopy(dict(asset))
                if isinstance(asset, Mapping)
                else None
            ),
        )

    def build_project_payload(
        self,
        request: BuildProjectPayloadRequest,
        *,
        now: Callable[[], datetime] = datetime.now,
    ) -> dict[str, Any]:
        """Build the current persisted project schema from application models."""

        request.project_data.validate_member_elevations()
        request.project_data.validate_support_design_settings()
        request.project_data.validate_engineering_constraint_sources()
        # Saving is a projection: never evaluate or mutate the caller's state.
        results = copy.deepcopy(request.project_results)
        results.enable_history()
        from .result_history import ResultHistory
        from .history_input_changes import owners
        ResultHistory.from_data(results._history.to_data(), owners=owners(request.project_data))
        from .result_validation import ensure_validation_fresh
        ensure_validation_fresh(request.project_data, results)
        results.refresh_history_projection(request.project_data)
        payload = {
            "schema_version": PROJECT_SCHEMA_VERSION,
            "project_information": {
                "project_name": str(request.project_name),
                "saved_at": now().isoformat(timespec="seconds"),
                "application": "SupportSolver",
            },
            "input_data": request.project_data.to_case_data(),
            "dxf_workflow_status": request.workflow_status.value,
            "dxf_import_state": copy.deepcopy(request.dxf_import_state),
            "dxf_asset": copy.deepcopy(request.dxf_asset),
            "result": results.to_payload(
                [],
                now=now,
            ),
        }
        if any(request.project_data.member_elevations[table] for table in ("walers", "struts", "braces")):
            payload["member_elevations"] = copy.deepcopy(request.project_data.member_elevations)
        if request.project_data.engineering_constraint_sources is not None:
            payload['engineering_constraint_sources'] = request.project_data.engineering_constraint_sources.to_data()
        if request.project_data.support_design_settings is not None:
            payload["support_design_settings"] = request.project_data.support_design_settings.to_data()
        from bracing_optimizer.domain.member_design import MemberDesignSettings
        if isinstance(request.project_data.support_design_settings, MemberDesignSettings):
            payload["auxiliary_design_members"] = request.project_data.auxiliary_design_members.to_data()
        return payload

    @staticmethod
    def plan_input_change(
        *,
        table_name: str | None,
        field_name: str | None,
        dxf_binding_changed: bool | None = None,
    ) -> ProjectInputChangePlan:
        """Describe application-state invalidation caused by one input edit."""

        if dxf_binding_changed is None:
            dxf_binding_changed = field_name in PROJECT_DXF_BINDING_FIELDS.get(
                table_name,
                (),
            )
        invalidate_solver_results = table_name in {
            None,
            "walers",
            "struts",
            "braces",
            "inventory",
        }
        return ProjectInputChangePlan(
            mark_dxf_binding_stale=bool(dxf_binding_changed),
            invalidate_solver_results=invalidate_solver_results,
            update_material_summary=table_name == "inventory",
        )

    def save_project(self, request: SaveProjectRequest) -> SaveProjectResult:
        path = Path(request.project_path).resolve()
        active_source = self._active_dxf_source_for_save(request)
        is_save_as = (
            request.current_project_path is not None
            and Path(request.current_project_path).resolve() != path
        )
        if is_save_as and request.existing_asset is not None and active_source is None:
            raise ProjectPersistenceError(
                "另存新專案失敗",
                "目前 DXF 管理副本不可用，請先重新連結 DXF，避免建立不完整的新專案。",
            )

        persistence_result = self.dxf_asset_manager.save_project(
            path,
            request.payload,
            active_source=active_source,
            existing_asset=request.existing_asset,
        )
        saved_payload = copy.deepcopy(dict(request.payload))
        saved_payload["schema_version"] = PROJECT_SCHEMA_VERSION
        saved_payload["dxf_asset"] = copy.deepcopy(persistence_result.dxf_asset)
        status = self.dxf_asset_manager.inspect(
            persistence_result.project_path,
            persistence_result.dxf_asset,
            request.import_state,
            has_solver_result=request.has_solver_result,
            repair=False,
        )
        return SaveProjectResult(
            project_path=persistence_result.project_path,
            payload=saved_payload,
            dxf_asset=copy.deepcopy(persistence_result.dxf_asset),
            dxf_status_report=status,
        )

    def _active_dxf_source_for_save(self, request: SaveProjectRequest):
        report = request.current_dxf_report
        if report is not None and report.active_source is not None:
            return report.active_source

        state = request.import_state
        if request.existing_asset is None and isinstance(state, Mapping):
            source_text = str(state.get("source_path", "") or "")
            source_path = Path(source_text) if source_text else None
            if source_path is not None and source_path.is_file():
                # Saving is the migration point for a legacy unmanaged source.
                return self.dxf_asset_manager.verified_source(
                    source_path,
                    DxfStatus.RUNTIME_READY,
                    original_path=source_path,
                )
        return None

    def load_project(
        self,
        project_path: str | Path,
        *,
        default_inventory: Sequence[Mapping[str, Any]] = (),
    ) -> LoadProjectResult:
        path = Path(project_path).resolve()
        if not path.is_file():
            raise FileNotFoundError(f"找不到專案：{path}")

        raw_payload = json.loads(path.read_text(encoding="utf-8"))
        payload = ProjectSerializer.prepare_for_load(raw_payload)
        legacy_no_state = (
            "dxf_asset" not in raw_payload
            and not isinstance(raw_payload.get("dxf_import_state"), dict)
        )
        # Finish all model/contract staging before inspect can repair a DXF.
        hydrated = self.hydrate_project(
            payload,
            project_path=path,
            default_inventory=default_inventory,
        )
        status = self.dxf_asset_manager.inspect(
            path,
            payload.get("dxf_asset"),
            payload.get("dxf_import_state"),
            has_solver_result=self._payload_has_solver_result(payload),
            legacy_no_state=legacy_no_state,
            repair=True,
        )
        return LoadProjectResult(
            path,
            payload,
            status,
            legacy_no_state,
            hydrated,
        )

    @staticmethod
    def _payload_has_solver_result(payload: Mapping[str, Any]) -> bool:
        result = payload.get("result")
        if not isinstance(result, Mapping):
            return False
        if result.get("format_version") == 1:
            return bool(result.get("plan_records"))
        best_solution = result.get("best_solution")
        if not isinstance(best_solution, Mapping):
            return False
        return bool(best_solution.get("result_items"))

    def try_exact_relink(
        self,
        request: RelinkDxfRequest,
    ) -> RelinkDxfResult | None:
        """Return an accepted result for a hash match, otherwise request import."""

        candidate_info = self.dxf_asset_manager.file_info(request.candidate_path)
        expected_hash = str((request.existing_asset or {}).get("sha256", "") or "")
        report = request.current_dxf_report
        if (
            not expected_hash
            and report is not None
            and report.active_source is not None
        ):
            expected_hash = report.active_source.sha256
        if not (
            expected_hash
            and candidate_info.sha256 == expected_hash
            and isinstance(request.saved_state, Mapping)
        ):
            return None

        relinked_state = copy.deepcopy(dict(request.saved_state))
        relinked_state["source_path"] = str(Path(request.candidate_path).resolve())
        summary = "重新連結 DXF 與專案記錄完全一致"
        return RelinkDxfResult(
            accepted=True,
            relinked_state=relinked_state,
            dxf_status_report=self.dxf_asset_manager.accepted_relink_report(
                request.candidate_path,
                summary=summary,
            ),
            compatibility_report=None,
            summary=summary,
            detail_lines=("SHA-256 完全一致",),
        )

    @staticmethod
    def _coerce_dxf_workflow_status(value: Any) -> DxfWorkflowStatus | None:
        if isinstance(value, DxfWorkflowStatus):
            return value
        try:
            return DxfWorkflowStatus(str(value).strip().upper())
        except ValueError:
            return None

    @staticmethod
    def _normalized_sha256(value: Any) -> str:
        fingerprint = str(value or "").strip().upper()
        if len(fingerprint) != 64:
            return ""
        if any(character not in "0123456789ABCDEF" for character in fingerprint):
            return ""
        return fingerprint

    @staticmethod
    def _review_state_token(state: Mapping[str, Any]) -> str:
        serialized = json.dumps(
            state,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        )
        return hashlib.sha256(serialized.encode("utf-8")).hexdigest().upper()

    @staticmethod
    def _paused_review_failure(
        summary: str,
        *detail_lines: str,
    ) -> PausedReviewRelinkEvaluation:
        return PausedReviewRelinkEvaluation(
            status=PausedReviewRelinkStatus.VALIDATION_FAILED,
            plan=None,
            summary=summary,
            detail_lines=tuple(str(line) for line in detail_lines if str(line)),
        )

    def evaluate_paused_review_relink(
        self,
        request: PausedReviewRelinkRequest,
    ) -> PausedReviewRelinkEvaluation:
        """Stage an exact or candidate-recovered relink without mutation."""

        workflow_status = self._coerce_dxf_workflow_status(
            request.workflow_status
        )
        if workflow_status != DxfWorkflowStatus.REVIEW:
            return self._paused_review_failure(
                "目前不是可重新連結來源的 DXF Review。",
                "只有 REVIEW 狀態可以執行此操作。",
            )
        if not isinstance(request.saved_state, Mapping):
            return self._paused_review_failure(
                "DXF Review 缺少可恢復的狀態。"
            )

        saved_fingerprint = self._normalized_sha256(
            request.saved_state.get("source_fingerprint")
        )
        if not saved_fingerprint:
            return self._paused_review_failure(
                "DXF Review 缺少有效的來源 fingerprint。",
                "無法用檔名、路徑或檔案時間推測候選來源相同。",
            )

        try:
            candidate_info = self.dxf_asset_manager.file_info(
                request.candidate_path
            )
        except (ProjectPersistenceError, OSError, ValueError) as exc:
            return self._paused_review_failure(
                "候選 DXF 驗證失敗。",
                str(exc),
            )

        candidate_fingerprint = self._normalized_sha256(candidate_info.sha256)
        try:
            base_state_token = self._review_state_token(request.saved_state)
        except (TypeError, ValueError) as exc:
            return self._paused_review_failure(
                "DXF Review 狀態無法建立安全提交基準。",
                str(exc),
            )

        if candidate_fingerprint != saved_fingerprint:
            seed = PausedReviewRecoverySeed(
                candidate_path=candidate_info.path,
                candidate_fingerprint=candidate_fingerprint,
                base_state_token=base_state_token,
            )
            planner = self.paused_review_recovery_planner
            if planner is None:
                return PausedReviewRelinkEvaluation(
                    status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                    plan=None,
                    summary="候選 DXF 內容不同，但 recovery planner 尚未設定。",
                    detail_lines=("原 paused Review 狀態未變更。",),
                    recovery_seed=seed,
                )
            try:
                recovery = planner.plan(
                    seed.candidate_path,
                    seed.candidate_fingerprint,
                    request.saved_state,
                    seed.base_state_token,
                    material_specs=request.material_specs,
                )
            except Exception as exc:
                return PausedReviewRelinkEvaluation(
                    status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                    plan=None,
                    summary="候選 DXF staged recovery 失敗。",
                    detail_lines=(str(exc) or exc.__class__.__name__,),
                    recovery_seed=seed,
                )
            return self._paused_review_recovery_evaluation(seed, recovery)

        relinked_state = copy.deepcopy(dict(request.saved_state))
        relinked_state["source_path"] = str(candidate_info.path)
        relinked_state["source_fingerprint"] = candidate_fingerprint
        return PausedReviewRelinkEvaluation(
            status=PausedReviewRelinkStatus.EXACT_MATCH,
            plan=PausedReviewRelinkPlan(
                candidate_path=candidate_info.path,
                candidate_fingerprint=candidate_fingerprint,
                base_state_token=base_state_token,
                relinked_state=relinked_state,
            ),
            summary="已找到與 paused Review 完全相同的 DXF 來源。",
            detail_lines=("SHA-256 完全一致。",),
        )

    def _paused_review_recovery_evaluation(
        self,
        seed: PausedReviewRecoverySeed,
        recovery: Any,
    ) -> PausedReviewRelinkEvaluation:
        status_value = str(
            getattr(getattr(recovery, "status", ""), "value", getattr(recovery, "status", ""))
        ).strip().upper()
        detail_lines = tuple(
            str(line)
            for line in getattr(recovery, "detail_lines", ())
            if str(line)
        )
        recovery_summary = getattr(recovery, "summary", None)
        if status_value == PausedReviewRelinkStatus.INCOMPATIBLE_SOURCE.value:
            return PausedReviewRelinkEvaluation(
                status=PausedReviewRelinkStatus.INCOMPATIBLE_SOURCE,
                plan=None,
                summary="候選 DXF 無法安全恢復 paused Review。",
                detail_lines=detail_lines,
                recovery_seed=seed,
                recovery_summary=recovery_summary,
            )
        if status_value != PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE.value:
            return PausedReviewRelinkEvaluation(
                status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                plan=None,
                summary="候選 DXF staged recovery 驗證失敗。",
                detail_lines=detail_lines,
                recovery_seed=seed,
                recovery_summary=recovery_summary,
            )

        recovery_plan = getattr(recovery, "plan", None)
        stage = getattr(recovery_plan, "stage", None)
        if stage is None:
            return PausedReviewRelinkEvaluation(
                status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                plan=None,
                summary="候選 DXF recovery 缺少可提交 stage。",
                recovery_seed=seed,
                recovery_summary=recovery_summary,
            )
        try:
            stage_path = Path(stage.candidate_path).resolve()
            stage_fingerprint = self._normalized_sha256(
                stage.candidate_fingerprint
            )
            stage_token = str(stage.base_state_token).strip().upper()
            recovered_state = stage.copy_recovered_state()
            world_result = stage.world_result
        except (AttributeError, TypeError, ValueError, OSError) as exc:
            return PausedReviewRelinkEvaluation(
                status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                plan=None,
                summary="候選 DXF recovery stage 無法驗證。",
                detail_lines=(str(exc),),
                recovery_seed=seed,
                recovery_summary=recovery_summary,
            )
        if (
            stage_path != seed.candidate_path
            or stage_fingerprint != seed.candidate_fingerprint
            or stage_token != seed.base_state_token
            or not isinstance(recovered_state, dict)
        ):
            return PausedReviewRelinkEvaluation(
                status=PausedReviewRelinkStatus.VALIDATION_FAILED,
                plan=None,
                summary="候選 DXF recovery stage 與安全提交基準不一致。",
                recovery_seed=seed,
                recovery_summary=recovery_summary,
            )
        return PausedReviewRelinkEvaluation(
            status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
            plan=PausedReviewRelinkPlan(
                candidate_path=stage_path,
                candidate_fingerprint=stage_fingerprint,
                base_state_token=stage_token,
                relinked_state=copy.deepcopy(recovered_state),
                status=PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
                recovery_summary=recovery_summary,
                candidate_world_result=world_result,
            ),
            summary="候選 DXF 可安全建立 recovered Review，尚未採用。",
            detail_lines=detail_lines,
            recovery_seed=seed,
            recovery_summary=recovery_summary,
        )

    @staticmethod
    def _paused_review_commit_failure(
        summary: str,
        *detail_lines: str,
    ) -> PausedReviewRelinkCommitResult:
        return PausedReviewRelinkCommitResult(
            accepted=False,
            status=PausedReviewRelinkStatus.VALIDATION_FAILED,
            relinked_state=None,
            dxf_status_report=None,
            workflow_status=DxfWorkflowStatus.REVIEW,
            dirty_reason="",
            summary=summary,
            detail_lines=tuple(str(line) for line in detail_lines if str(line)),
        )

    def commit_paused_review_relink(
        self,
        plan: PausedReviewRelinkPlan,
        *,
        current_saved_state: Mapping[str, Any] | None,
        current_workflow_status: DxfWorkflowStatus,
    ) -> PausedReviewRelinkCommitResult:
        """Revalidate and return one atomic paused Review adoption result."""

        workflow_status = self._coerce_dxf_workflow_status(
            current_workflow_status
        )
        if plan.status not in {
            PausedReviewRelinkStatus.EXACT_MATCH,
            PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE,
        }:
            return self._paused_review_commit_failure(
                "DXF Review recovery plan 狀態無法提交。"
            )
        if workflow_status != DxfWorkflowStatus.REVIEW:
            return self._paused_review_commit_failure(
                "DXF Review 狀態已改變，未套用重新連結。"
            )
        if not isinstance(current_saved_state, Mapping):
            return self._paused_review_commit_failure(
                "DXF Review 缺少目前狀態，未套用重新連結。"
            )
        try:
            current_token = self._review_state_token(current_saved_state)
        except (TypeError, ValueError) as exc:
            return self._paused_review_commit_failure(
                "目前 DXF Review 狀態無法驗證。",
                str(exc),
            )
        if current_token != plan.base_state_token:
            return self._paused_review_commit_failure(
                "DXF Review 狀態已在驗證後變更，未套用舊的重新連結結果。"
            )

        try:
            candidate_info = self.dxf_asset_manager.file_info(plan.candidate_path)
        except (ProjectPersistenceError, OSError, ValueError) as exc:
            return self._paused_review_commit_failure(
                "候選 DXF 在提交前重新驗證失敗。",
                str(exc),
            )
        candidate_fingerprint = self._normalized_sha256(candidate_info.sha256)
        if candidate_fingerprint != plan.candidate_fingerprint:
            return self._paused_review_commit_failure(
                "候選 DXF 在驗證後已被修改，未套用重新連結。"
            )

        relinked_fingerprint = self._normalized_sha256(
            plan.relinked_state.get("source_fingerprint")
        )
        try:
            relinked_path = Path(
                str(plan.relinked_state.get("source_path", ""))
            ).resolve()
        except (OSError, ValueError):
            relinked_path = Path()
        if (
            relinked_fingerprint != plan.candidate_fingerprint
            or relinked_path != candidate_info.path
        ):
            return self._paused_review_commit_failure(
                "Recovered Review 的候選來源參照不一致，未套用重新連結。"
            )

        compatible = (
            plan.status
            == PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE
        )
        summary = (
            "Recovered DXF Review 已採用，等待儲存專案。"
            if compatible
            else "Paused DXF Review 來源已重新連結，等待儲存專案。"
        )
        try:
            status_report = self.dxf_asset_manager.accepted_relink_report(
                candidate_info.path,
                summary=summary,
            )
        except (ProjectPersistenceError, OSError, ValueError) as exc:
            return self._paused_review_commit_failure(
                "候選 DXF 在建立來源狀態時驗證失敗。",
                str(exc),
            )
        return PausedReviewRelinkCommitResult(
            accepted=True,
            status=plan.status,
            relinked_state=copy.deepcopy(plan.relinked_state),
            dxf_status_report=status_report,
            workflow_status=DxfWorkflowStatus.REVIEW,
            dirty_reason="DXF Review 來源已重新連結，尚未保存管理副本",
            summary=summary,
            detail_lines=(
                (
                    "候選重新辨識結果與 recovered Review state 已通過提交驗證。"
                    if compatible
                    else "SHA-256 完全一致；既有 Review 狀態已完整保留。"
                ),
            ),
            recovery_summary=plan.recovery_summary,
            candidate_world_result=plan.candidate_world_result,
        )

    def relink_dxf(self, request: RelinkDxfRequest) -> RelinkDxfResult:
        """Evaluate an imported DXF candidate without mutating project state."""

        if not isinstance(request.candidate_state, Mapping):
            raise ValueError("DXF 重新連結缺少候選解析資料")

        candidate_state = request.candidate_state
        if isinstance(request.saved_state, Mapping):
            compatibility = self.dxf_compatibility_checker.compare(
                request.saved_state,
                candidate_state,
                request.project_rows,
            )
            relinked_state = (
                self.dxf_compatibility_checker.merge_source_references(
                    request.saved_state,
                    candidate_state,
                    compatibility,
                    source_path=request.candidate_path,
                )
                if compatibility.compatible
                else None
            )
        else:
            compatibility = (
                self.dxf_compatibility_checker.compare_candidate_to_solver(
                    candidate_state,
                    request.project_rows,
                )
            )
            relinked_state = (
                self.dxf_compatibility_checker.adopt_candidate_state_for_solver(
                    candidate_state,
                    compatibility,
                    source_path=request.candidate_path,
                )
                if compatibility.compatible
                else None
            )

        detail_lines = compatibility.summary_lines()
        if relinked_state is None:
            status = self.dxf_asset_manager.rejected_relink_report(
                request.candidate_path,
                status=compatibility.status,
                messages=detail_lines,
            )
            return RelinkDxfResult(
                accepted=False,
                relinked_state=None,
                dxf_status_report=status,
                compatibility_report=compatibility,
                summary="DXF 重新連結尚未通過",
                detail_lines=detail_lines,
            )

        summary = "DXF 幾何相容性已確認"
        return RelinkDxfResult(
            accepted=True,
            relinked_state=relinked_state,
            dxf_status_report=self.dxf_asset_manager.accepted_relink_report(
                request.candidate_path,
                summary=summary,
            ),
            compatibility_report=compatibility,
            summary=summary,
            detail_lines=detail_lines,
        )


__all__ = [
    "ApplyDxfReviewRequest",
    "ApplyDxfReviewResult",
    "BuildProjectPayloadRequest",
    "HydratedProject",
    "LoadProjectResult",
    "PausedReviewRelinkCommitResult",
    "PausedReviewRelinkEvaluation",
    "PausedReviewRelinkPlan",
    "PausedReviewRelinkRequest",
    "PausedReviewRelinkStatus",
    "PausedReviewRecoveryPlannerPort",
    "PausedReviewRecoverySeed",
    "PROJECT_DXF_BINDING_FIELDS",
    "ProjectService",
    "ProjectInputChangePlan",
    "RelinkDxfRequest",
    "RelinkDxfResult",
    "SaveProjectRequest",
    "SaveProjectResult",
]
