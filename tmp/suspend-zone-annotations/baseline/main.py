import copy
import json
import logging
import math
from bracing_optimizer.presentation.support_facts import format_jack_placements, format_support_issue_details
import os
import shutil
import sys
import threading
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Dict, Optional

import tkinter as tk
from tkinter import filedialog, font as tkfont, messagebox, scrolledtext, simpledialog, ttk

import ezdxf

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
plt.rcParams["font.sans-serif"] = ["Microsoft JhengHei"]
plt.rcParams["axes.unicode_minus"] = False
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

from app_dependencies import AppDependencies
from bootstrap import build_dependencies, build_project_service
from bracing_optimizer.infrastructure.cad_builder import (
    POLL_INTERVAL_MS,
)
from bracing_optimizer.application.project_data import (
    GEOMETRY_TABLES,
    REQUIRED_RC_SPEC,
    ProjectDataModel,
)
from bracing_optimizer.application.material_spec_editing import (
    MaterialSpecEditError,
    MaterialSpecEditOperation,
    MaterialSpecEditRequest,
    MaterialSpecEditStatus,
    MaterialSpecEditing,
    material_spec_key,
)
from bracing_optimizer.application.project_data import (
    TABLE_COLUMNS as PROJECT_TABLE_COLUMNS,
)
from bracing_optimizer.application.solver_input_builder import (
    InventoryLookup,
    SolverInputBuildError,
    format_support_input_build_error,
    UNLIMITED_INVENTORY_QTY,
)
from dxf_import.dialog import (
    DXFImportDialog,
    DXFImportDialogOutcome,
    confirm_review_recovery,
)
from dxf_import.models import (
    CoordinateSystem,
    DXFImportError,
)
from dxf_import.source_exclusion import (
    review_state_matches_source,
    source_file_fingerprint,
)
from bracing_optimizer.application.waler_solver_guard import WalerSolverBusyGuard
from bracing_optimizer.application.solver_operation_registry import (
    SolverKind,
    SolverOperationRegistry,
    SnapshotState,
)
from bracing_optimizer.application.optimize_single_support import OptimizeSingleSupport, preflight_single_support
from bracing_optimizer.application.single_support_input import (
    SingleSupportInputBuilder, SupportSourceSelectionRequired,
)
from bracing_optimizer.application.single_support_adoption import stage_single_support_adoption
from bracing_optimizer.presentation.dialogs.single_support_solver_dialog import (
    SingleSupportSelectionDialog, SingleSupportSolverDialog,
)
from bracing_optimizer.presentation.cad_view_interaction import (
    CADViewInteractionController,
)
from bracing_optimizer.presentation.field_labels import build_table_column_labels
from bracing_optimizer.presentation.project_navigation import (
    NavigationGuardOutcome,
    ProjectSaveOutcome,
    ProjectSaveStatus,
)
from bracing_optimizer.infrastructure.dxf_result_export import (
    DXFExportMode,
    DXFResultExportError,
    ExportPiece,
    MemberExportPlan,
    export_results_to_dxf,
    resolve_dxf_export_context,
)
from bracing_optimizer.infrastructure.excel_result_export import (
    ExcelResultExportError,
)
from bracing_optimizer.infrastructure.project_persistence import (
    DxfStatus,
    DxfWorkflowStatus,
    ProjectPersistenceError,
)
from bracing_optimizer.application.project_service import (
    ApplyDxfReviewRequest,
    BuildProjectPayloadRequest,
    PausedReviewRelinkRequest,
    PausedReviewRelinkStatus,
    PROJECT_DXF_BINDING_FIELDS,
    RelinkDxfRequest,
    SaveProjectRequest,
)
from bracing_optimizer.application.plan_editing import SupportPlanEditing, WalerPlanEditing
from bracing_optimizer.application.support_comparison import (
    export_support_provenance, support_comparison_view, SupportComparisonSemantics,
)
from bracing_optimizer.application.project_results import (
    MaterialDetailBuildError,
    ProjectResultModel,
)
from bracing_optimizer.application.project_state_transactions import (
    CadEventMutationOutcome,
    ProjectStateMutationOutcome,
)
from bracing_optimizer.application.optimize_waler import (
    is_rc_waler_material,
    partition_waler_optimization_inputs,
)
from bracing_optimizer.application.project_validation import ProjectDataValidator
from bracing_optimizer.presentation.member_draft import EngineeringMemberEditing, member_source_facts
from bracing_optimizer.application.project_solver_readiness import ProjectSolverReadiness
from bracing_optimizer.application.project_checks import ProjectCheckReport, check_project
from bracing_optimizer.application.project_solver_readiness import CalculationOperation
from bracing_optimizer.application.software_information import SoftwareInformation
from bracing_optimizer.infrastructure.software_history import SoftwareHistoryRepository
from bracing_optimizer.product_metadata import PRODUCT_IDENTITY
from bracing_optimizer.presentation import (
    MainPreviewSurface,
    PreviewNavigationToolbar,
    PreviewTargetKey,
    ProjectSelectionDialog,
    SolverDialogThreadBridge,
    SoftwareInformationDialog,
    SupportSolverDialog,
    TextRedirector,
    WalerSelectionDialog,
    WalerGlobalSolverDialog,
    WalerSolverDialog,
    ZoningSelectionDialog,
    format_result_list,
    format_result_value,
    format_waler_score_breakdown,
)
from window_layout import (
    _active_monitor_work_areas,
    configure_responsive_dialog,
    fit_window_geometry_to_work_areas,
)


RESOURCE_DIR = Path(__file__).resolve().parent
APP_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else RESOURCE_DIR
)
LOGGER = logging.getLogger(__name__)
APP_ICON_DIR = RESOURCE_DIR / "assets" / "app_icon"
APP_ICON_PNG_PATHS = tuple(
    APP_ICON_DIR / f"support_optimizer_transparent_{size}.png"
    for size in (256, 64, 32, 16)
)
APP_ICON_ICO_PATH = APP_ICON_DIR / "support_optimizer_transparent.ico"
WINDOWS_APP_USER_MODEL_ID = "SupportOptimizer.Desktop"


def _set_windows_app_user_model_id() -> None:
    """Give Windows a stable taskbar identity before Tk creates a window."""

    if sys.platform != "win32":
        return
    try:
        import ctypes

        result = ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            WINDOWS_APP_USER_MODEL_ID
        )
        if result != 0:
            LOGGER.warning("Windows AppUserModelID setup returned HRESULT %s", result)
    except (AttributeError, OSError):
        LOGGER.warning("Windows AppUserModelID setup failed", exc_info=True)


def _apply_application_icon(root: tk.Tk) -> None:
    """Apply Tk photo icons and the native Windows multi-size ICO."""

    if sys.platform == "win32":
        try:
            icon_path = str(APP_ICON_ICO_PATH)
            # Set the class default for future Toplevel windows, then set the
            # already-created root explicitly so Windows receives both its
            # large and small per-window icon handles.
            root.iconbitmap(default=icon_path)
            root.iconbitmap(icon_path)
            return
        except (OSError, tk.TclError):
            LOGGER.warning(
                "Unable to apply native Windows app icon: %s",
                APP_ICON_ICO_PATH,
                exc_info=True,
            )

    # iconphoto and iconbitmap override one another on Windows.  PNG photos
    # are the portable path and the Windows fallback when ICO loading fails.
    icon_photos = []
    for icon_path in APP_ICON_PNG_PATHS:
        try:
            icon_photos.append(tk.PhotoImage(master=root, file=str(icon_path)))
        except (OSError, tk.TclError):
            LOGGER.warning("Unable to load Tk app icon: %s", icon_path, exc_info=True)

    if icon_photos:
        try:
            root.iconphoto(True, *icon_photos)
        except tk.TclError:
            LOGGER.warning("Unable to apply Tk app icon photos", exc_info=True)
        # Tk keeps image names, while Python owns the PhotoImage objects.
        root._support_optimizer_icon_photos = tuple(icon_photos)


@dataclass(frozen=True)
class WalerGlobalApplyOutcome:
    """Distinguish data commit from best-effort UI refresh."""

    committed: bool
    refreshed: bool
    error: str = ""
    refresh_error: str = ""


def point_on_line_by_station(start_x, start_y, end_x, end_y, station):
    """
    根據起點、終點與沿線 station 距離，回傳該點的 X,Y 座標。
    station 是從起點沿著線段方向量測的距離，單位 mm。
    """
    dx = end_x - start_x
    dy = end_y - start_y
    length = math.hypot(dx, dy)
    if length <= 0:
        return None
    ratio = station / length
    x = start_x + ratio * dx
    y = start_y + ratio * dy
    return x, y


def load_ascii_art(code):
    code = str(code or "").strip()
    if not code:
        return None
    if code != Path(code).name or "/" in code or "\\" in code:
        return None

    art_path = RESOURCE_DIR / "picture" / f"{code}.txt"
    if not art_path.is_file():
        return None

    for encoding in ("utf-8", "utf-8-sig", "cp950"):
        try:
            return art_path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return art_path.read_text(encoding="utf-8", errors="replace")


def calculate_ascii_art_font_size(line_count, max_width):
    font_size = 10
    if max_width > 800:
        font_size = 3
    elif max_width > 600:
        font_size = 4
    elif max_width > 450:
        font_size = 5
    elif max_width > 350:
        font_size = 6
    elif max_width > 250:
        font_size = 7
    elif max_width > 150:
        font_size = 8

    if line_count > 150:
        font_size -= 1
    if line_count > 250:
        font_size -= 1

    return max(3, font_size)


class SupportInputApp(EngineeringMemberEditing):
    WINDOW_TITLE = "開挖支撐系統幾何資料輸入介面"
    EXPORT_BASE_FIGSIZE = (16, 10)
    EXPORT_DPI = 100
    EXPORT_SCALE_OPTIONS = (100, 200, 400, 800)
    EXPORT_STATUS_POSITION = (0.125, 0.02)
    EXPORT_STATUS_FONT_SIZE = 10
    PREVIEW_SCROLL_DEBOUNCE_MS = 60
    PREVIEW_EMBEDDED_ACTIVE = "EMBEDDED_ACTIVE"
    PREVIEW_POPOUT_STAGING = "POPOUT_STAGING"
    PREVIEW_POPOUT_ACTIVE = "POPOUT_ACTIVE"
    PREVIEW_EMBEDDED_STAGING = "EMBEDDED_STAGING"
    PREVIEW_RECOVERY_PLACEHOLDER = "RECOVERY_PLACEHOLDER"
    PREVIEW_CLOSING = "CLOSING"
    TABLE_COLUMNS = PROJECT_TABLE_COLUMNS
    STRUT_BRACE_LENGTH_FIELDS = (
        ("FromBraceToWalerStartLen", "起點角撐長度(往圍令起點)"),
        ("FromBraceToWalerEndLen", "起點角撐長度(往圍令終點)"),
        ("ToBraceToWalerStartLen", "終點角撐長度(往圍令起點)"),
        ("ToBraceToWalerEndLen", "終點角撐長度(往圍令終點)"),
    )
    STRUT_SUMMARY_COLUMNS = (
        "No",
        "StrutID",
        "SharedLayoutGroup",
        "FromWaler",
        "ToWaler",
        "material_spec",
        "JackCount",
        "TargetJackRegions",
        "Zoning",
    )
    GEOMETRY_SUMMARY_COLUMNS = {
        "walers": ("No", "WalerID", "SharedLayoutGroup", "material_spec"),
        "braces": ("No", "BraceID", "FromWaler", "ToWaler"),
    }
    DXF_BINDING_FIELDS = PROJECT_DXF_BINDING_FIELDS
    DXF_BINDING_STALE_KEY = "project_binding_stale"
    DXF_BINDING_STALE_REASON_KEY = "project_binding_stale_reason"
    PROJECT_WARNING_DXF_STATUSES = frozenset({
        DxfStatus.MANAGED_COPY_MODIFIED,
        DxfStatus.SOURCE_MODIFIED,
        DxfStatus.MISSING,
        DxfStatus.RELINK_REQUIRED,
        DxfStatus.BINDING_REQUIRED,
        DxfStatus.LEGACY_NO_STATE,
        DxfStatus.INCOMPATIBLE,
        DxfStatus.GEOMETRY_COMPATIBLE,
    })
    PROJECT_PENDING_SAVE_DXF_STATUSES = frozenset({
        DxfStatus.RUNTIME_READY,
        DxfStatus.VERIFIED_PENDING_SAVE,
    })

    def _current_dxf_workflow_status(self):
        raw = getattr(self, "dxf_workflow_status", None)
        if isinstance(raw, DxfWorkflowStatus):
            return raw
        if raw is not None:
            try:
                return DxfWorkflowStatus(str(raw).strip().upper())
            except ValueError:
                pass
        return (
            DxfWorkflowStatus.COMPLETED
            if isinstance(getattr(self, "dxf_last_import_debug", None), Mapping)
            else DxfWorkflowStatus.NONE
        )

    def _transition_dxf_workflow(self, target):
        target = (
            target
            if isinstance(target, DxfWorkflowStatus)
            else DxfWorkflowStatus(str(target).strip().upper())
        )
        current = self._current_dxf_workflow_status()
        legal = {
            DxfWorkflowStatus.NONE: {
                DxfWorkflowStatus.NONE,
                DxfWorkflowStatus.REVIEW,
            },
            DxfWorkflowStatus.REVIEW: {
                DxfWorkflowStatus.REVIEW,
                DxfWorkflowStatus.COMPLETED,
            },
            DxfWorkflowStatus.COMPLETED: {DxfWorkflowStatus.COMPLETED},
        }
        if target not in legal[current]:
            raise RuntimeError(
                f"不允許的 DXF workflow transition：{current.value} → {target.value}"
            )
        self.dxf_workflow_status = target
        self._refresh_dxf_workflow_ui()

    def _project_display_name(self):
        path = getattr(self, "current_project_path", None)
        if path is None:
            return "未命名專案"
        path = Path(path)
        return path.parent.name if path.name == "project.json" else path.stem

    def _project_is_saved(self):
        return (
            getattr(self, "current_project_path", None) is not None
            and not getattr(self, "project_dirty", False)
        )

    def _update_window_title(self):
        dirty = " *" if getattr(self, "project_dirty", False) else ""
        title = f"{self.WINDOW_TITLE} - {self._project_display_name()}{dirty}"
        root = getattr(self, "root", None)
        if root is not None and hasattr(root, "title"):
            root.title(title)
        self._refresh_project_status_display()

    def _mark_project_dirty(self, reason=""):
        self.project_dirty = True
        if reason:
            self.project_dirty_reason = str(reason)
        self._update_window_title()

    def _clear_project_dirty(self):
        self.project_dirty = False
        self.project_dirty_reason = ""
        self._update_window_title()

    def _current_runtime_outcome(self):
        """Capture all formal runtime references without copying or mutating them."""

        return ProjectStateMutationOutcome(
            project_data=self._ensure_project_data(),
            project_results=self._ensure_project_results(),
            solver_memory=getattr(self, "solver_memory", {}),
            support_candidate_cache=getattr(
                self, "support_candidate_cache", {}
            ),
            dxf_workflow_status=getattr(
                self, "dxf_workflow_status", DxfWorkflowStatus.NONE
            ),
            dxf_review_session=getattr(self, "dxf_review_session", None),
            dxf_last_import_debug=getattr(
                self, "dxf_last_import_debug", None
            ),
            dxf_asset=getattr(self, "dxf_asset", None),
            dxf_asset_status_report=getattr(
                self, "dxf_asset_status_report", None
            ),
            last_dxf_compatibility_report=getattr(
                self, "last_dxf_compatibility_report", None
            ),
            last_dxf_recovery_summary=getattr(
                self, "last_dxf_recovery_summary", None
            ),
            last_cad_validation_report=getattr(
                self, "last_cad_validation_report", None
            ),
            current_project_path=getattr(self, "current_project_path", None),
            project_dirty=bool(getattr(self, "project_dirty", False)),
            project_dirty_reason=str(
                getattr(self, "project_dirty_reason", "") or ""
            ),
        )

    def _commit_runtime_outcome(self, outcome):
        """Commit by plain reference/scalar assignment only.

        All validation, copying, serialization, cache construction and UI work
        belongs before or after this method.
        """

        self.project_data = outcome.project_data
        self._project_results = outcome.project_results
        self.solver_memory = outcome.solver_memory
        self.support_candidate_cache = outcome.support_candidate_cache
        self.dxf_workflow_status = outcome.dxf_workflow_status
        self.dxf_review_session = outcome.dxf_review_session
        self.dxf_last_import_debug = outcome.dxf_last_import_debug
        self.dxf_asset = outcome.dxf_asset
        self.dxf_asset_status_report = outcome.dxf_asset_status_report
        self.last_dxf_compatibility_report = outcome.last_dxf_compatibility_report
        self.last_dxf_recovery_summary = outcome.last_dxf_recovery_summary
        self.last_cad_validation_report = outcome.last_cad_validation_report
        self.current_project_path = outcome.current_project_path
        self.project_dirty = outcome.project_dirty
        self.project_dirty_reason = outcome.project_dirty_reason

    def _refresh_projection_guard_ui(self):
        self._sync_main_menu_projection()

    def _mark_projection_stale(self, error):
        self.projection_stale = True
        self.projection_error = str(error)
        try:
            self._refresh_projection_guard_ui()
        except Exception:
            LOGGER.exception("Projection guard UI refresh failed")

    def _project_after_commit(self, callback):
        try:
            return callback()
        except Exception as exc:
            self._mark_projection_stale(exc)
            raise

    def _ensure_mutation_allowed(self):
        if getattr(self, "cad_ack_unresolved_event_id", None) is not None:
            raise RuntimeError(
                "CAD 事件已套用但 ACK 尚未完成；請先處理待確認事件。"
            )
        if getattr(self, "projection_stale", False):
            raise RuntimeError(
                "畫面尚未完整重新整理；請先按「重新整理全部畫面」。"
            )

    def _ensure_calculation_allowed(self):
        self._ensure_mutation_allowed()
        from bracing_optimizer.application.elevation_validation import require_valid_project
        require_valid_project(self._ensure_project_data())

    def _project_all_runtime_state(self):
        for table_name in (
            "walers",
            "struts",
            "braces",
            "inventory",
            "material_specs",
        ):
            self._refresh_tree(table_name)
        self._refresh_results_tree()
        self._update_material_summary()
        self.update_preview()
        self._refresh_project_status_display()
        self._refresh_dxf_workflow_ui()
        self._refresh_cad_import_status()
        if hasattr(self, "notebook"):
            self._sync_current_table_from_active_tabs()
        if hasattr(self, "context_toolbar"):
            self._update_context_toolbar()
        self._update_project_action_states()
        self._update_window_title()

    def _reproject_all_from_committed_state(self):
        """User recovery entry; only a fully successful pass unlocks editing."""

        try:
            self._project_all_runtime_state()
        except Exception as exc:
            self._mark_projection_stale(exc)
            try:
                messagebox.showerror(
                    "重新整理失敗",
                    f"畫面仍維持鎖定：\n{exc}",
                    parent=getattr(self, "root", None),
                )
            except Exception:
                pass
            return False
        self.projection_stale = False
        self.projection_error = ""
        self._refresh_projection_guard_ui()
        if getattr(self, "cad_import_enabled", False):
            self._schedule_cad_event_poll()
        return True

    def _ensure_project_services(self):
        service = getattr(self, "project_service", None)
        if service is not None:
            if not hasattr(self, "dxf_asset_manager"):
                self.dxf_asset_manager = service.dxf_asset_manager
            if not hasattr(self, "dxf_compatibility_checker"):
                self.dxf_compatibility_checker = (
                    service.dxf_compatibility_checker
                )
            return self.dxf_asset_manager

        manager = getattr(self, "dxf_asset_manager", None)
        checker = getattr(self, "dxf_compatibility_checker", None)
        service = build_project_service(manager, checker)
        self.project_service = service
        self.dxf_asset_manager = service.dxf_asset_manager
        self.dxf_compatibility_checker = service.dxf_compatibility_checker
        return self.dxf_asset_manager

    def _ensure_project_service(self):
        self._ensure_project_services()
        service = getattr(self, "project_service", None)
        if (
            service is None
            or service.dxf_asset_manager is not self.dxf_asset_manager
            or service.dxf_compatibility_checker
            is not self.dxf_compatibility_checker
        ):
            service = build_project_service(
                self.dxf_asset_manager,
                self.dxf_compatibility_checker,
            )
            self.project_service = service
        return service

    def _ensure_project_data(self):
        model = self.__dict__.get("project_data")
        if model is None:
            model = ProjectDataModel()
            self.project_data = model
        return model

    def _ensure_project_results(self):
        model = self.__dict__.get("_project_results")
        if model is None:
            model = ProjectResultModel()
            self._project_results = model
        return model

    def _ensure_solver_input_builders(self):
        try:
            return self.support_input_builder, self.waler_input_builder
        except AttributeError as exc:
            raise RuntimeError("Solver Input Builder 尚未由 bootstrap 注入。") from exc

    def _ensure_waler_solver_guard(self):
        guard = getattr(self, "waler_solver_guard", None)
        if guard is None:
            guard = WalerSolverBusyGuard()
            self.waler_solver_guard = guard
        return guard

    def _ensure_solver_operation_registry(self):
        registry = getattr(self, "solver_operation_registry", None)
        if registry is None:
            registry = SolverOperationRegistry()
            self.solver_operation_registry = registry
        return registry

    def _show_waler_solver_busy(self, workflow):
        LOGGER.warning("%s Waler blocked by busy guard", workflow)
        registry = self._ensure_solver_operation_registry()
        message = (
            "前一次計算正在停止，請稍後再試"
            if registry.has_stale_running_waler()
            else "目前已有圍令計算正在執行，請等待完成後再試。"
        )
        messagebox.showwarning("圍令計算中", message, parent=self.root)
        self.show_result(message)

    def _apply_dependencies(self, dependencies: AppDependencies) -> None:
        """Attach one dependency graph without constructing implementations."""

        self.dependencies = dependencies
        self.inventory_repository = dependencies.inventory_repository
        self.project_service = dependencies.project_service
        # Compatibility aliases remain while the last status-only calls move
        # behind ProjectService.  They always point at the same injected graph.
        self.dxf_asset_manager = self.project_service.dxf_asset_manager
        self.dxf_compatibility_checker = (
            self.project_service.dxf_compatibility_checker
        )
        self.support_input_builder = dependencies.support_input_builder
        self.waler_input_builder = dependencies.waler_input_builder
        self.cad_event_watcher = dependencies.cad_event_watcher
        self.cad_event_mapper = dependencies.cad_event_mapper
        self.excel_result_exporter = dependencies.excel_result_exporter
        self.make_waler_optimizer = dependencies.make_waler_optimizer
        self.make_waler_global_optimizer = dependencies.make_waler_global_optimizer
        self.waler_solver_guard = dependencies.waler_solver_guard
        self.make_support_optimizer = dependencies.make_support_optimizer
        self.default_inventory_path = Path(dependencies.default_inventory_path)
        self.data_dir = self.default_inventory_path.parent
        self.project_cases_dir = Path(dependencies.project_cases_dir)

    @property
    def walers(self):
        return self._ensure_project_data().walers

    @walers.setter
    def walers(self, rows):
        self._ensure_project_data().replace_table("walers", rows)

    @property
    def struts(self):
        return self._ensure_project_data().struts

    @struts.setter
    def struts(self, rows):
        self._ensure_project_data().replace_table("struts", rows)

    @property
    def braces(self):
        return self._ensure_project_data().braces

    @braces.setter
    def braces(self, rows):
        self._ensure_project_data().replace_table("braces", rows)

    @property
    def inventory(self):
        return self._ensure_project_data().inventory

    @inventory.setter
    def inventory(self, rows):
        self._ensure_project_data().replace_table("inventory", rows)

    @property
    def material_specs(self):
        return self._ensure_project_data().material_specs

    @material_specs.setter
    def material_specs(self, rows):
        self._ensure_project_data().replace_table("material_specs", rows)

    @property
    def result_items(self):
        return self._ensure_project_results().result_items

    @result_items.setter
    def result_items(self, items):
        self._ensure_project_results().result_items = items

    @property
    def project_result(self):
        return self._ensure_project_results().persisted_payload

    @project_result.setter
    def project_result(self, payload):
        self._ensure_project_results().persisted_payload = payload

    @property
    def last_calculated_time(self):
        return self._ensure_project_results().last_calculated_time

    @last_calculated_time.setter
    def last_calculated_time(self, value):
        self._ensure_project_results().last_calculated_time = value

    def __init__(
        self,
        root,
        dependencies: AppDependencies | None = None,
    ):
        self.root = root
        self.root.title(self.WINDOW_TITLE)
        self.main_ui_state = self._load_main_ui_state()
        self._last_normal_geometry = self._restore_main_window_geometry()
        primary_area = self._main_work_areas[0]
        self.root.minsize(
            min(900, primary_area[2] - primary_area[0]),
            min(600, primary_area[3] - primary_area[1]),
        )
        self.root.resizable(True, True)
        self.root.bind("<Configure>", self._on_main_window_configure)

        dependencies = dependencies or build_dependencies(
            resource_dir=RESOURCE_DIR,
            app_dir=APP_DIR,
        )
        self.project_data = ProjectDataModel.new_project()
        self._project_results = ProjectResultModel()
        self._apply_dependencies(dependencies)
        self.current_project_path = None
        self.project_dirty = False
        self.project_dirty_reason = ""
        self.projection_stale = False
        self.projection_error = ""
        self.dxf_asset = None
        self.dxf_asset_status_report = self.project_service.inspect_dxf_state(
            None, None, None
        )
        self.last_dxf_compatibility_report = None
        self.last_dxf_recovery_summary = None
        self.solver_memory = {}
        self.support_candidate_cache = {}
        self.solver_operation_registry = SolverOperationRegistry()
        self.cad_import_enabled = True
        self.dxf_dialog_active = False
        self.dxf_import_status = "尚未執行 DXF 批次匯入"
        self.dxf_import_error = ""
        self.cad_import_status = "等待 CAD 事件"
        self.cad_last_event = None
        self.cad_last_error = None
        self.cad_ack_unresolved_event_id = None
        self.cad_ack_unresolved_event = None
        self.last_cad_validation_report = None
        self.dxf_last_import_debug = None
        self.dxf_workflow_status = DxfWorkflowStatus.NONE
        self.dxf_review_session = None
        self._cad_poll_after_id = None
        self.project_cases_dir.mkdir(parents=True, exist_ok=True)
        self.inventory = self._load_default_inventory()

        self.table_columns = {
            table_name: list(columns)
            for table_name, columns in self.TABLE_COLUMNS.items()
        }

        self.table_tab_labels = {
            "walers": "圍令",
            "struts": "支撐",
            "braces": "斜撐",
            "inventory": "機料庫存",
            "material_specs": "材料規格",
        }
        self.workspace_tab_labels = {
            "engineering": "工程配置",
            "materials": "材料設定",
            "analysis": "分析結果",
        }
        self.settings_tab_label = self.workspace_tab_labels["materials"]

        self.table_column_labels = build_table_column_labels()

        self.numeric_columns = {
            "walers": ["StartX", "StartY", "EndX", "EndY"],
            "struts": [
                "StartX",
                "StartY",
                "EndX",
                "EndY",
                "FromBraceToWalerStartLen",
                "FromBraceToWalerEndLen",
                "ToBraceToWalerStartLen",
                "ToBraceToWalerEndLen",
                "JackCount",
            ],
            "braces": ["StartX", "StartY", "EndX", "EndY"],
            "inventory": ["Length", "Qty"],
            "material_specs": [],
        }

        self.treeviews = {}
        self.current_table = "walers"
        self.editing_entry = None
        self.editing_context = None
        self._preview_project_scope = 0
        self._preview_selected_key = None
        self._preview_host_mode = self.PREVIEW_EMBEDDED_ACTIVE
        self._preview_transition_generation = 0
        self._preview_transition_source = None
        self._preview_transition_origin_mode = None
        self._preview_projection_generation = 0
        self._preview_pending_refresh = False
        self._preview_last_committed_snapshot = None
        self._active_preview_surface = None
        self._preview_staged_surface = None
        self._preview_staged_window = None
        self._preview_host = None
        self._preview_placeholder = None
        self._embedded_preview_surface = None
        self._preview_popout_window = None
        self._preview_popout_surface = None
        self._preview_failure_reported_generation = None

        self._build_ui()
        self._load_initial_data()
        self.root.after(300, self._restore_main_paned_position)
        if bool(self.main_ui_state.get("maximized", False)):
            self.root.after_idle(lambda: self._set_main_window_maximized(True))
        self.update_preview()
        self._schedule_cad_event_poll()
        self.root.protocol("WM_DELETE_WINDOW", self._on_main_window_close)

    def _build_ui(self):
        self._build_project_menu_and_toolbar()

        self.main_paned = ttk.PanedWindow(self.root, orient="horizontal")
        self.main_paned.pack(fill="both", expand=True)

        self.left_frame = ttk.Frame(self.main_paned, width=800)
        self.right_frame = ttk.Frame(self.main_paned, width=800)
        self.main_paned.add(self.left_frame, weight=1)
        self.main_paned.add(self.right_frame, weight=1)

        self.notebook = ttk.Notebook(self.left_frame)
        self.notebook.pack(fill="both", expand=True, padx=8, pady=8)
        self.notebook.bind("<<NotebookTabChanged>>", self._on_tab_changed)

        self.engineering_workspace = ttk.Frame(self.notebook)
        self.notebook.add(
            self.engineering_workspace,
            text=self.workspace_tab_labels["engineering"],
        )
        self.engineering_notebook = ttk.Notebook(self.engineering_workspace)
        self.engineering_notebook.pack(fill="both", expand=True, padx=4, pady=4)
        self.engineering_notebook.bind(
            "<<NotebookTabChanged>>",
            self._on_engineering_tab_changed,
        )
        self._create_strut_tab(parent_notebook=self.engineering_notebook)
        self._create_geometry_table_tab(
            "walers",
            self.table_tab_labels["walers"],
            parent_notebook=self.engineering_notebook,
        )
        self._create_geometry_table_tab(
            "braces",
            self.table_tab_labels["braces"],
            parent_notebook=self.engineering_notebook,
        )
        self._create_dxf_import_tab(parent_notebook=self.engineering_notebook)
        self._create_cad_import_tab(parent_notebook=self.engineering_notebook)

        self.materials_workspace = ttk.Frame(self.notebook)
        self.notebook.add(
            self.materials_workspace,
            text=self.workspace_tab_labels["materials"],
        )
        self.materials_notebook = ttk.Notebook(self.materials_workspace)
        self.materials_notebook.pack(fill="both", expand=True, padx=4, pady=4)
        self.settings_notebook = self.materials_notebook
        self._create_table_tab(
            "material_specs",
            self.table_tab_labels["material_specs"],
            parent_notebook=self.materials_notebook,
        )
        self._create_table_tab(
            "inventory",
            self.table_tab_labels["inventory"],
            parent_notebook=self.materials_notebook,
        )
        self.materials_notebook.bind(
            "<<NotebookTabChanged>>",
            self._on_settings_tab_changed,
        )

        self.analysis_workspace = ttk.Frame(self.notebook)
        self.results_tab = self.analysis_workspace
        self.notebook.add(
            self.analysis_workspace,
            text=self.workspace_tab_labels["analysis"],
        )
        self._create_results_tab(parent=self.analysis_workspace)

        self.context_toolbar = ttk.Frame(self.root)
        # Reserve the action row before the expanding workspace is laid out.
        # Otherwise the workspace's requested height can push these controls
        # below the visible client area on 1024x768 projectors.
        self.context_toolbar.pack(
            side="bottom",
            fill="x",
            padx=8,
            pady=4,
            before=self.main_paned,
        )

        self.context_toolbar_context_var = tk.StringVar(value="目前區域：圍令")
        ttk.Label(
            self.context_toolbar,
            textvariable=self.context_toolbar_context_var,
            font=("Microsoft JhengHei", 9, "bold"),
            foreground="#37474f",
        ).pack(side="left", padx=(4, 10))
        ttk.Separator(self.context_toolbar, orient="vertical").pack(
            side="left",
            fill="y",
            padx=(0, 6),
        )

        self.context_toolbar_buttons = {}

        def add_context_button(name, text, command):
            button = ttk.Button(self.context_toolbar, text=text, command=command)
            self.context_toolbar_buttons[name] = button
            return button

        add_context_button("add", "新增列", self.add_row)
        add_context_button("delete", "刪除選取列", self.delete_row)
        add_context_button("up", "上移", lambda: self._move_current_table_row(-1))
        add_context_button("down", "下移", lambda: self._move_current_table_row(1))
        add_context_button("validate", "驗證資料", self.validate_data)
        add_context_button("redraw", "更新圖面", self.update_preview)
        add_context_button("waler_solver", "單支圍令配置", self._open_waler_solver)
        add_context_button(
            "waler_global_solver",
            "全部圍令配置",
            self._open_waler_global_solver,
        )
        add_context_button("support_design", "設計分區與型式", self._open_support_design_settings)
        add_context_button("single_support_solver", "單支支撐配置", self._open_single_support_solver)
        self.run_support_solver_button = ttk.Button(
            self.context_toolbar,
            text="分區支撐配置",
            command=self._open_support_solver,
        )
        self.context_toolbar_buttons["support_solver"] = self.run_support_solver_button

        self._build_preview(self.right_frame)
        self._update_context_toolbar()

    def _build_execution_messages(self, parent):
        self.execution_message_frame = ttk.LabelFrame(parent, text="Solver 診斷與執行訊息")
        self.execution_message_frame.pack(fill="both", expand=True, padx=8, pady=8)

        message_header = ttk.Frame(self.execution_message_frame)
        message_header.pack(fill="x", padx=4, pady=4)
        self.execution_message_summary_var = tk.StringVar(value="狀態：尚未執行計算")
        ttk.Label(
            message_header,
            textvariable=self.execution_message_summary_var,
        ).pack(side="left", fill="x", expand=True)
        self.execution_message_expanded = True
        self.execution_message_toggle_button = ttk.Button(
            message_header,
            text="隱藏詳細訊息 ▲",
            command=self._toggle_execution_messages,
        )
        self.execution_message_toggle_button.pack(side="right")

        self.execution_message_body = ttk.Frame(self.execution_message_frame)
        self.execution_message_body.pack(fill="both", expand=True)

        self.ascii_art_code_var = tk.StringVar()
        self.ascii_art_entry = tk.Entry(
            self.execution_message_body,
            textvariable=self.ascii_art_code_var,
            width=7,
            relief="flat",
            borderwidth=0,
            highlightthickness=0,
            insertwidth=1,
            bg="white",
            fg="black",
            insertbackground="black",
            selectbackground="#d9e8ff",
            selectforeground="black",
        )
        self.ascii_art_entry.place(relx=1.0, x=-42, y=14, anchor="ne")
        self.ascii_art_entry.bind("<Return>", self._on_ascii_art_code_enter)
        self.ascii_art_entry.bind("<FocusIn>", self._on_ascii_art_entry_focus_in)
        self.ascii_art_entry.bind("<FocusOut>", self._on_ascii_art_entry_focus_out)

        self.result_text = scrolledtext.ScrolledText(
            self.execution_message_body,
            height=10,
            wrap="none",
            state="disabled",
            font=("Consolas", 10),
        )
        self.result_text.pack(fill="both", expand=True, padx=4, pady=4)
        self.ascii_art_entry.lift()

    def _create_table_tab(self, table_name, tab_text, parent_notebook=None):
        notebook = parent_notebook or self.notebook
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=tab_text)
        if not hasattr(self, "table_tabs"):
            self.table_tabs = {}
        self.table_tabs[table_name] = frame

        container = ttk.Frame(frame)
        container.pack(fill="both", expand=True, padx=4, pady=4)

        columns = ("No", *self.table_columns[table_name])
        tree = ttk.Treeview(container, columns=columns, show="headings", selectmode="browse")
        tree.grid(row=0, column=0, sticky="nsew")

        y_scroll = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        x_scroll = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=y_scroll.set, xscrollcommand=x_scroll.set)

        y_scroll.grid(row=0, column=1, sticky="ns")
        x_scroll.grid(row=1, column=0, sticky="ew")

        ttk.Label(
            container,
            text="提示：雙擊儲存格可編輯；新增、刪除與檢查請使用下方的目前區域工具列。",
            foreground="#546e7a",
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(5, 0))

        container.rowconfigure(0, weight=1)
        container.columnconfigure(0, weight=1)

        for col in columns:
            tree.heading(col, text=self.table_column_labels.get(table_name, {}).get(col, col))
            if col == "No":
                tree.column(col, width=55, minwidth=50, anchor="center", stretch=False)
            elif col in ("BeamPositions", "ColumnPositions"):
                tree.column(col, width=150, minwidth=130, anchor="center")
            else:
                tree.column(col, width=90, anchor="center")

        tree.tag_configure("error", background="#ffdddd")
        tree.bind("<Double-1>", self._on_tree_double_click)
        if table_name in ("walers", "braces"):
            tree.bind(
                "<<TreeviewSelect>>",
                lambda _event, name=table_name: self._on_geometry_tree_select(
                    name
                ),
            )
        self.treeviews[table_name] = tree

    def _create_geometry_table_tab(
        self,
        table_name,
        tab_text,
        parent_notebook=None,
    ):
        """Create a consistent summary-and-detail editor for line members."""

        notebook = parent_notebook or self.notebook
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=tab_text)
        if not hasattr(self, "table_tabs"):
            self.table_tabs = {}
        self.table_tabs[table_name] = frame

        paned = ttk.PanedWindow(frame, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=4, pady=4)
        list_frame = ttk.Frame(paned)
        detail_outer = ttk.LabelFrame(paned, text=f"{tab_text}詳細資訊")
        paned.add(list_frame, weight=3)
        paned.add(detail_outer, weight=2)

        columns = self.GEOMETRY_SUMMARY_COLUMNS[table_name]
        tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=y_scroll.set)
        ttk.Label(
            list_frame,
            text="提示：選取列可在右側編輯；也可雙擊摘要欄位快速修改。",
            foreground="#546e7a",
        ).grid(row=1, column=0, columnspan=2, sticky="w", pady=(5, 0))
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        widths = {
            "No": (52, False),
            "WalerID": (120, True),
            "SharedLayoutGroup": (110, True),
            "BraceID": (120, True),
            "FromWaler": (110, True),
            "ToWaler": (110, True),
            "material_spec": (150, True),
        }
        for column in columns:
            label = self.table_column_labels[table_name].get(column, column)
            width, stretch = widths.get(column, (100, True))
            tree.heading(column, text=label)
            tree.column(
                column,
                width=width,
                minwidth=max(45, width - 20),
                anchor="center",
                stretch=stretch,
            )
        tree.tag_configure("error", background="#ffdddd")
        tree.bind("<Double-1>", self._on_tree_double_click)
        tree.bind(
            "<<TreeviewSelect>>",
            lambda _event, name=table_name: self._on_geometry_tree_select(name),
        )
        self.treeviews[table_name] = tree

        self._create_member_draft_actions(detail_outer, table_name)
        detail_frame = ttk.Frame(detail_outer, padding=(8, 6))
        detail_frame.pack(fill="both", expand=True)
        detail_frame.columnconfigure(1, weight=1)

        if not hasattr(self, "geometry_detail_vars"):
            self.geometry_detail_vars = {}
            self.geometry_detail_widgets = {}
            self.geometry_detail_status_vars = {}
            self.geometry_detail_status_labels = {}
            self.geometry_detail_headers = {}
            self.selected_geometry_indices = {}
            self._loading_geometry_detail = False

        fields = (
            (
                ("WalerID", "entry"),
                ("SharedLayoutGroup", "entry"),
                ("material_spec", "material"),
                ("StartX", "entry"),
                ("StartY", "entry"),
                ("EndX", "entry"),
                ("EndY", "entry"),
                ("Remark", "entry"),
            )
            if table_name == "walers"
            else (
                ("BraceID", "entry"),
                ("FromWaler", "waler"),
                ("ToWaler", "waler"),
                ("StartX", "entry"),
                ("StartY", "entry"),
                ("EndX", "entry"),
                ("EndY", "entry"),
            )
        )
        header_var = tk.StringVar(value=f"請先從左側列表選取一筆{tab_text}。")
        self.geometry_detail_headers[table_name] = header_var
        ttk.Label(
            detail_frame,
            textvariable=header_var,
            foreground="#555555",
            wraplength=360,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 8))

        detail_vars = {}
        detail_widgets = {}
        for row_index, (column, kind) in enumerate(fields, start=1):
            ttk.Label(
                detail_frame,
                text=self._field_label(table_name, column),
            ).grid(row=row_index, column=0, sticky="e", padx=(0, 6), pady=4)
            variable = tk.StringVar()
            if kind in ("material", "waler"):
                widget = ttk.Combobox(
                    detail_frame,
                    textvariable=variable,
                    state="readonly",
                )
            else:
                widget = ttk.Entry(detail_frame, textvariable=variable)
            widget.grid(row=row_index, column=1, sticky="ew", pady=4)
            widget.bind(
                "<Return>",
                lambda _event, name=table_name, field=column: self._commit_geometry_detail_field(name, field),
            )
            widget.bind(
                "<FocusOut>",
                lambda _event, name=table_name, field=column: self._commit_geometry_detail_field(name, field, automatic=True),
            )
            widget.bind(
                "<Escape>",
                lambda _event, name=table_name, field=column: self._reload_geometry_detail_field(name, field),
            )
            if isinstance(widget, ttk.Combobox):
                widget.bind(
                    "<<ComboboxSelected>>",
                    lambda _event, name=table_name, field=column: self._commit_geometry_detail_field(name, field),
                )
            detail_vars[column] = variable
            detail_widgets[column] = widget
            widget.bind("<FocusIn>", lambda _event, table=table_name, field=column:
                        setattr(self, "_active_engineering_detail", (table, field)))

        status_var = tk.StringVar(value="")
        status_label = ttk.Label(
            detail_frame,
            textvariable=status_var,
            foreground="#b71c1c",
            wraplength=360,
            justify="left",
        )
        status_label.grid(
            row=len(fields) + 1,
            column=0,
            columnspan=2,
            sticky="ew",
            pady=(8, 3),
        )
        ttk.Label(
            detail_frame,
            text="修改先保留為草稿；按「套用」整筆更新，按「取消修改」或 Esc 放棄整筆草稿。",
            foreground="#555555",
            wraplength=360,
            justify="left",
        ).grid(row=len(fields) + 2, column=0, columnspan=2, sticky="ew")
        self._create_member_elevation_editor(detail_frame, table_name, grid_row=len(fields) + 3)

        self.geometry_detail_vars[table_name] = detail_vars
        self.geometry_detail_widgets[table_name] = detail_widgets
        self.geometry_detail_status_vars[table_name] = status_var
        self.geometry_detail_status_labels[table_name] = status_label
        self.selected_geometry_indices[table_name] = None
        self._bind_member_draft_variables(table_name)
        self._set_geometry_detail_enabled(table_name, False)

    def _create_strut_tab(self, parent_notebook=None):
        """Create the compact strut list and its single-field edit panel."""

        notebook = parent_notebook or self.notebook
        frame = ttk.Frame(notebook)
        notebook.add(frame, text=self.table_tab_labels["struts"])
        if not hasattr(self, "table_tabs"):
            self.table_tabs = {}
        self.table_tabs["struts"] = frame

        paned = ttk.PanedWindow(frame, orient="horizontal")
        paned.pack(fill="both", expand=True, padx=4, pady=4)

        list_frame = ttk.Frame(paned)
        detail_outer = ttk.LabelFrame(paned, text="支撐詳細資訊")
        paned.add(list_frame, weight=3)
        paned.add(detail_outer, weight=2)
        self.strut_content_paned = paned

        columns = self.STRUT_SUMMARY_COLUMNS
        tree = ttk.Treeview(
            list_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
        )
        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(list_frame, orient="vertical", command=tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=y_scroll.set)
        list_frame.rowconfigure(0, weight=1)
        list_frame.columnconfigure(0, weight=1)

        widths = {
            "No": (52, False),
            "StrutID": (82, True),
            "SharedLayoutGroup": (82, True),
            "FromWaler": (82, True),
            "ToWaler": (82, True),
            "material_spec": (110, True),
            "JackCount": (65, False),
            "TargetJackRegions": (115, False),
            "Zoning": (72, True),
        }
        for column in columns:
            label = self.table_column_labels["struts"].get(column, column)
            if column == "No":
                label = "順序"
            width, stretch = widths[column]
            tree.heading(column, text=label)
            tree.column(
                column,
                width=width,
                minwidth=max(45, width - 18),
                anchor="center",
                stretch=stretch,
            )
        tree.tag_configure("error", background="#ffdddd")
        tree.bind("<Double-1>", self._on_tree_double_click)
        tree.bind("<<TreeviewSelect>>", self._on_strut_tree_select)
        self.treeviews["struts"] = tree

        detail_canvas = tk.Canvas(detail_outer, highlightthickness=0)
        detail_scroll = ttk.Scrollbar(
            detail_outer,
            orient="vertical",
            command=detail_canvas.yview,
        )
        detail_canvas.configure(yscrollcommand=detail_scroll.set)
        detail_scroll.pack(side="right", fill="y")
        detail_canvas.pack(side="left", fill="both", expand=True)

        detail_frame = ttk.Frame(detail_canvas, padding=(6, 4))
        detail_window = detail_canvas.create_window(
            (0, 0),
            window=detail_frame,
            anchor="nw",
        )
        detail_frame.bind(
            "<Configure>",
            lambda _event: detail_canvas.configure(
                scrollregion=detail_canvas.bbox("all")
            ),
        )
        detail_canvas.bind(
            "<Configure>",
            lambda event: detail_canvas.itemconfigure(
                detail_window,
                width=event.width,
            ),
        )

        self.strut_detail_vars = {}
        self.strut_detail_widgets = {}
        self.selected_strut_index = None
        self._loading_strut_detail = False

        self.strut_detail_empty_var = tk.StringVar(
            value="請先從左側列表選取一支支撐。"
        )
        ttk.Label(
            detail_frame,
            textvariable=self.strut_detail_empty_var,
            foreground="#555555",
            wraplength=330,
            justify="left",
        ).pack(fill="x", pady=(0, 6))

        def add_section(title, fields):
            section = ttk.LabelFrame(detail_frame, text=title)
            section.pack(fill="x", pady=(0, 7))
            section.columnconfigure(1, weight=1)
            for row_index, (column, label, kind) in enumerate(fields):
                ttk.Label(section, text=label).grid(
                    row=row_index,
                    column=0,
                    sticky="e",
                    padx=(7, 5),
                    pady=3,
                )
                if kind == "jack":
                    host = ttk.Frame(section)
                    host.grid(row=row_index, column=1, sticky="ew", padx=(0, 7), pady=5)
                    host.columnconfigure(0, weight=1)
                    self.strut_jack_summary_var = tk.StringVar(value="尚未選取支撐")
                    summary_label = ttk.Label(
                        host, textvariable=self.strut_jack_summary_var,
                        wraplength=210, justify="left",
                    )
                    summary_label.grid(row=0, column=0, sticky="ew", padx=(0, 8))
                    self.strut_jack_summary_label = summary_label
                    self.strut_jack_settings_button = ttk.Button(
                        host, text="設定…", width=7,
                        command=lambda: self._open_strut_jack_settings(self.selected_strut_index),
                    )
                    self.strut_jack_settings_button.grid(row=0, column=1, sticky="e")
                    def layout_jack_summary(event, summary=summary_label, button=self.strut_jack_settings_button):
                        available = event.width - button.winfo_reqwidth() - 8
                        stacked = available < tkfont.nametofont("TkDefaultFont").measure("目標第99區")
                        summary.grid_configure(row=0, column=0, columnspan=2 if stacked else 1)
                        button.grid_configure(row=1 if stacked else 0, column=1)
                        summary.configure(wraplength=max(48, event.width if stacked else available))
                    host.bind("<Configure>", layout_jack_summary)
                    continue
                variable = tk.StringVar()
                self.strut_detail_vars[column] = variable
                if kind == "material":
                    widget = ttk.Combobox(
                        section,
                        textvariable=variable,
                        state="readonly",
                    )
                elif kind == "zoning":
                    widget = ttk.Combobox(section, textvariable=variable, state="normal")
                elif kind == "waler":
                    widget = ttk.Combobox(
                        section,
                        textvariable=variable,
                        state="readonly",
                    )
                else:
                    widget = ttk.Entry(section, textvariable=variable)
                widget.grid(
                    row=row_index,
                    column=1,
                    sticky="ew",
                    padx=(0, 7),
                    pady=3,
                )
                widget.bind(
                    "<Return>",
                    lambda _event, field=column: self._commit_strut_detail_field(field),
                )
                widget.bind(
                    "<FocusOut>",
                    lambda _event, field=column: self._commit_strut_detail_field(field, automatic=True),
                )
                widget.bind(
                    "<Escape>",
                    lambda _event, field=column: self._reload_strut_detail_field(field),
                )
                if isinstance(widget, ttk.Combobox):
                    widget.bind(
                        "<<ComboboxSelected>>",
                        lambda _event, field=column: self._commit_strut_detail_field(field),
                    )
                self.strut_detail_widgets[column] = widget
                if column not in ("JackCount", "TargetJackRegions"):
                    widget.bind("<FocusIn>", lambda _event, field=column:
                                setattr(self, "_active_engineering_detail", ("struts", field)))
            return section

        basic_section = add_section(
            "基本資訊",
            (
                ("StrutID", "支撐編號", "entry"),
                ("SharedLayoutGroup", "雙路共用配置群組", "entry"),
                ("material_spec", "材料規格", "material"),
                ("JackConfiguration", "千斤頂配置", "jack"),
                ("Zoning", "設計分區", "zoning"),
            ),
        )
        self.strut_design_form_var = tk.StringVar(value="")
        self.strut_design_form_label = ttk.Label(basic_section, text="支撐型式")
        self.strut_design_form_label.grid(row=5, column=0, sticky="e", padx=7, pady=3)
        self.strut_design_form_value = ttk.Label(basic_section, textvariable=self.strut_design_form_var)
        self.strut_design_form_value.grid(row=5, column=1, sticky="w", padx=7, pady=3)
        geometry = add_section(
            "幾何資訊",
            (
                ("FromWaler", "起點圍令", "waler"),
                ("ToWaler", "終點圍令", "waler"),
                ("StartX", "起點 X", "entry"),
                ("StartY", "起點 Y", "entry"),
                ("EndX", "終點 X", "entry"),
                ("EndY", "終點 Y", "entry"),
            ),
        )
        length_row = len(("FromWaler", "ToWaler", "StartX", "StartY", "EndX", "EndY"))
        ttk.Label(geometry, text="支撐長度").grid(
            row=length_row,
            column=0,
            sticky="e",
            padx=(7, 5),
            pady=3,
        )
        self.strut_length_var = tk.StringVar(value="—")
        ttk.Label(geometry, textvariable=self.strut_length_var).grid(
            row=length_row,
            column=1,
            sticky="w",
            padx=(0, 7),
            pady=3,
        )
        add_section(
            "構件資訊",
            (
                ("BeamPositions", "托梁位置 (mm)", "entry"),
                ("ColumnPositions", "中間柱位置 (mm)", "entry"),
                ("AssociatedBeamIDs", "關聯托梁", "entry"),
                ("AssociatedColumnIDs", "關聯中間柱", "entry"),
            ),
        )
        add_section(
            "角撐資訊",
            tuple(
                (field, label, "entry")
                for field, label in self.STRUT_BRACE_LENGTH_FIELDS
            ),
        )

        self._create_required_joint_settings(detail_frame)
        self._create_member_elevation_editor(detail_frame, "struts")

        self.strut_detail_status_var = tk.StringVar(value="")
        self.strut_detail_status_label = ttk.Label(
            detail_frame,
            textvariable=self.strut_detail_status_var,
            foreground="#b71c1c",
            wraplength=330,
            justify="left",
        )
        self.strut_detail_status_label.pack(fill="x", pady=(0, 5))
        ttk.Label(
            detail_frame,
            text="修改先保留為草稿；按「套用」一次更新全部工程資訊、千斤頂與斷點。按「取消修改」或 Esc 放棄整筆草稿。",
            foreground="#555555",
            wraplength=330,
            justify="left",
        ).pack(fill="x")
        self._create_member_draft_actions(detail_frame, "struts")
        self._bind_member_draft_variables("struts")
        self._set_strut_detail_enabled(False)

    def _set_strut_detail_enabled(self, enabled):
        self._set_member_draft_actions_enabled("struts", enabled)
        self._set_member_elevation_enabled("struts", enabled)
        self._set_required_joint_settings_enabled(enabled)
        if hasattr(self, "strut_jack_settings_button"):
            self.strut_jack_settings_button.configure(state="normal" if enabled else "disabled")
        if not enabled:
            self._update_strut_jack_summary()
            self._update_support_design_detail()
        for column, widget in getattr(self, "strut_detail_widgets", {}).items():
            if not enabled:
                widget.configure(state="disabled")
            elif column == "material_spec" and self._ensure_project_data().support_design_settings is not None:
                widget.configure(state="disabled")
            elif column == "Zoning" and self._ensure_project_data().support_design_settings is not None:
                widget.configure(state="readonly")
            elif column in ("material_spec", "FromWaler", "ToWaler"):
                widget.configure(state="readonly")
            else:
                widget.configure(state="normal")

    def _update_support_design_detail(self, row=None):
        settings = self._ensure_project_data().support_design_settings
        for name in ("strut_design_form_label", "strut_design_form_value"):
            widget = getattr(self, name, None)
            if widget is not None:
                widget.grid() if settings is not None else widget.grid_remove()
        variable = getattr(self, "strut_design_form_var", None)
        if variable is not None:
            from bracing_optimizer.application.support_design_settings import resolve_design
            if self._ensure_project_data().uses_member_design and row:
                from bracing_optimizer.domain.member_design import resolve_member_design
                identifier = str(row.get('StrutID', '') or '').strip()
                design = resolve_member_design(settings, 'strut', identifier) if identifier else None
            else:
                design = resolve_design(settings, str(row.get("Zoning", "") or "")) if settings is not None and row else None
            variable.set(design.form_id if design is not None and design.form_id else "")

    def _project_support_design_draft(self):
        settings = self._ensure_project_data().support_design_settings
        variables = getattr(self, "strut_detail_vars", {})
        if settings is None or "Zoning" not in variables or "material_spec" not in variables:
            return
        from bracing_optimizer.application.support_design_settings import resolve_design
        try:
            if self._ensure_project_data().uses_member_design:
                from bracing_optimizer.domain.member_design import resolve_zone_design
                name = variables['Zoning'].get().strip()
                zone = next((zone for zone in settings.zones if zone.name == name), None)
                if name and zone is None:
                    raise ValueError('未知設計分區')
                design = resolve_zone_design(settings, 'strut', zone.id if zone else None)
            else:
                design = resolve_design(settings, variables["Zoning"].get())
        except ValueError:
            return
        if variables["material_spec"].get() != design.material_spec:
            variables["material_spec"].set(design.material_spec)
        draft = getattr(self, "_member_draft", None)
        if draft is not None and draft.table == "struts":
            draft.values["material_spec"] = design.material_spec
        if hasattr(self, "strut_design_form_var"):
            self.strut_design_form_var.set(design.form_id if design.form_id else "")

    def _update_strut_jack_summary(self, row=None):
        """Project committed settings without introducing an editable field."""
        variable = getattr(self, "strut_jack_summary_var", None)
        if variable is None:
            return
        if row is None:
            variable.set("尚未選取支撐")
            return
        regions = "、".join(str(region) for region in row["TargetJackRegions"])
        draft = getattr(self, "_member_draft", None)
        pending = draft is not None and draft.table == "struts" and (
            row["JackCount"], row["TargetJackRegions"]) != (
                draft.baseline["JackCount"], draft.baseline["TargetJackRegions"])
        variable.set(f"{row['JackCount']} 支 · 目標第 {regions} 區" + ("（尚未套用）" if pending else ""))

    def _on_strut_tree_select(self, _event=None):
        tree = self.treeviews.get("struts")
        if tree is None:
            return
        selection = tree.selection()
        index = self._item_id_to_index(selection[0]) if selection else None
        previous_index = getattr(self, "selected_strut_index", None)
        if index != previous_index and previous_index is not None:
            focused = tree.focus_get()
            for column, widget in self.strut_detail_widgets.items():
                if focused is widget:
                    self._commit_strut_detail_field(column)
                    break
        if index is None or not (0 <= index < len(self.struts)):
            if not self._clear_member_selection("struts"):
                return
            self.selected_strut_index = None
            self._set_strut_detail_enabled(False)
            self.strut_detail_empty_var.set("請先從左側列表選取一支支撐。")
            self.strut_length_var.set("—")
            self._apply_preview_selection(None)
            return
        self._load_strut_detail(index)
        if self.selected_strut_index != index:
            return
        self._sync_preview_to_strut_selection(index)

    def _sync_preview_to_strut_selection(self, index):
        self._sync_preview_to_geometry_selection("struts", "strut", index)

    def _on_geometry_tree_select(self, table_name):
        tree = self.treeviews.get(table_name)
        if tree is None:
            return
        selection = tree.selection()
        index = self._item_id_to_index(selection[0]) if selection else None
        rows = getattr(self, table_name, None)
        has_detail = table_name in getattr(self, "geometry_detail_widgets", {})
        invalid_index = index is None or (
            has_detail and rows is not None and not (0 <= index < len(rows))
        )
        if invalid_index:
            if not self._clear_member_selection(table_name):
                return
            if table_name in getattr(self, "geometry_detail_widgets", {}):
                self.selected_geometry_indices[table_name] = None
                self._set_geometry_detail_enabled(table_name, False)
                self.geometry_detail_headers[table_name].set(
                    f"請先從左側列表選取一筆{self._table_label(table_name)}。"
                )
            self._apply_preview_selection(None)
            return
        if rows is not None and has_detail:
            self._load_geometry_detail(table_name, index)
            if self.selected_geometry_indices.get(table_name) != index:
                return
        kind = {
            "walers": "waler",
            "struts": "strut",
            "braces": "brace",
        }.get(table_name)
        if kind is not None:
            self._sync_preview_to_geometry_selection(table_name, kind, index)

    def _set_geometry_detail_enabled(self, table_name, enabled):
        self._set_member_draft_actions_enabled(table_name, enabled)
        self._set_member_elevation_enabled(table_name, enabled)
        for column, widget in self.geometry_detail_widgets.get(table_name, {}).items():
            if not enabled:
                widget.configure(state="disabled")
            elif column == 'material_spec' and self._ensure_project_data().uses_member_design:
                widget.configure(state='disabled')
            elif column in ("material_spec", "FromWaler", "ToWaler"):
                widget.configure(state="readonly")
            else:
                widget.configure(state="normal")

    def _load_geometry_detail(self, table_name, index):
        rows = getattr(self, table_name, ())
        if not (0 <= index < len(rows)):
            return
        if not self._prepare_member_detail_load(table_name, index):
            return
        row = rows[index]
        self.selected_geometry_indices[table_name] = index
        self._loading_geometry_detail = True
        try:
            widgets = self.geometry_detail_widgets[table_name]
            if table_name == "walers":
                material_options = tuple(self._material_spec_options("圍令"))
                current = str(row.get("material_spec", "") or "").strip()
                if current and current not in material_options:
                    material_options = (*material_options, current)
                widgets["material_spec"].configure(values=("", *material_options))
            elif table_name == "braces":
                waler_ids = tuple(
                    str(item.get("WalerID", "") or "").strip()
                    for item in self.walers
                    if str(item.get("WalerID", "") or "").strip()
                )
                for column in ("FromWaler", "ToWaler"):
                    current = str(row.get(column, "") or "").strip()
                    choices = waler_ids
                    if current and current not in choices:
                        choices = (*choices, current)
                    widgets[column].configure(values=("", *choices))
            for column, variable in self.geometry_detail_vars[table_name].items():
                variable.set(self._format_display_value(row.get(column, "")))
        finally:
            self._loading_geometry_detail = False

        identifier_column = "WalerID" if table_name == "walers" else "BraceID"
        identifier = str(row.get(identifier_column, "") or "").strip()
        if not identifier:
            identifier = f"未命名{self._table_label(table_name)}"
        self.geometry_detail_headers[table_name].set(
            f"{identifier}（第 {index + 1} 列）"
        )
        self.geometry_detail_status_vars[table_name].set("")
        self.geometry_detail_status_labels[table_name].configure(
            foreground="#2e7d32"
        )
        self._set_geometry_detail_enabled(table_name, True)
        self._load_member_elevation(table_name, index)
        self._restore_member_draft_controls(table_name, index)

    def _reload_geometry_detail_field(self, table_name, column):
        return self._cancel_engineering_draft()

    def _validate_geometry_detail_value(
        self,
        table_name,
        index,
        column,
        raw_value,
        value,
    ):
        identifier_column = "WalerID" if table_name == "walers" else "BraceID"
        if column == identifier_column:
            if not raw_value:
                return f"{self._field_label(table_name, column)}不可空白。"
            duplicate = any(
                row_index != index
                and str(row.get(identifier_column, "") or "").strip() == raw_value
                for row_index, row in enumerate(getattr(self, table_name))
            )
            if duplicate:
                return f"{self._field_label(table_name, column)}「{raw_value}」已存在。"
        if column in self.numeric_columns.get(table_name, ()):
            if raw_value == "" or isinstance(value, str):
                return f"{self._field_label(table_name, column)}必須是數字。"
            if not math.isfinite(float(value)):
                return f"{self._field_label(table_name, column)}必須是有限數字。"
        if table_name == "braces" and column in ("FromWaler", "ToWaler") and raw_value:
            other = "ToWaler" if column == "FromWaler" else "FromWaler"
            if raw_value == str(self.braces[index].get(other, "") or "").strip():
                return "起點圍令與終點圍令不可相同。"
        return ""

    def _commit_geometry_detail_field(self, table_name, column, *, automatic=False):
        self._stage_member_detail_field(table_name, self.selected_geometry_indices.get(table_name), column)

    def _sync_preview_to_geometry_selection(self, table_name, kind, index):
        embedded = self._resolve_preview_surface()
        targets = (
            embedded.selection_targets
            if embedded is not None
            else getattr(self, "_preview_selection_targets", ())
        )
        target = next(
            (
                item
                for item in targets
                if item.get("table_name") == table_name
                and item.get("row_index") == index
                and item.get("kind") == kind
            ),
            None,
        )
        if target is None:
            return
        self._apply_preview_selection(target["key"])

    def _apply_preview_selection(self, key):
        self._preview_selected_key = key
        self._note_preview_projection_change()
        self._redraw_preview_selection_overlays()

    def _note_preview_projection_change(self):
        self._preview_projection_generation = int(
            getattr(self, "_preview_projection_generation", 0)
        ) + 1
        if getattr(
            self,
            "_preview_host_mode",
            self.PREVIEW_EMBEDDED_ACTIVE,
        ) in {
            self.PREVIEW_POPOUT_STAGING,
            self.PREVIEW_EMBEDDED_STAGING,
        }:
            self._preview_pending_refresh = True

    def _reset_preview_selection_scope(self):
        self._preview_project_scope = int(
            getattr(self, "_preview_project_scope", 0)
        ) + 1
        self._preview_selected_key = None
        self._preview_last_committed_snapshot = None
        self._note_preview_projection_change()
        for surface in self._active_preview_surfaces():
            self._draw_preview_selection_highlight(surface)
            surface.canvas.draw_idle()

    def _load_strut_detail(self, index):
        if not (0 <= index < len(self.struts)):
            return
        if not self._prepare_member_detail_load("struts", index):
            return
        row = self.struts[index]
        self.selected_strut_index = index
        self._loading_strut_detail = True
        try:
            waler_ids = tuple(
                str(item.get("WalerID", "") or "").strip()
                for item in self.walers
                if str(item.get("WalerID", "") or "").strip()
            )
            material_options = tuple(self._material_spec_options("支撐"))
            current_material = str(row.get("material_spec", "") or "").strip()
            if current_material and current_material not in material_options:
                material_options = (*material_options, current_material)
            self.strut_detail_widgets["material_spec"].configure(
                values=("", *material_options)
            )
            settings = self._ensure_project_data().support_design_settings
            zoning_widget = self.strut_detail_widgets.get("Zoning")
            if isinstance(zoning_widget, ttk.Combobox):
                zoning_widget.configure(values=("", *(zone.name for zone in settings.zones)) if settings is not None else ())
            for column in ("FromWaler", "ToWaler"):
                current = str(row.get(column, "") or "").strip()
                choices = waler_ids
                if current and current not in choices:
                    choices = (*choices, current)
                self.strut_detail_widgets[column].configure(values=("", *choices))
            for column, variable in self.strut_detail_vars.items():
                variable.set(self._format_display_value(row.get(column, "")))
        finally:
            self._loading_strut_detail = False

        strut_id = str(row.get("StrutID", "") or "").strip() or "未命名支撐"
        self.strut_detail_empty_var.set(f"{strut_id}（第 {index + 1} 列）")
        self.strut_detail_status_var.set("")
        self.strut_detail_status_label.configure(foreground="#2e7d32")
        self._set_strut_detail_enabled(True)
        self._update_support_design_detail(row)
        self._update_strut_jack_summary(row)
        self._load_member_elevation("struts", index)
        self._reload_required_joint_settings()
        self._update_strut_detail_length(row)
        self._restore_member_draft_controls("struts", index)

    def _create_member_elevation_editor(self, parent, table_name, *, grid_row=None):
        if not hasattr(self, "member_elevation_vars"):
            self.member_elevation_vars = {}
            self.member_elevation_entries = {}
            self.member_elevation_status_vars = {}
            self.member_elevation_contexts = {}
        host = ttk.Frame(parent)
        if grid_row is None:
            host.pack(fill="x", pady=6)
        else:
            host.grid(row=grid_row, column=0, columnspan=2, sticky="ew", pady=6)
        ttk.Label(host, text="中心高程（m）：").grid(row=0, column=0, sticky="w")
        value = tk.StringVar(value="")
        status = tk.StringVar(value="未設定")
        entry = ttk.Entry(host, textvariable=value, width=15, state="disabled")
        entry.grid(row=0, column=1, sticky="ew")
        host.columnconfigure(1, weight=1)
        ttk.Label(host, textvariable=status, foreground="#607d8b", wraplength=320).grid(
            row=1, column=0, columnspan=2, sticky="w")
        self.member_elevation_vars[table_name] = value
        self.member_elevation_entries[table_name] = entry
        self.member_elevation_status_vars[table_name] = status
        entry.bind("<FocusIn>", lambda _event: setattr(self, "_active_member_elevation_table", table_name))
        entry.bind("<Return>", lambda _event: self._commit_member_elevation_editor(table_name))
        entry.bind("<FocusOut>", lambda _event: self._commit_member_elevation_editor(table_name))
        entry.bind("<Escape>", lambda _event: self._reload_member_elevation_editor(table_name))

    def _set_member_elevation_enabled(self, table_name, enabled):
        entry = getattr(self, "member_elevation_entries", {}).get(table_name)
        if entry is not None:
            entry.configure(state=("readonly" if self._ensure_project_data().uses_member_design else "normal") if enabled else "disabled")
        if not enabled and table_name in getattr(self, "member_elevation_vars", {}):
            self.member_elevation_vars[table_name].set("")
            self.member_elevation_status_vars[table_name].set("未設定")
            self.member_elevation_contexts.pop(table_name, None)

    def _load_member_elevation(self, table_name, index):
        from bracing_optimizer.application.member_elevations import ID_FIELDS, project_member_elevation
        from bracing_optimizer.domain.member_elevation import format_elevation_m
        if table_name not in getattr(self, "member_elevation_vars", {}):
            return
        data = self._ensure_project_data()
        identifier = str(data.rows(table_name)[index].get(ID_FIELDS[table_name], "")).strip()
        reading = project_member_elevation(data, table_name, identifier)
        self.member_elevation_vars[table_name].set(format_elevation_m(reading.value_mm, unset=""))
        self.member_elevation_status_vars[table_name].set("未設定" if reading.value_mm is None else "")
        if data.uses_member_design and identifier:
            from bracing_optimizer.domain.member_design import resolve_member_design
            design = resolve_member_design(data.support_design_settings, {'walers': 'waler', 'struts': 'strut', 'braces': 'brace'}[table_name], identifier)
            self.member_elevation_status_vars[table_name].set(f"分區：{design.zone_name or '未分區'}；型式：{design.form_id or '未選'}；材料：{design.material_spec or '留白'}")
        self.member_elevation_contexts[table_name] = (index, identifier)

    def _reload_member_elevation_editor(self, table_name):
        return self._cancel_engineering_draft()

    def _commit_member_center_elevation(self, table_name, index, text, *, expected_id=None):
        from bracing_optimizer.application.member_elevations import ID_FIELDS
        from bracing_optimizer.domain.member_elevation import parse_elevation_m
        self._ensure_mutation_allowed()
        if table_name not in ID_FIELDS:
            raise ValueError("此構件不提供正式高程欄位。")
        data = self._ensure_project_data()
        if data.uses_member_design:
            raise ValueError('中心高程由設計分區統一設定，不可逐支覆寫。')
        if not 0 <= index < len(data.rows(table_name)):
            raise ValueError("高程編輯的構件已不存在，請重新選取。")
        identifier = str(data.rows(table_name)[index].get(ID_FIELDS[table_name], "")).strip()
        if expected_id is not None and identifier != expected_id:
            raise ValueError("高程編輯的構件已變更，請重新選取。")
        value = parse_elevation_m(text)
        if value is None or data.member_elevations[table_name].get(identifier) == value:
            return False
        changed = self._commit_engineering_row(table_name, index, dict(data.rows(table_name)[index]), elevation_mm=value)
        if not changed:
            return False
        def project_elevation():
            self._load_member_elevation(table_name, index)
            self._refresh_project_status_display()
            self._update_window_title()

        self._project_after_commit(project_elevation)
        return True

    def _commit_member_elevation_editor(self, table_name):
        if self._ensure_project_data().uses_member_design:
            return True
        context = getattr(self, "member_elevation_contexts", {}).get(table_name)
        if context is not None:
            self._stage_member_detail_field(table_name, context[0], "CenterElevation")
        return True

    def _create_required_joint_settings(self, parent):
        section = ttk.LabelFrame(parent, text="斷點設定")
        section.pack(fill="x", pady=(0, 7))
        self.required_joint_vars = []
        self.required_joint_widgets = []
        ttk.Label(section, text="位置 (mm)").grid(row=1, column=0, padx=4)
        ttk.Label(section, text="Jack 側別").grid(row=2, column=0, padx=4)
        for slot in range(3):
            section.columnconfigure(slot + 1, weight=1)
            ttk.Label(section, text=f"斷點 {slot + 1}").grid(row=0, column=slot + 1)
            position = tk.StringVar()
            side = tk.StringVar(value="不限")
            entry = ttk.Entry(section, textvariable=position, width=7)
            combo = ttk.Combobox(section, textvariable=side, values=("不限", "以內", "以外"), width=5, state="readonly")
            entry.grid(row=1, column=slot + 1, padx=2, pady=3, sticky="ew")
            combo.grid(row=2, column=slot + 1, padx=2, pady=3, sticky="ew")
            self.required_joint_vars.append((position, side))
            self.required_joint_widgets.append((entry, combo))
            for event_name in ("<KeyRelease>", "<FocusOut>"):
                entry.bind(event_name, lambda _event: self._set_required_joint_settings_enabled(self.selected_strut_index is not None))
            entry.bind("<<Paste>>", lambda _event: self.root.after_idle(
                lambda: self._set_required_joint_settings_enabled(self.selected_strut_index is not None)))
            for widget in (entry, combo):
                widget.bind("<Return>", lambda _event: self._commit_required_joint_settings())
                widget.bind("<Escape>", lambda _event: self._cancel_engineering_draft())
        ttk.Label(section, text="斷點與本支撐其餘工程資訊一起套用。", foreground="#555555").grid(
            row=3, column=1, columnspan=3, sticky="e", padx=4, pady=4)
        ttk.Label(section, text="從 FromWaler 起算；以內朝 From、以外朝 To。\n只限制該點所在分區的 Jack；不限仍須有接點。", wraplength=330, foreground="#555555").grid(row=4, column=0, columnspan=4, sticky="w", padx=4, pady=4)

    def _set_required_joint_settings_enabled(self, enabled):
        for (position, _side), (entry, combo) in zip(getattr(self, "required_joint_vars", ()), getattr(self, "required_joint_widgets", ())):
            entry.configure(state="normal" if enabled else "disabled")
            combo.configure(state="readonly" if enabled and position.get().strip() else "disabled")
        if hasattr(self, "required_joint_apply_button"):
            self.required_joint_apply_button.configure(state="normal" if enabled else "disabled")

    def _reload_required_joint_settings(self):
        from bracing_optimizer.domain.support_required_joints import empty_required_joint_data
        index = getattr(self, "selected_strut_index", None)
        if index is None or not (0 <= index < len(self.struts)):
            return
        values = self.struts[index].get("RequiredJoints", empty_required_joint_data())
        labels = {"any": "不限", "inside": "以內", "outside": "以外"}
        for (position, side), setting in zip(getattr(self, "required_joint_vars", ()), values):
            position.set("" if setting["position"] is None else str(setting["position"]))
            side.set(labels[setting["jack_side"]])
        self._set_required_joint_settings_enabled(True)

    def _commit_required_joint_settings(self):
        self._member_draft_control_changed("struts")
        return False

    def _update_strut_detail_length(self, row=None):
        if row is None:
            index = getattr(self, "selected_strut_index", None)
            if index is None or not (0 <= index < len(self.struts)):
                self.strut_length_var.set("—")
                return
            row = self.struts[index]
        coordinates = [
            self._to_number(row.get(column, ""))
            for column in ("StartX", "StartY", "EndX", "EndY")
        ]
        if any(value is None for value in coordinates):
            self.strut_length_var.set("資料未完整")
            return
        length = self._line_length(*coordinates)
        self.strut_length_var.set(f"{length:,.1f} mm")

    def _reload_strut_detail_field(self, column):
        return self._cancel_engineering_draft()

    def _validate_strut_detail_value(self, index, column, raw_value, value):
        label = self._field_label("struts", column)
        if column == "StrutID":
            if not raw_value:
                return "支撐編號不可空白。"
            duplicate = any(
                row_index != index
                and str(row.get("StrutID", "") or "").strip() == raw_value
                for row_index, row in enumerate(self.struts)
            )
            if duplicate:
                return f"支撐編號「{raw_value}」已存在。"
        if column in ("BeamPositions", "ColumnPositions"):
            _positions, error = self._parse_position_list(raw_value)
            if error:
                return f"{label}格式錯誤：{error}。"
        if column in self.numeric_columns["struts"]:
            if raw_value == "" or isinstance(value, str):
                return f"{label}必須是數字。"
            if not math.isfinite(float(value)):
                return f"{label}必須是有限數字。"
            if column in dict(self.STRUT_BRACE_LENGTH_FIELDS) and float(value) < 0:
                return f"{label}不可為負數。"
            if column == "JackCount":
                if not float(value).is_integer() or value <= 0:
                    return "目標千斤頂區域必須是大於 0 的整數。"
        if column in ("FromWaler", "ToWaler") and raw_value:
            other = "ToWaler" if column == "FromWaler" else "FromWaler"
            if raw_value == str(self.struts[index].get(other, "") or "").strip():
                return "起點圍令與終點圍令不可相同。"
        return ""

    def _validate_project_field_value(
        self,
        table_name,
        index,
        column,
        raw_value,
        value,
    ):
        """Apply the same local field checks for both Main editing surfaces."""

        if table_name == "struts":
            return self._validate_strut_detail_value(
                index,
                column,
                raw_value,
                value,
            )
        if table_name in ("walers", "braces"):
            return self._validate_geometry_detail_value(
                table_name,
                index,
                column,
                raw_value,
                value,
            )
        return ""

    def _engineering_impact_summary(self, prepared):
        available = {**self.result_items, **prepared.project_results.result_items}
        def scope_label(key):
            item = available.get(key, {})
            if item.get("type") == "support":
                return item.get("lifecycle", {}).get("scope_key", key) or "未分區的保留成果"
            return key
        labels = {"manual": "人工修改", "automatic": "自動產生", "unknown": "來源未知，可能含人工修改"}
        lines = ["以下成果將清除或變更狀態："]
        design_change = getattr(prepared, "support_design_change", False)
        if design_change:
            lines = ["將保留既有排列，同步材料或更新分區成果適用性：", *prepared.status_changes]
        if prepared.plan.rename:
            table, old_id, new_id = prepared.plan.rename
            lines.append(f"構件改名：{table} / {old_id} → {new_id}")
        hidden_states = {(key, identifier): hidden for key, identifier, hidden in prepared.removed_hidden}
        for key, identifier, origin in prepared.removed_plans:
            hidden = hidden_states.get((key, identifier), False)
            lines.append(f"清除：{scope_label(key)} / {identifier}（{labels[origin]}{'；隱藏' if hidden else ''}）")
        for status in (() if design_change else prepared.status_changes):
            key, assessment = status.rsplit(":", 1)
            label = "工程檢核" if assessment == "engineering" else "最佳化判定"
            lines.append(f"原整體{label}不再適用：{scope_label(key)}")
        from bracing_optimizer.application.result_lifecycle import retained_ids
        for kind, label in (("waler", "圍令"), ("support", "支撐")):
            identifiers = sorted({identifier for item in prepared.project_results.result_items.values()
                                  if item.get("type") == kind for identifier in retained_ids(item)})
            if identifiers:
                lines.append(f"保留{label}布局：" + "、".join(identifiers))
        if prepared.plan.rename:
            _, old_id, new_id = prepared.plan.rename
            lines.extend(f"引用同步：{table} / {identifier}.{field}：{old_id} → {new_id}"
                         for table, identifier, field in prepared.plan.reference_updates)
        lines.extend(["保留的布局不會自動重新計算。",
                      "全部已開啟 Solver 將失效，執行中的計算將停止；支撐候選快取與圍令運算記憶會清空。", "是否繼續？"])
        return "\n".join(lines)

    def _open_support_design_settings(self):
        from bracing_optimizer.application.support_design_editing import SupportDesignEditRequest, support_design_baseline
        from bracing_optimizer.application.support_design_settings import resolve_design, source_width_for_strut
        from bracing_optimizer.presentation.dialogs.support_design_settings_dialog import (
            DesignDialogContext, DesignDialogMember, SupportDesignSettingsDialog,
        )
        self._ensure_mutation_allowed()
        previous = getattr(self, "_support_design_dialog", None)
        if previous is not None and previous.window.winfo_exists():
            previous.window.lift()
            previous.window.focus_force()
            return previous
        if not self._resolve_pending_engineering_draft():
            return None
        data = self._ensure_project_data()
        if self._ensure_solver_operation_registry().has_current_snapshots():
            messagebox.showwarning("設計分區與型式", "請先關閉目前 Solver 視窗，再編輯設定。", parent=self.root)
            return None
        baseline = support_design_baseline(data, self._ensure_project_results())
        if not data.uses_member_design:
            return self._open_legacy_design_conversion(data)
        if data.uses_member_design:
            from bracing_optimizer.presentation.design_dialog_context import project_design_dialog_context
            context = project_design_dialog_context(data, getattr(self, 'dxf_last_import_debug', None))
            self._support_design_dialog = SupportDesignSettingsDialog(self.root, context,
                lambda settings, _assignments: self._commit_support_design_edit(SupportDesignEditRequest(baseline, settings)),
                on_close=lambda: setattr(self, '_support_design_dialog', None))
            return self._support_design_dialog
        members = tuple(DesignDialogMember(row["StrutID"], row["StrutID"],
            resolve_design(data.support_design_settings, row.get("Zoning", "")).zone_id,
            source_width=source_width_for_strut(getattr(self, "dxf_last_import_debug", None), row["StrutID"]),
            shared_group=str(row.get("SharedLayoutGroup", "") or ""))
            for row in data.struts if str(row.get("StrutID", "") or "").strip())
        context = DesignDialogContext(data.support_design_settings, members, tuple(self._material_spec_options("支撐")), "目前工程")
        self._support_design_dialog = SupportDesignSettingsDialog(self.root, context,
            lambda settings, assignments: self._commit_support_design_edit(SupportDesignEditRequest(baseline, settings, assignments)),
            on_close=lambda: setattr(self, "_support_design_dialog", None))
        return self._support_design_dialog

    def _open_legacy_design_conversion(self, data):
        from bracing_optimizer.application.design_conversion import build_project_conversion
        from bracing_optimizer.application.member_design_projection import apply_design_projection
        from bracing_optimizer.application.support_design_editing import SupportDesignEditRequest
        from bracing_optimizer.presentation.design_dialog_context import project_design_dialog_context
        from bracing_optimizer.presentation.dialogs.support_design_settings_dialog import (
            DesignConversionContext, DesignDialogBeam, DesignDialogContext, DesignDialogMember, SupportDesignSettingsDialog,
        )
        try:
            paused = None
            if getattr(self, 'dxf_workflow_status', DxfWorkflowStatus.NONE) == DxfWorkflowStatus.REVIEW:
                from dxf_import.design_conversion import build_review_conversion
                paused = build_review_conversion(copy.deepcopy(getattr(self, 'dxf_last_import_debug', None)), data.material_specs)
            draft = build_project_conversion(data, self._ensure_project_results(), paused_review=paused)
            candidate = copy.deepcopy(data)
            candidate.auxiliary_design_members, candidate.engineering_constraint_sources = draft.auxiliaries, draft.sources
            apply_design_projection(candidate, draft.settings)
            context = project_design_dialog_context(candidate, getattr(self, 'dxf_last_import_debug', None))
        except ValueError as exc:
            messagebox.showerror('舊案整理', str(exc), parent=self.root)
            return None
        staged_review = {}

        def open_paused():
            previous = getattr(self, '_paused_design_conversion_dialog', None)
            if previous is not None and previous.window.winfo_exists():
                previous.window.lift()
                return
            settings = staged_review.get('settings', paused.settings)
            from bracing_optimizer.domain.member_design import resolve_member_design
            members = tuple(DesignDialogMember(m.member_id, m.label,
                resolve_member_design(settings, m.role, m.member_id).zone_id, m.eligible, m.reason,
                role=m.role, member_id=m.member_id) for m in paused.members if m.role != 'beam')
            beams = tuple(DesignDialogBeam(m.member_id, m.label, eligible=m.eligible, reason=m.reason)
                          for m in paused.members if m.role == 'beam')
            child_context = DesignDialogContext(settings, members, context.material_options, '暫停 DXF 整理（尚未套用）', beams,
                                                conversion=DesignConversionContext(paused.members))
            def submit_review(settings, _assignments, *, acknowledged):
                paused.stage(settings, acknowledged)  # Validate only, without adopting either owner.
                staged_review.update(settings=settings, acknowledged=acknowledged)
                self._support_design_dialog.conversion_paused_status.set('已整理，將與目前工程一起套用')
                return True
            self._paused_design_conversion_dialog = SupportDesignSettingsDialog(self._support_design_dialog.window,
                child_context, submit_review, on_close=lambda: setattr(self, '_paused_design_conversion_dialog', None))

        def submit(settings, _assignments, *, acknowledged):
            return self._commit_support_design_edit(SupportDesignEditRequest(draft.baseline, settings, conversion=draft,
                acknowledged_differences=acknowledged, paused_review_settings=staged_review.get('settings'),
                paused_review_acknowledged=staged_review.get('acknowledged', ())))
        context = replace(context, conversion=DesignConversionContext(draft.members, open_paused if paused else None,
            (lambda: '已整理，尚未套用' if staged_review else '尚未整理') if paused else None))
        self._support_design_dialog = SupportDesignSettingsDialog(self.root, context, submit,
            on_close=lambda: setattr(self, '_support_design_dialog', None))
        return self._support_design_dialog

    def _commit_support_design_edit(self, request):
        """Commit a prepared whole-Project design edit; Review stays independent."""
        from bracing_optimizer.application.support_design_editing import (
            SupportDesignEditing, validate_prepared_design_edit,
        )
        self._ensure_mutation_allowed()
        if getattr(self, "_pending_engineering_edit", False):
            return False
        self._pending_engineering_edit = True
        try:
            if request.conversion is not None:
                request = replace(request, current_review_state=copy.deepcopy(getattr(self, 'dxf_last_import_debug', None)))
            prepared = SupportDesignEditing().prepare(self._ensure_project_data(), self._ensure_project_results(), request)
            if not prepared.changed:
                return False
            registry = self._ensure_solver_operation_registry()
            if not prepared.has_result_effects and registry.has_current_snapshots():
                raise ValueError("Solver 已開啟；請關閉後重新提交設計分區設定。原資料保持不變。")
            validate_prepared_design_edit(prepared, self._ensure_project_data(), self._ensure_project_results())
            outcome = replace(self._current_runtime_outcome(), project_data=prepared.project_data,
                project_results=prepared.project_results,
                dxf_last_import_debug=prepared.dxf_import_state if prepared.update_dxf_state else getattr(self, 'dxf_last_import_debug', None),
                solver_memory={} if prepared.has_result_effects else getattr(self, "solver_memory", {}),
                support_candidate_cache={} if prepared.has_result_effects else getattr(self, "support_candidate_cache", {}),
                project_dirty=True, project_dirty_reason="設計分區與型式已變更")
            batch = registry.stage_invalidation_barrier("support_design_change") if prepared.has_result_effects else None
            self._commit_runtime_outcome(outcome)
            errors = batch.notify() if batch is not None else ()
            if errors:
                self._mark_projection_stale(errors[0])
            def refresh():
                for table in ('walers', 'struts', 'braces'):
                    self._refresh_tree(table)
                self._refresh_results_tree()
                self._update_material_summary()
                self.update_preview(preserve_view=True)
                self._mark_project_dirty("設計分區與型式已變更")
                if hasattr(self, "context_toolbar"):
                    self._update_context_toolbar()
            try:
                self._project_after_commit(refresh)
            except Exception:
                LOGGER.exception("Support design edit committed; projection failed")
            return True
        finally:
            self._pending_engineering_edit = False

    def _confirm_engineering_impact(self, message):
        parent = getattr(self, "root", None)
        if parent is not None and hasattr(parent, "grab_current"):
            active = parent.grab_current()
            if active is not None:
                parent = active.winfo_toplevel()
        if len(message.splitlines()) > 40 or len(message) > 6000:
            from bracing_optimizer.presentation.dialogs.engineering_impact_dialog import EngineeringImpactDialog
            return EngineeringImpactDialog(parent, message).open()
        return messagebox.askyesno("確認工程修改影響", message, parent=parent, default=messagebox.NO)

    def _commit_engineering_row(self, table_name, index, proposed_row, *, elevation_mm=None,
                                expected_row=None, expected_elevation_mm=None, expected_source_facts=None):
        """Confirm one immutable request, rebase current state, then commit once."""
        from bracing_optimizer.application.engineering_input_editing import (
            EngineeringEditRequest, EngineeringInputEditing,
        )
        from bracing_optimizer.application.engineering_dxf_binding import stage_engineering_dxf_binding
        self._ensure_mutation_allowed()
        self._last_engineering_edit_status = "noop"
        if getattr(self, "_pending_engineering_edit", False):
            return False
        has_baseline = expected_row is not None
        baseline = expected_row if has_baseline else getattr(self, table_name)[index]
        baseline_id = str(baseline.get({'walers':'WalerID','struts':'StrutID','braces':'BraceID'}[table_name], '')).strip()
        request = EngineeringEditRequest(table_name, index, copy.deepcopy(baseline),
                                         copy.deepcopy(proposed_row), elevation_mm,
                                         expected_elevation_mm if has_baseline else
                                         self._ensure_project_data().member_elevations[table_name].get(baseline_id))
        editor = EngineeringInputEditing()
        self._pending_engineering_edit = True
        acknowledged = None
        try:
            while True:
                if has_baseline and self._ensure_project_data().member_elevations[table_name].get(baseline_id) != expected_elevation_mm:
                    raise ValueError("中心高程已變更，請取消修改後重新載入。")
                if expected_source_facts is not None and member_source_facts(self._ensure_project_data(), table_name, baseline_id) != expected_source_facts:
                    raise ValueError("工程限制來源已變更，請取消修改後重新載入。")
                prepared = editor.prepare(self._ensure_project_data(), self._ensure_project_results(), request)
                if not prepared.plan.changed:
                    return False
                registry = self._ensure_solver_operation_registry()
                input_change = bool(prepared.plan.rename or prepared.plan.engineering_changed)
                if input_change and not prepared.has_result_effects and registry.has_current_snapshots():
                    self._last_engineering_edit_status = "deferred"
                    raise ValueError("Solver 已開啟；請關閉後重新提交此工程修改。原資料保持不變。")
                binding_changed = any(self._project_field_affects_dxf_binding(table_name, field)
                                      for field in prepared.plan.changed_fields) or prepared.plan.rename is not None
                dxf_state = stage_engineering_dxf_binding(getattr(self, "dxf_last_import_debug", None),
                                                          prepared.plan, binding_changed=binding_changed)
                outcome = replace(
                    self._current_runtime_outcome(), project_data=prepared.plan.project_data,
                    project_results=(self._ensure_project_results() if elevation_mm is not None
                                     and not prepared.has_result_effects and prepared.plan.rename is None
                                     else prepared.project_results),
                    solver_memory={} if prepared.has_result_effects else getattr(self, "solver_memory", {}),
                    support_candidate_cache={} if prepared.has_result_effects else getattr(self, "support_candidate_cache", {}),
                    dxf_last_import_debug=dxf_state,
                    last_dxf_compatibility_report=None if binding_changed else getattr(self, "last_dxf_compatibility_report", None),
                    last_dxf_recovery_summary=None if binding_changed else getattr(self, "last_dxf_recovery_summary", None),
                    project_dirty=True, project_dirty_reason="工程資訊已變更",
                )
                batch = registry.stage_invalidation_barrier("engineering_input_change") if prepared.has_result_effects else None
                self._commit_runtime_outcome(outcome)
                self._last_engineering_edit_status = "committed"
                errors = batch.notify() if batch is not None else ()
                if errors:
                    self._mark_projection_stale(errors[0])
                def refresh():
                    self._refresh_results_tree()
                    self._update_material_summary()
                    self.update_preview(preserve_view=True)
                    self._mark_project_dirty("工程資訊已變更")
                    if prepared.plan.reference_updates:
                        for table in ("struts", "braces"):
                            if table in getattr(self, "treeviews", {}):
                                self._refresh_tree(table)
                        if hasattr(self, "result_text"):
                            _, old_id, new_id = prepared.plan.rename
                            self.show_result("引用已同步：\n" + "\n".join(
                                f"{table} / {identifier}.{field}：{old_id} → {new_id}"
                                for table, identifier, field in prepared.plan.reference_updates))
                try:
                    self._project_after_commit(refresh)
                except Exception:
                    LOGGER.exception("Engineering edit committed; projection failed")
                return True
        finally:
            self._pending_engineering_edit = False

    def _commit_project_field_edit(
        self,
        table_name,
        index,
        column,
        raw_value,
        *,
        automatic=False,
    ):
        """Parse, locally validate, commit, and run shared post-processing."""

        self._ensure_mutation_allowed()
        self._last_engineering_edit_status = "noop"
        rows = getattr(self, table_name, ())
        if not (0 <= index < len(rows)):
            return False, None, "找不到要修改的資料列。"
        raw_value = "" if raw_value is None else str(raw_value).strip()
        if table_name == "struts" and column in ("JackCount", "TargetJackRegions"):
            return False, None, "請使用千斤頂設定一次套用數量與完整目標分區。"
        if table_name == "struts" and column == "RequiredJoints":
            return False, None, "請在主畫面斷點設定區完整套用三組設定。"
        value = self._parse_cell_value(table_name, column, raw_value)
        error = self._validate_project_field_value(
            table_name,
            index,
            column,
            raw_value,
            value,
        )
        if error:
            self._last_engineering_edit_status = "invalid"
            return False, value, error
        if value == rows[index].get(column, ""):
            return False, value, ""

        identity = (table_name, index, str(rows[index].get({"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table_name], "")), column, value)
        if automatic and getattr(self, "_cancelled_engineering_field", None) == identity:
            self._last_engineering_edit_status = "cancelled"
            return False, value, ""

        try:
            changed = self._commit_engineering_row(table_name, index, {**rows[index], column: value})
        except ValueError as exc:
            if getattr(self, "_last_engineering_edit_status", "") != "deferred":
                self._last_engineering_edit_status = "invalid"
            return False, value, str(exc)
        if not changed and getattr(self, "_last_engineering_edit_status", "") == "cancelled":
            self._cancelled_engineering_field = identity
            root = getattr(self, "root", None)
            if root is not None and hasattr(root, "after_idle"):
                self._engineering_cancelled_idle = True
                root.after_idle(lambda: setattr(self, "_engineering_cancelled_idle", False))
        elif changed:
            self._cancelled_engineering_field = None
        return changed, value, ""

    def _commit_strut_jack_settings(self, index, count, regions):
        """Complete the Jack child form into its parent member draft."""
        from bracing_optimizer.application.project_data import stage_support_jack_configuration
        self._ensure_mutation_allowed()
        draft = self._ensure_member_draft("struts", index)
        if draft is None:
            return False
        self._capture_member_draft()
        staged = stage_support_jack_configuration(draft.values, count, regions)
        changed = (draft.values["JackCount"], draft.values["TargetJackRegions"]) != (staged["JackCount"], staged["TargetJackRegions"])
        draft.values.update(JackCount=staged["JackCount"], TargetJackRegions=staged["TargetJackRegions"])
        draft.version += 1
        self._last_engineering_edit_status = "draft" if changed else "noop"
        self._draft_restoring = True
        self._restore_member_draft_controls("struts", index)
        self._queue_engineering_problem_refresh()
        return changed

    def _open_strut_jack_settings(self, index):
        if index is None or not (0 <= index < len(self.struts)):
            return
        self._ensure_mutation_allowed()
        draft = self._ensure_member_draft("struts", index)
        if draft is None:
            return
        self._capture_member_draft()
        baseline = copy.deepcopy(draft.values)
        expected_version = draft.version
        dialog = tk.Toplevel(self.root)
        self._member_jack_dialog = dialog
        dialog.title("千斤頂設定")
        dialog.transient(self.root)
        spacing, padding, label_width = 8, 16, 12
        default_font = tkfont.nametofont("TkDefaultFont")
        bold_font = (default_font.cget("family"), default_font.cget("size"), "bold")
        wrap_width = default_font.measure("0" * 52)
        count = tk.StringVar(dialog, value=str(baseline["JackCount"]))
        first_region = tk.StringVar(dialog, value=str(baseline["TargetJackRegions"][0]))
        second_region = tk.StringVar(dialog, value=str(baseline["TargetJackRegions"][1]) if baseline["JackCount"] == 2 else "")
        content = ttk.Frame(dialog, padding=padding)
        content.pack(fill="both", expand=True)
        content.columnconfigure(0, weight=1)
        ttk.Label(content, text="千斤頂設定", font=bold_font).grid(row=0, column=0, sticky="w")
        strut_id = str(baseline.get("StrutID", "")).strip() or "未命名支撐"
        ttk.Label(content, text=f"支撐 {strut_id}", foreground="#555555",
                  wraplength=wrap_width, justify="left").grid(row=1, column=0, sticky="w", pady=(4, padding))
        form = ttk.Frame(content)
        form.grid(row=2, column=0, sticky="ew")
        form.columnconfigure(1, weight=1)
        ttk.Label(form, text="數量", width=label_width).grid(row=0, column=0, sticky="w")
        choices = ttk.Frame(form)
        choices.grid(row=0, column=1, sticky="w", pady=(0, spacing))
        ttk.Label(form, text="目標區域 1", width=label_width).grid(row=1, column=0, sticky="w")
        first_entry = ttk.Entry(form, textvariable=first_region, width=16)
        first_entry.grid(row=1, column=1, sticky="ew", pady=(0, spacing))
        second_row = ttk.Frame(form)
        second_row.grid(row=2, column=0, columnspan=2, sticky="ew")
        second_row.columnconfigure(1, weight=1)
        ttk.Label(second_row, text="目標區域 2", width=label_width).grid(row=0, column=0, sticky="w")
        second_entry = ttk.Entry(second_row, textvariable=second_region, width=16)
        second_entry.grid(row=0, column=1, sticky="ew", pady=(0, spacing))
        ttk.Label(content, text="可填寫相同區域，完成設定時依區域編號排序；整筆套用後才更新專案。",
                  foreground="#555555", wraplength=wrap_width, justify="left").grid(
                      row=3, column=0, sticky="w", pady=(spacing, padding))
        error_text = tk.StringVar(dialog)
        error_label = ttk.Label(content, textvariable=error_text, foreground="#b71c1c",
                                wraplength=wrap_width, justify="left")

        def fit_dialog(*, initial=False):
            dialog.update_idletasks()
            width, height = dialog.winfo_reqwidth(), dialog.winfo_reqheight()
            screen_width, screen_height = dialog.winfo_screenwidth(), dialog.winfo_screenheight()
            width = min(width, screen_width - padding * 2)
            height = min(height, screen_height - padding * 4)
            x, y = dialog.winfo_x(), dialog.winfo_y()
            if initial:
                x = self.root.winfo_rootx() + (self.root.winfo_width() - width) // 2
                y = self.root.winfo_rooty() + (self.root.winfo_height() - height) // 2
            x = max(padding, min(x, screen_width - width - padding))
            y = max(padding, min(y, screen_height - height - padding * 3))
            dialog.minsize(width, height)
            dialog.geometry(f"{width}x{height}+{x}+{y}")

        def update_count():
            if count.get() == "2":
                second_row.grid()
            else:
                if dialog.focus_get() is second_entry:
                    first_entry.focus_set()
                second_row.grid_remove()
            fit_dialog()
            review_child()

        quantity_buttons = {}
        for number in ("1", "2"):
            button = ttk.Radiobutton(choices, text=f"{number} 支", value=number,
                                     variable=count, command=update_count)
            button.pack(side="left", padx=(0, spacing))
            quantity_buttons[number] = button

        def move_quantity(_event):
            target = quantity_buttons["2" if count.get() == "1" else "1"]
            target.invoke()
            target.focus_set()
            return "break"

        for button in quantity_buttons.values():
            for key in ("<Left>", "<Right>", "<Up>", "<Down>"):
                button.bind(key, move_quantity)

        def show_error(message):
            error_text.set(message)
            error_label.grid(row=4, column=0, sticky="ew", pady=(0, padding))
            fit_dialog()

        from bracing_optimizer.presentation.input_problems import ProblemMarker
        from bracing_optimizer.domain.support_jack_configuration import JackConfigurationInputError
        child_markers = []
        child_error_visible = False
        child_completing = False

        def clear_child_markers():
            for marker in child_markers:
                marker.clear()
            child_markers.clear()

        def mark_child(slots, severity="error", *, quantity=False):
            clear_child_markers()
            entries = (first_entry, second_entry)[:int(count.get())]
            for slot in slots:
                if 0 <= slot < len(entries):
                    child_markers.append(ProblemMarker(entries[slot], severity))
            if quantity:
                child_markers.extend(ProblemMarker(button, severity) for button in quantity_buttons.values())

        def read_child_regions():
            regions = []
            raw_regions = [first_region.get()] + ([second_region.get()] if count.get() == "2" else [])
            for ordinal, raw in enumerate(raw_regions, start=1):
                if not raw.strip():
                    raise JackConfigurationInputError(f"請填寫目標區域 {ordinal}。", "TargetJackRegions", (ordinal - 1,))
                try:
                    regions.append(int(raw.strip()))
                except ValueError as exc:
                    raise JackConfigurationInputError(f"目標區域 {ordinal} 必須是正整數。", "TargetJackRegions", (ordinal - 1,)) from exc
            return regions

        def show_child_error(exc):
            nonlocal child_error_visible
            child_error_visible = True
            error_label.configure(foreground="#b71c1c")
            slots = getattr(exc, "slot_indices", ())
            if isinstance(exc, JackConfigurationInputError):
                mark_child(slots or range(int(count.get())), quantity=exc.field == "JackCount")
            else:
                clear_child_markers()
            show_error(str(exc).replace("TargetJackRegions", "目標區域").replace("JackCount", "千斤頂數量"))

        def review_child(_event=None):
            if not child_error_visible:
                return
            from bracing_optimizer.application.project_data import stage_support_jack_configuration
            try:
                stage_support_jack_configuration(baseline, int(count.get()), read_child_regions())
            except ValueError as exc:
                show_child_error(exc)
            else:
                clear_child_markers()
                if inherited:
                    error_text.set("[尚待正式檢查] 千斤頂設定已修改，套用後需重新檢查。")
                    error_label.configure(foreground="#9a5b00")
                else:
                    error_text.set("")
                    error_label.grid_remove()
                fit_dialog()

        for entry in (first_entry, second_entry):
            entry.bind("<FocusOut>", review_child, add="+")
        for button in quantity_buttons.values():
            button.bind("<ButtonRelease-1>", lambda _event: dialog.after_idle(review_child), add="+")

        # Keep formal facts explicitly distinct from this child draft's parsing.
        inherited = []
        inherited_slots = set()
        inherited_severity = "readiness"
        for problem in (*self._formal_problems_current(), *getattr(self, "_draft_input_problems", ())):
            relevant = [loc for loc in problem.locations if loc.table == "struts" and
                        (loc.row_index == index + 1 or problem.source == "draft" and loc.row_index == 0)
                        and loc.field in ("JackCount", "TargetJackRegions")]
            if not relevant or (problem.source == "draft" and getattr(self, "_draft_problem_owner", None) is not draft):
                continue
            if problem.source == "formal" and any(draft.values[name] != draft.baseline[name]
                                                   for name in ("JackCount", "TargetJackRegions")):
                inherited.append("[尚待正式檢查] 千斤頂設定已修改，套用後需重新檢查。")
                continue
            origin = "草稿問題" if problem.source == "draft" else "已套用資料問題"
            kind = {"error": "錯誤", "warning": "警告", "readiness": "計算準備"}.get(problem.issue.severity, "提示")
            scope = f"（影響 {problem.scope_label}）" if problem.scope_label else ""
            inherited.append(f"[{origin}／{kind}] {problem.issue.message}{scope}")
            if inherited_severity != "error" and problem.issue.severity != "readiness":
                inherited_severity = problem.issue.severity
            for loc in relevant:
                inherited_slots.update(range(int(count.get())) if loc.slot is None else (loc.slot,))
        if inherited:
            show_error("\n".join(dict.fromkeys(inherited)))
            error_label.configure(foreground="#b71c1c" if inherited_severity == "error" else "#9a5b00")
            mark_child(inherited_slots, inherited_severity)

        def withdraw_inherited(*_args):
            if inherited and not child_error_visible:
                clear_child_markers()
                show_error("[尚待正式檢查] 千斤頂設定已修改，套用後需重新檢查。")
                error_label.configure(foreground="#9a5b00")
        for variable in (first_region, second_region, count):
            variable.trace_add("write", withdraw_inherited)

        def withdraw_stale_child():
            if child_completing:
                return
            if (getattr(self, "_member_draft", None) is not draft or draft.version != expected_version
                    or not 0 <= index < len(self.struts) or self.struts[index] != draft.baseline
                    or self.project_data.member_elevations["struts"].get(draft.identifier) != draft.elevation_mm):
                clear_child_markers()
                show_error("資料已變更，請取消後重新開啟設定。")
        self._jack_problem_refresh = withdraw_stale_child

        def close_dialog(_event=None):
            self._jack_problem_refresh = None
            clear_child_markers()
            self._member_jack_dialog = None
            dialog.destroy()
            return "break"

        def apply_draft():
            nonlocal child_completing
            try:
                if (getattr(self, "_member_draft", None) is not draft or draft.version != expected_version
                        or not 0 <= index < len(self.struts) or self.struts[index] != draft.baseline
                        or self.project_data.member_elevations["struts"].get(draft.identifier) != draft.elevation_mm):
                    raise ValueError("資料已變更，請取消後重新開啟設定。")
                regions = read_child_regions()
                child_completing = True
                try:
                    changed = self._commit_strut_jack_settings(index, int(count.get()), regions)
                finally:
                    child_completing = False
            except (ValueError, IndexError) as exc:
                show_child_error(exc)
                return
            if not changed and getattr(self, "_last_engineering_edit_status", "") == "cancelled":
                show_error("修改未提交；可繼續編輯或取消。")
                return
            close_dialog()

        footer = ttk.Frame(content)
        footer.grid(row=5, column=0, sticky="e")
        cancel_button = ttk.Button(footer, text="取消", command=close_dialog)
        cancel_button.grid(row=0, column=0, padx=(0, spacing))
        ttk.Style(dialog).configure("JackSettings.Primary.TButton", font=bold_font)
        ttk.Button(footer, text="完成設定", command=apply_draft, style="JackSettings.Primary.TButton",
                   default="active").grid(row=0, column=1)

        def apply_from_entry(_event):
            apply_draft()
            return "break"

        for entry in (first_entry, second_entry):
            entry.bind("<Return>", apply_from_entry)
        cancel_button.bind("<Return>", close_dialog)
        dialog.bind("<Escape>", close_dialog)
        dialog.protocol("WM_DELETE_WINDOW", close_dialog)
        if count.get() == "1":
            second_row.grid_remove()
        fit_dialog(initial=True)
        dialog.grab_set()
        first_entry.focus_set()

    def _commit_strut_detail_field(self, column, *, automatic=False):
        self._stage_member_detail_field("struts", getattr(self, "selected_strut_index", None), column)

    def _build_project_menu_and_toolbar(self):
        """Expose Project operations through the native application menu."""

        menu_bar = tk.Menu(self.root, tearoff=False)
        file_menu = tk.Menu(menu_bar, tearoff=False)
        file_menu.add_command(
            label="新建專案",
            accelerator="Ctrl+N",
            command=self._new_project,
        )
        file_menu.add_command(
            label="開啟專案…",
            accelerator="Ctrl+O",
            command=self._load_selected_project_case,
        )
        file_menu.add_separator()
        file_menu.add_command(
            label="儲存專案",
            accelerator="Ctrl+S",
            command=self._save_current_project,
        )
        file_menu.add_command(
            label="另存新專案…",
            accelerator="Ctrl+Shift+S",
            command=self._save_project_as,
        )
        file_menu.add_separator()
        file_menu.add_command(label="結束", command=self._on_main_window_close)
        menu_bar.add_cascade(label="檔案", menu=file_menu)

        project_menu = tk.Menu(menu_bar, tearoff=False)
        project_menu.add_command(
            label="專案與 DXF 狀態…",
            command=self._show_project_status,
        )
        project_menu.add_separator()
        project_menu.add_command(
            label="重新連結 DXF…",
            command=self._relink_dxf,
        )
        project_menu.add_separator()
        project_menu.add_command(
            label="刪除目前專案…",
            command=self._delete_current_project_case,
        )
        menu_bar.add_cascade(label="專案", menu=project_menu)
        self.project_menu_index = menu_bar.index("end")

        help_menu = tk.Menu(menu_bar, tearoff=False)
        help_menu.add_command(
            label="軟體資訊",
            command=self._show_software_information,
        )
        menu_bar.add_cascade(label="說明", menu=help_menu)
        self.root.configure(menu=menu_bar)
        self.menu_bar = menu_bar
        self.file_menu = file_menu
        self.project_menu = project_menu
        self.help_menu = help_menu
        self._reprojection_menu_visible = False
        self.project_asset_status_var = tk.StringVar(value="")
        self._bind_project_shortcuts()
        self._refresh_project_status_display()
        self._update_project_action_states()

    def _bind_project_shortcuts(self):
        bindings = (
            ("<Control-n>", "new", self._new_project),
            ("<Control-o>", "open", self._load_selected_project_case),
            ("<Control-s>", "save", self._save_current_project),
            ("<Control-Shift-S>", "save_as", self._save_project_as),
        )
        self.project_shortcut_bindings = {}
        for sequence, command_name, handler in bindings:
            def invoke(event, name=command_name, callback=handler):
                return self._invoke_project_shortcut(event, name, callback)

            self.project_shortcut_bindings[sequence] = invoke
            self.root.bind(sequence, invoke)

    def _invoke_project_shortcut(self, _event, command_name, handler):
        focus_widget = self.root.focus_get()
        if focus_widget is None:
            return None
        try:
            focus_root = focus_widget.winfo_toplevel()
        except (AttributeError, tk.TclError):
            return None
        if focus_root is not self.root:
            return None
        if not self._project_command_is_enabled(command_name):
            return "break"
        handler()
        return "break"

    def _project_command_is_enabled(self, command_name):
        if command_name in {"new", "open", "save", "save_as", "relink"}:
            return not getattr(self, "projection_stale", False)
        if command_name == "delete":
            return (
                not getattr(self, "projection_stale", False)
                and self._validated_current_project_target() is not None
            )
        return True

    def _project_menu_label(self):
        report = getattr(self, "dxf_asset_status_report", None)
        status = getattr(report, "status", None)
        if status in self.PROJECT_WARNING_DXF_STATUSES:
            return "專案 ⚠"
        if status in self.PROJECT_PENDING_SAVE_DXF_STATUSES:
            return "專案 待儲存"
        return "專案"

    @staticmethod
    def _configure_menu_state(menu, label, enabled):
        try:
            menu.entryconfigure(
                label,
                state="normal" if enabled else "disabled",
            )
        except tk.TclError:
            pass

    def _sync_main_menu_projection(self):
        menu_bar = getattr(self, "menu_bar", None)
        file_menu = getattr(self, "file_menu", None)
        project_menu = getattr(self, "project_menu", None)
        project_menu_index = getattr(self, "project_menu_index", None)
        if (
            menu_bar is None
            or file_menu is None
            or project_menu is None
            or project_menu_index is None
        ):
            return

        try:
            menu_bar.entryconfigure(
                project_menu_index,
                label=self._project_menu_label(),
            )
        except tk.TclError:
            pass

        for label, command_name in (
            ("新建專案", "new"),
            ("開啟專案…", "open"),
            ("儲存專案", "save"),
            ("另存新專案…", "save_as"),
        ):
            self._configure_menu_state(
                file_menu,
                label,
                self._project_command_is_enabled(command_name),
            )
        self._configure_menu_state(project_menu, "專案與 DXF 狀態…", True)
        self._configure_menu_state(
            project_menu,
            "重新連結 DXF…",
            self._project_command_is_enabled("relink"),
        )
        self._configure_menu_state(
            project_menu,
            "刪除目前專案…",
            self._project_command_is_enabled("delete"),
        )

        stale = bool(getattr(self, "projection_stale", False))
        visible = bool(getattr(self, "_reprojection_menu_visible", False))
        reprojection_menu_index = project_menu_index + 1
        if stale and not visible:
            menu_bar.insert_command(
                reprojection_menu_index,
                label="⚠ 重新整理畫面",
                command=self._reproject_all_from_committed_state,
            )
            self._reprojection_menu_visible = True
        elif not stale and visible:
            try:
                menu_bar.delete(reprojection_menu_index)
            except tk.TclError:
                pass
            self._reprojection_menu_visible = False

    def _show_software_information(self):
        history = SoftwareHistoryRepository(
            RESOURCE_DIR / "assets" / "software_history.json"
        ).load()
        information = SoftwareInformation(
            identity=PRODUCT_IDENTITY,
            history=history,
        )
        SoftwareInformationDialog(self.root, information).open()

    def _show_project_status(self):
        self._refresh_project_status_display()
        messagebox.showinfo(
            "專案與 DXF 狀態",
            self.project_asset_status_var.get() or "目前沒有專案狀態。",
            parent=self.root,
        )

    def _create_dxf_import_tab(self, parent_notebook=None):
        notebook = parent_notebook or self.notebook
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="DXF 批次匯入")
        self.dxf_import_tab = frame

        intro = ttk.LabelFrame(frame, text="建立或更新工程模型")
        intro.pack(fill="x", padx=12, pady=12)
        ttk.Label(
            intro,
            text=(
                "讀取整張 DXF，完成圖層用途分類、構件辨識、人工確認與工程線修正後，"
                "再匯入圍令、支撐與斜撐工程模型。"
            ),
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=(10, 6))
        action_row = ttk.Frame(intro)
        action_row.pack(fill="x", padx=10, pady=(0, 10))
        self.dxf_start_import_button = ttk.Button(
            action_row,
            text="選擇 DXF 並開始批次匯入…",
            command=self._import_dxf_file,
        )
        self.dxf_start_import_button.pack(side="left")
        self.dxf_continue_import_button = ttk.Button(
            action_row,
            text="繼續 DXF 匯入",
            command=self._continue_dxf_import,
        )

        status_frame = ttk.LabelFrame(frame, text="最近一次 DXF 匯入")
        status_frame.pack(fill="x", padx=12, pady=(0, 12))
        self.dxf_import_status_var = tk.StringVar(value=self.dxf_import_status)
        self.dxf_import_error_var = tk.StringVar(value=self.dxf_import_error)
        self.dxf_import_source_var = tk.StringVar(value="來源檔案：—")
        ttk.Label(
            status_frame,
            textvariable=self.dxf_import_source_var,
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=(10, 4))
        ttk.Label(
            status_frame,
            textvariable=self.dxf_import_status_var,
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=4)
        ttk.Label(
            status_frame,
            textvariable=self.dxf_import_error_var,
            foreground="#b71c1c",
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=(4, 10))
        self._refresh_dxf_workflow_ui()

    def _refresh_dxf_workflow_ui(self):
        workflow = self._current_dxf_workflow_status()
        start_button = getattr(self, "dxf_start_import_button", None)
        continue_button = getattr(self, "dxf_continue_import_button", None)
        if start_button is not None and continue_button is not None:
            if workflow == DxfWorkflowStatus.NONE:
                continue_button.pack_forget()
                if not start_button.winfo_manager():
                    start_button.pack(side="left")
            elif workflow == DxfWorkflowStatus.REVIEW:
                start_button.pack_forget()
                if not continue_button.winfo_manager():
                    continue_button.pack(side="left")
            else:
                start_button.pack_forget()
                continue_button.pack_forget()

        status_var = getattr(self, "dxf_import_status_var", None)
        if status_var is not None:
            if workflow == DxfWorkflowStatus.REVIEW:
                status_var.set("DXF 匯入：尚未完成")
            elif workflow == DxfWorkflowStatus.COMPLETED:
                status_var.set("DXF 匯入：已完成")

    def _create_cad_import_tab(self, parent_notebook=None):
        notebook = parent_notebook or self.notebook
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="CAD 新增構件")
        self.cad_add_tab = frame

        self.cad_import_enabled_var = tk.BooleanVar(value=self.cad_import_enabled)
        self.cad_import_status_var = tk.StringVar(value=self.cad_import_status)
        self.cad_import_last_event_var = tk.StringVar(value="尚無匯入紀錄")
        self.cad_import_error_var = tk.StringVar(value="")

        status_frame = ttk.LabelFrame(frame, text="AutoLISP 事件同步")
        status_frame.pack(fill="x", padx=12, pady=12)
        status_frame.columnconfigure(1, weight=1)

        ttk.Checkbutton(
            status_frame,
            text="自動接收 CAD 事件",
            variable=self.cad_import_enabled_var,
            command=self._toggle_cad_import,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=10, pady=(10, 6))

        ttk.Label(status_frame, text="事件檔：").grid(
            row=1, column=0, sticky="ne", padx=(10, 4), pady=4
        )
        path_entry = ttk.Entry(status_frame)
        path_entry.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=4)
        path_entry.insert(0, str(self.cad_event_watcher.temp_path))
        path_entry.configure(state="readonly")

        ttk.Label(status_frame, text="目前狀態：").grid(
            row=2, column=0, sticky="ne", padx=(10, 4), pady=4
        )
        ttk.Label(
            status_frame,
            textvariable=self.cad_import_status_var,
            wraplength=760,
            justify="left",
        ).grid(row=2, column=1, sticky="w", padx=(0, 10), pady=4)

        ttk.Label(status_frame, text="最近事件：").grid(
            row=3, column=0, sticky="ne", padx=(10, 4), pady=4
        )
        ttk.Label(
            status_frame,
            textvariable=self.cad_import_last_event_var,
            wraplength=760,
            justify="left",
        ).grid(row=3, column=1, sticky="w", padx=(0, 10), pady=4)

        ttk.Label(status_frame, text="錯誤：").grid(
            row=4, column=0, sticky="ne", padx=(10, 4), pady=4
        )
        ttk.Label(
            status_frame,
            textvariable=self.cad_import_error_var,
            foreground="#b71c1c",
            wraplength=760,
            justify="left",
        ).grid(row=4, column=1, sticky="w", padx=(0, 10), pady=4)

        action_frame = ttk.Frame(status_frame)
        action_frame.grid(row=5, column=0, columnspan=2, sticky="w", padx=10, pady=(8, 10))
        ttk.Button(
            action_frame,
            text="立即讀取",
            command=self._manual_read_cad_event,
        ).pack(side="left", padx=(0, 6))
        ttk.Button(
            action_frame,
            text="重新顯示狀態",
            command=self._refresh_cad_import_status,
        ).pack(side="left")
        ttk.Button(
            action_frame,
            text="重新處理待確認事件",
            command=self._resolve_cad_ack_failure,
        ).pack(side="left", padx=(6, 0))

        instructions = (
            "本頁只負責在既有工程模型中新增單一構件。使用方式：先在 progeCAD 載入 "
            "cad_builder.lsp，再執行 "
            "ADDWALER、ADDSTRUT 或 ADDBRACE，依 CAD 指令列提示點選起點與終點。"
            "匯入資料會直接加入"
            "既有圍令／支撐／斜撐分頁，並更新預覽；本頁不保存第二份資料。"
        )
        ttk.Label(
            frame,
            text=instructions,
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=16, pady=(0, 12))

    def _create_results_tab(self, parent=None):
        parent = parent or self.notebook
        self.analysis_notebook = ttk.Notebook(parent)
        self.analysis_notebook.pack(fill="both", expand=True, padx=4, pady=4)
        self.analysis_notebook.bind(
            "<<NotebookTabChanged>>",
            self._on_analysis_tab_changed,
        )

        frame = ttk.Frame(self.analysis_notebook)
        self.member_results_tab = frame
        self.analysis_notebook.add(frame, text="構件總覽")
        batch_tab = ttk.Frame(self.analysis_notebook)
        self.batch_results_tab = batch_tab
        self.analysis_notebook.add(batch_tab, text="計算紀錄")
        material_tab = ttk.Frame(self.analysis_notebook)
        self.material_results_tab = material_tab
        self.analysis_notebook.add(material_tab, text="材料統計")
        diagnostics_tab = ttk.Frame(self.analysis_notebook)
        self.solver_diagnostics_tab = diagnostics_tab
        self.analysis_notebook.add(diagnostics_tab, text="Solver 診斷")
        export_tab = ttk.Frame(self.analysis_notebook)
        self.result_export_tab = export_tab
        self.analysis_notebook.add(export_tab, text="成果匯出")

        from bracing_optimizer.presentation.result_history_panel import ResultHistoryPanel
        self.history_panel = ResultHistoryPanel(frame, self, view="members")
        self.history_panel.pack(fill="both", expand=True, padx=4, pady=4)
        self.batch_history_panel = ResultHistoryPanel(batch_tab, self, view="batches")
        self.batch_history_panel.pack(fill="both", expand=True, padx=4, pady=4)
        self.results_tree = self.history_panel.members
        self.results_footer = ttk.Frame(parent)
        validation_bar = ttk.Frame(self.results_footer)
        validation_bar.pack(fill="x", padx=6, pady=5)
        self.result_validation_var = tk.StringVar(value="請執行結果驗證")
        self.result_validation_label = ttk.Label(
            validation_bar, textvariable=self.result_validation_var,
            wraplength=850, foreground="#8a5300",
        )
        self.result_validation_label.pack(side="left", fill="x", expand=True)
        self.result_validate_button = ttk.Button(validation_bar, text="結果驗證", command=self._validate_current_results)
        self.result_validate_button.pack(side="right")
        self.result_details_button = ttk.Button(validation_bar, text="驗證明細", command=self._show_current_validation_details)
        self.result_details_button.pack(side="right", padx=6)

        self.result_scope_var = tk.StringVar(value="目前沒有顯示中的配置成果。")
        self.result_scope_label = ttk.Label(
            self.results_footer,
            textvariable=self.result_scope_var,
            foreground="#37474f",
            wraplength=900,
            justify="left",
        )
        self.result_scope_label.pack(fill="x", padx=6, pady=(0, 5))
        self.results_footer.bind("<Configure>", self._resize_results_footer)
        self.analysis_notebook.select(self.member_results_tab)
        self._sync_results_footer()

        material_frame = ttk.LabelFrame(material_tab, text="目前顯示方案的材料用量與庫存比較")
        material_frame.pack(fill="both", expand=True, padx=8, pady=8)
        material_frame.rowconfigure(1, weight=1)
        material_frame.columnconfigure(0, weight=1)
        self.material_assessment_var = tk.StringVar(value="統計範圍：目前顯示方案")
        ttk.Label(
            material_frame,
            textvariable=self.material_assessment_var,
            foreground="#455a64",
            wraplength=900,
        ).grid(row=0, column=0, columnspan=2, sticky="w", padx=6, pady=(4, 2))

        material_columns = (
            "Material Spec",
            "Length",
            "Used Qty",
            "Inventory Qty",
            "Remaining Qty",
        )
        self.material_summary_tree = ttk.Treeview(
            material_frame,
            columns=material_columns,
            show="headings",
            height=7,
        )
        self.material_summary_tree.grid(row=1, column=0, sticky="nsew")
        material_scroll = ttk.Scrollbar(
            material_frame,
            orient="vertical",
            command=self.material_summary_tree.yview,
        )
        material_scroll.grid(row=1, column=1, sticky="ns")
        self.material_summary_tree.configure(yscrollcommand=material_scroll.set)

        material_column_labels = {
            "Material Spec": "材料規格",
            "Length": "料長(mm)",
            "Used Qty": "使用數量",
            "Inventory Qty": "庫存數量",
            "Remaining Qty": "剩餘數量",
        }
        for column in material_columns:
            self.material_summary_tree.heading(column, text=material_column_labels.get(column, column))
            self.material_summary_tree.column(
                column,
                width=110,
                minwidth=90,
                anchor="center",
            )
        self.material_summary_tree.tag_configure(
            "shortage",
            foreground="#c62828",
        )

        self._build_execution_messages(diagnostics_tab)

        excel_export_frame = ttk.LabelFrame(
            export_tab,
            text="Excel 配置材料明細",
        )
        excel_export_frame.pack(fill="x", padx=12, pady=(12, 6))
        ttk.Label(
            excel_export_frame,
            text=(
                "將「構件總覽」中目前選用的圍令與支撐方案，"
                "匯出為逐根材料明細與材料彙總 Excel。"
            ),
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=(10, 8))
        self.export_results_excel_button = ttk.Button(
            excel_export_frame,
            text="匯出目前 0 個配置成果 Excel",
            command=self._export_visible_results_to_excel,
        )
        self.export_results_excel_button.pack(anchor="w", padx=10, pady=(0, 10))

        dxf_export_frame = ttk.LabelFrame(export_tab, text="DXF 配置成果")
        dxf_export_frame.pack(fill="x", padx=12, pady=(6, 12))
        ttk.Label(
            dxf_export_frame,
            text=(
                "將「構件總覽」中目前選用的圍令與支撐方案寫回 DXF。"
                "右側共用預覽圖仍顯示相同的最終工程模型與配置結果。"
            ),
            wraplength=900,
            justify="left",
        ).pack(fill="x", padx=10, pady=(10, 8))
        self.export_results_dxf_button = ttk.Button(
            dxf_export_frame,
            text="匯出目前 0 個配置成果 DXF",
            command=self._export_visible_results_to_dxf,
        )
        self.export_results_dxf_button.pack(anchor="w", padx=10, pady=(0, 10))

    def _on_ascii_art_entry_focus_in(self, event=None):
        if hasattr(self, "ascii_art_entry"):
            self.ascii_art_entry.configure(
                bg="white",
                fg="black",
                insertbackground="black",
                selectbackground="#d9e8ff",
                selectforeground="black",
            )

    def _on_ascii_art_entry_focus_out(self, event=None):
        if hasattr(self, "ascii_art_entry"):
            self.ascii_art_entry.configure(
                bg="white",
                fg="black",
                insertbackground="black",
                selectbackground="#d9e8ff",
                selectforeground="black",
            )

    def _on_ascii_art_code_enter(self, event=None):
        code = self.ascii_art_code_var.get().strip()
        art_text = load_ascii_art(code)
        if art_text is None:
            return "break"
        self._show_ascii_art_window(code, art_text)
        self.ascii_art_code_var.set("")
        return "break"

    def _show_ascii_art_window(self, code, art_text):
        families = set(tkfont.families(self.root))
        font_family = "Consolas" if "Consolas" in families else "Courier New"

        lines = art_text.splitlines() or [""]
        line_count = len(lines)
        max_width = max(len(line) for line in lines)
        font_size = calculate_ascii_art_font_size(line_count, max_width)
        text_width = min(max(max_width, 40), 160)
        text_height = min(max(line_count, 10), 45)

        window = tk.Toplevel(self.root)
        window.title(f"ASCII Art - {code}")
        window.transient(self.root)
        window.resizable(True, True)
        window.state("zoomed")

        frame = ttk.Frame(window)
        frame.pack(fill="both", expand=True, padx=8, pady=8)
        frame.rowconfigure(1, weight=1)
        frame.columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                f"[ASCII]  File: {code}.txt   Lines: {line_count}   "
                f"Max Width: {max_width}   Font Size: {font_size}"
            ),
            font=(font_family, 9),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 6))

        text_widget = tk.Text(
            frame,
            width=text_width,
            height=text_height,
            wrap="none",
            font=(font_family, font_size),
            bg="black",
            fg="white",
            insertbackground="white",
            padx=8,
            pady=8,
        )
        y_scroll = ttk.Scrollbar(frame, orient="vertical", command=text_widget.yview)
        x_scroll = ttk.Scrollbar(frame, orient="horizontal", command=text_widget.xview)
        text_widget.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set,
        )
        text_widget.grid(row=1, column=0, sticky="nsew")
        y_scroll.grid(row=1, column=1, sticky="ns")
        x_scroll.grid(row=2, column=0, sticky="ew")

        text_widget.insert("1.0", art_text)
        text_widget.configure(state="disabled")

    def _project_case_json_files(self):
        self.project_cases_dir.mkdir(parents=True, exist_ok=True)
        managed = {
            path.parent.name: path
            for path in self.project_cases_dir.glob("*/project.json")
            if path.is_file()
        }
        legacy = {
            path.stem: path
            for path in self.project_cases_dir.glob("*.json")
            if path.is_file() and path.stem not in managed
        }
        return [
            {**legacy, **managed}[name]
            for name in sorted({*legacy, *managed})
        ]

    @staticmethod
    def _sanitize_project_case_name(project_name):
        name = str(project_name or "").strip()
        translation = str.maketrans({
            "<": "＜",
            ">": "＞",
            ":": "：",
            '"': "＂",
            "/": "／",
            "\\": "＼",
            "|": "｜",
            "?": "？",
            "*": "＊",
        })
        return name.translate(translation).strip()

    def _managed_project_case_path(self, project_name):
        safe_name = self._sanitize_project_case_name(project_name)
        if not safe_name:
            return None
        if safe_name.lower().endswith(".json"):
            safe_name = safe_name[:-5]
        return self.project_cases_dir / safe_name / "project.json"

    def _project_case_path(self, project_name):
        managed = self._managed_project_case_path(project_name)
        if managed is None:
            return None
        if managed.is_file():
            return managed
        legacy = self.project_cases_dir / f"{managed.parent.name}.json"
        return legacy if legacy.is_file() else managed

    def _validated_current_project_target(self):
        path = getattr(self, "current_project_path", None)
        if path is None:
            return None
        try:
            project_cases_dir = self.project_cases_dir.resolve()
            target_path = Path(path).resolve(strict=False)
        except (OSError, RuntimeError, ValueError):
            return None
        is_legacy = (
            target_path.parent == project_cases_dir
            and target_path.suffix.lower() == ".json"
            and target_path.name.lower() != "project.json"
        )
        is_managed = (
            target_path.name == "project.json"
            and target_path.parent.parent == project_cases_dir
        )
        if not (is_legacy or is_managed) or not target_path.is_file():
            return None
        return target_path, is_managed

    @staticmethod
    def _project_case_name_from_path(path):
        path = Path(path)
        return path.parent.name if path.name == "project.json" else path.stem

    def _refresh_project_case_list(self, selected_name=None, select_first=False):
        # Project discovery now belongs to the modal Open dialog.  Keep this
        # method as the existing post-save/load refresh contract for callers
        # that only need menu/action state synchronized.
        self._update_project_action_states()

    def _update_project_action_states(self, _event=None):
        self._sync_main_menu_projection()

    def _refresh_project_status_display(self):
        variable = getattr(self, "project_asset_status_var", None)
        if variable is None:
            return
        report = getattr(self, "dxf_asset_status_report", None)
        status_labels = {
            DxfStatus.READY: "可使用",
            DxfStatus.RUNTIME_READY: "已匯入，尚未保存管理副本",
            DxfStatus.VERIFIED_PENDING_SAVE: "重新連結已驗證，尚未儲存",
            DxfStatus.MANAGED_COPY_MODIFIED: "管理副本內容異常",
            DxfStatus.SOURCE_MODIFIED: "原始來源已修改",
            DxfStatus.MISSING: "管理副本遺失",
            DxfStatus.RELINK_REQUIRED: "需要重新連結",
            DxfStatus.BINDING_REQUIRED: "需要重新建立構件綁定",
            DxfStatus.LEGACY_NO_STATE: "舊專案缺少 DXF 綁定資訊",
            DxfStatus.INCOMPATIBLE: "DXF 與工程資料不相容",
            DxfStatus.GEOMETRY_COMPATIBLE: "幾何相容，等待確認",
            DxfStatus.NO_DXF: "未建立 DXF 關聯",
        }
        lines = [
            f"專案：{self._project_display_name()}",
            f"是否儲存：{'是' if self._project_is_saved() else '否'}",
            (
                "DXF 匯入流程："
                + {
                    DxfWorkflowStatus.NONE: "無進行中的 Review",
                    DxfWorkflowStatus.REVIEW: "尚未完成，可繼續",
                    DxfWorkflowStatus.COMPLETED: "已完成",
                }[self._current_dxf_workflow_status()]
            ),
        ]
        if report is None:
            lines.append("DXF 狀態：尚未檢查")
        else:
            lines.extend([
                f"DXF 狀態：{status_labels.get(report.status, report.status.value)}",
                f"管理副本：{'存在' if report.managed_exists else '找不到或尚未建立'}",
                f"原始來源：{'存在' if report.original_exists else '找不到或未記錄'}",
                f"狀態說明：{report.summary}",
            ])
            lines.extend(report.messages)
        if self._dxf_binding_is_stale():
            lines.append(
                "DXF 綁定：工程資料已修改；僅影響來源追蹤與重新確認，"
                "不阻止目前 Project 成果匯出"
            )
        compatibility = getattr(self, "last_dxf_compatibility_report", None)
        if compatibility is not None:
            lines.append(
                "最近 DXF 相容性："
                + status_labels.get(compatibility.status, compatibility.status.value)
            )
            lines.append(
                "構件匹配："
                f"{len(compatibility.matches)}/{compatibility.total_saved_components}"
            )
            lines.append(
                "需要人工處理："
                + (", ".join(compatibility.binding_required_ids) or "無")
            )
            if compatibility.incompatible_items:
                lines.append(
                    "不相容項目：" + "；".join(compatibility.incompatible_items)
                )
        lines.append(
            f"Solver 結果：{'已保留，未重新計算' if self.result_items else '目前無結果'}"
        )
        variable.set("\n".join(lines))
        source_variable = getattr(self, "dxf_import_source_var", None)
        if source_variable is not None:
            state = getattr(self, "dxf_last_import_debug", None)
            source = state.get("source_path") if isinstance(state, dict) else None
            source_variable.set(f"來源檔案：{source or '—'}")
        self._sync_main_menu_projection()

    def _load_selected_project_case(self):
        project_names = tuple(
            self._project_case_name_from_path(path)
            for path in self._project_case_json_files()
        )
        current_name = None
        current_path = getattr(self, "current_project_path", None)
        if current_path is not None:
            candidate = self._project_case_name_from_path(current_path)
            if candidate in project_names:
                current_name = candidate
        project_name = self._select_project_case_for_open(
            project_names,
            current_name=current_name,
        )
        if not project_name:
            return

        if not self._open_project_target_is_valid(project_name):
            messagebox.showwarning(
                "開啟專案",
                "選取的專案已不存在，請重新選擇。",
                parent=self.root,
            )
            return
        if (
            self._guard_unsaved_project_changes()
            is NavigationGuardOutcome.CANCELLED
        ):
            return
        try:
            self.load_project_case(project_name)
        except Exception as exc:
            messagebox.showerror("載入專案失敗", str(exc))

    def _select_project_case_for_open(self, project_names, *, current_name=None):
        return ProjectSelectionDialog(
            self.root,
            project_names,
            current_name=current_name,
        ).open()

    def _open_project_target_is_valid(self, project_name):
        target_path = self._project_case_path(project_name)
        return target_path is not None and target_path.is_file()

    def _delete_selected_project_case(self):
        """Backward-compatible handler name for the current-project action."""

        return self._delete_current_project_case()

    def _delete_current_project_case(self):
        validated = self._validated_current_project_target()
        if validated is None:
            messagebox.showwarning(
                "刪除專案",
                "目前專案沒有可刪除的有效儲存路徑。",
                parent=self.root,
            )
            return False
        target_path, is_managed = validated

        if not self._complete_active_edit_before_save():
            return False

        try:
            self._ensure_mutation_allowed()
        except RuntimeError as exc:
            messagebox.showwarning(
                "無法刪除專案",
                str(exc),
                parent=self.root,
            )
            return False

        project_name = self._project_case_name_from_path(target_path)
        managed_dxf = target_path.parent / "source" / "source.dxf"
        managed_dxf_text = (
            "是（將連同專案資料夾刪除）"
            if is_managed and managed_dxf.is_file()
            else "否"
        )
        dirty_text = (
            "是（未儲存變更將被捨棄）"
            if getattr(self, "project_dirty", False)
            else "否"
        )
        confirmed = messagebox.askyesno(
            "確認刪除",
            (
                f"確定要刪除目前專案：{project_name}\n\n"
                f"專案路徑：\n{target_path}\n\n"
                f"包含管理 DXF：{managed_dxf_text}\n"
                f"具有未儲存變更：{dirty_text}\n\n"
                "此動作無法復原。"
            ),
            parent=self.root,
        )
        if not confirmed:
            return False

        try:
            blank_outcome = self._prepare_blank_project_runtime_outcome()
        except Exception as exc:
            messagebox.showerror(
                "刪除專案",
                f"無法準備新的空白專案，尚未刪除任何檔案：\n{exc}",
                parent=self.root,
            )
            return False

        try:
            if is_managed:
                shutil.rmtree(target_path.parent)
            else:
                target_path.unlink()
        except Exception as exc:
            messagebox.showerror(
                "刪除專案",
                f"無法刪除：\n{target_path}\n\n原因：\n{exc}",
                parent=self.root,
            )
            return False

        self._commit_runtime_outcome(blank_outcome)
        try:
            self._project_after_commit(self._project_all_runtime_state)
        except Exception as exc:
            messagebox.showerror(
                "專案已刪除，但畫面更新失敗",
                (
                    f"已刪除專案：{project_name}\n"
                    "目前已切換為未命名的新專案。\n"
                    "請執行「⚠ 重新整理畫面」。\n\n"
                    f"原因：\n{exc}"
                ),
                parent=self.root,
            )
            return True

        messagebox.showinfo(
            "刪除專案",
            f"已刪除專案：\n{project_name}",
            parent=self.root,
        )
        return True

    def _prepare_blank_project_runtime_outcome(self):
        project_data = ProjectDataModel.new_project(
            inventory=self._load_default_inventory()
        )
        project_results = ProjectResultModel()
        dxf_status_report = self._ensure_project_service().inspect_dxf_state(
            None,
            None,
            None,
        )
        return ProjectStateMutationOutcome(
            project_data=project_data,
            project_results=project_results,
            solver_memory={},
            support_candidate_cache={},
            dxf_workflow_status=DxfWorkflowStatus.NONE,
            dxf_review_session=None,
            dxf_last_import_debug=None,
            dxf_asset=None,
            dxf_asset_status_report=dxf_status_report,
            last_dxf_compatibility_report=None,
            last_dxf_recovery_summary=None,
            last_cad_validation_report=None,
            current_project_path=None,
            project_dirty=False,
            project_dirty_reason="",
        )

    def _save_project_as(self):
        if not self._complete_active_edit_before_save():
            return ProjectSaveOutcome.cancelled()
        project_name = simpledialog.askstring(
            "另存新專案",
            "專案名稱：",
            parent=self.root,
        )
        if project_name is None:
            return ProjectSaveOutcome.cancelled()
        project_name = project_name.strip()
        if not project_name:
            messagebox.showwarning("儲存專案", "專案名稱不可空白。")
            return ProjectSaveOutcome.cancelled()

        path = self._project_case_path(project_name)
        if path is None:
            messagebox.showwarning("儲存專案", "專案名稱不可空白。")
            return ProjectSaveOutcome.cancelled()
        if path.exists():
            confirmed = messagebox.askyesno(
                "覆蓋專案",
                f"專案「{project_name}」已存在。\n是否覆蓋？",
                parent=self.root,
            )
            if not confirmed:
                return ProjectSaveOutcome.cancelled()

        try:
            saved_path = self.save_project_case(project_name)
        except Exception as exc:
            messagebox.showerror("儲存專案失敗", str(exc))
            return ProjectSaveOutcome.failed(exc)

        saved_name = self._project_case_name_from_path(saved_path)
        self._refresh_project_case_list(selected_name=saved_name)
        messagebox.showinfo("儲存專案", f"已儲存：\n{saved_path}")
        return ProjectSaveOutcome.saved(saved_path)

    def _save_current_project_case_from_prompt(self):
        """Backward-compatible command name used by older tests/extensions."""

        outcome = self._save_project_as()
        return outcome.path if outcome.status is ProjectSaveStatus.SAVED else None

    def _save_current_project(self):
        if not self._complete_active_edit_before_save():
            return ProjectSaveOutcome.cancelled()
        current = getattr(self, "current_project_path", None)
        if current is None:
            return self._save_project_as()
        project_name = self._project_case_name_from_path(current)
        try:
            saved_path = self.save_project_case(project_name)
        except Exception as exc:
            messagebox.showerror("儲存專案失敗", str(exc), parent=self.root)
            return ProjectSaveOutcome.failed(exc)
        self._refresh_project_case_list(selected_name=project_name)
        messagebox.showinfo("儲存專案", f"已儲存：\n{saved_path}", parent=self.root)
        return ProjectSaveOutcome.saved(saved_path)

    def _guard_unsaved_project_changes(self):
        """Resolve dirty state without invoking the requested destination."""

        if not self._complete_active_edit_before_save():
            return NavigationGuardOutcome.CANCELLED
        if not getattr(self, "project_dirty", False):
            return NavigationGuardOutcome.PROCEED
        decision = messagebox.askyesnocancel(
            "尚未儲存",
            (
                "目前專案有尚未儲存的變更。\n"
                "是：先儲存再繼續\n"
                "否：放棄變更並繼續\n"
                "取消：維持目前專案"
            ),
            parent=self.root,
        )
        if decision is None:
            return NavigationGuardOutcome.CANCELLED
        if decision is False:
            return NavigationGuardOutcome.PROCEED
        outcome = self._save_current_project()
        if outcome.status is ProjectSaveStatus.SAVED:
            return NavigationGuardOutcome.PROCEED
        return NavigationGuardOutcome.CANCELLED

    def _new_project(self):
        if (
            self._guard_unsaved_project_changes()
            is NavigationGuardOutcome.CANCELLED
        ):
            return
        self._reset_to_new_project()

    def _reset_to_new_project(self):
        """Perform the destructive New-project continuation."""

        self._ensure_mutation_allowed()
        self._member_draft = None

        self.project_data = ProjectDataModel.new_project(inventory=self._load_default_inventory())
        self._ensure_project_results().clear()
        self.project_result = None
        self.last_calculated_time = None
        self.current_project_path = None
        self.dxf_last_import_debug = None
        self.dxf_workflow_status = DxfWorkflowStatus.NONE
        self.dxf_review_session = None
        self.dxf_asset = None
        self.dxf_asset_status_report = self._ensure_project_service().inspect_dxf_state(
            None, None, None
        )
        self.last_dxf_compatibility_report = None
        self.last_dxf_recovery_summary = None
        self.solver_memory.clear()
        self.support_candidate_cache.clear()
        self._reset_preview_selection_scope()
        self._reset_result_history_views()
        for table_name in (
            "walers",
            "struts",
            "braces",
            "inventory",
            "material_specs",
        ):
            self._refresh_tree(table_name)
        self._refresh_results_tree()
        self.update_preview()
        self._refresh_dxf_workflow_ui()
        self._clear_project_dirty()

    def _relink_dxf(self):
        self._ensure_mutation_allowed()
        if self._current_dxf_workflow_status() == DxfWorkflowStatus.REVIEW:
            return self._relink_paused_dxf_review()
        file_path = filedialog.askopenfilename(
            title="重新連結 DXF",
            filetypes=(("DXF 圖檔", "*.dxf"), ("所有檔案", "*.*")),
            parent=self.root,
        )
        if not file_path:
            return
        service = self._ensure_project_service()
        saved_state = getattr(self, "dxf_last_import_debug", None)
        try:
            request = RelinkDxfRequest(
                candidate_path=Path(file_path),
                saved_state=saved_state,
                existing_asset=getattr(self, "dxf_asset", None),
                current_dxf_report=getattr(
                    self,
                    "dxf_asset_status_report",
                    None,
                ),
                project_rows=self._project_rows_by_table(),
            )
            result = service.try_exact_relink(request)
            if result is None:
                self.dxf_dialog_active = True
                try:
                    payload = DXFImportDialog(
                        self.root,
                        file_path,
                        initial_state=saved_state,
                        cad_event_watcher=self.cad_event_watcher,
                        material_specs=self.material_specs,
                        restore_saved_layer_classification=True,
                        allow_pause=False,
                    ).show()
                finally:
                    self.dxf_dialog_active = False
                if payload is None:
                    return
                if isinstance(payload, DXFImportDialogOutcome):
                    if payload.action != "complete" or payload.result is None:
                        return
                    candidate_result = payload.result
                else:
                    candidate_result, _unused_mode = payload
                result = service.relink_dxf(
                    RelinkDxfRequest(
                        candidate_path=Path(file_path),
                        saved_state=saved_state,
                        existing_asset=getattr(self, "dxf_asset", None),
                        current_dxf_report=getattr(
                            self,
                            "dxf_asset_status_report",
                            None,
                        ),
                        project_rows=request.project_rows,
                        candidate_state=candidate_result.to_debug_dict(),
                    )
                )

            self.last_dxf_compatibility_report = result.compatibility_report
            self.dxf_asset_status_report = result.dxf_status_report
            self._refresh_project_status_display()
            if not result.accepted:
                details = "\n".join(result.detail_lines)
                self._set_dxf_import_status(
                    "DXF 重新連結尚未通過",
                    source=file_path,
                    error=details,
                )
                self.show_result(
                    "DXF 重新連結未套用；原專案、Solver 結果與材料配置均未變更。\n"
                    + details
                )
                return

            self.dxf_last_import_debug = result.relinked_state
            self._mark_project_dirty("DXF 已重新連結，尚未保存管理副本")
            self._set_dxf_import_status(
                "DXF 重新連結成功，等待儲存專案",
                source=file_path,
            )
            self.show_result(
                "DXF 重新連結已驗證；Solver 結果、材料配置與既有人工修正均已保留。\n"
                + "\n".join(result.detail_lines)
                + "\n請儲存專案以更新 source/source.dxf。"
            )
        except (
            DXFImportError,
            ProjectPersistenceError,
            OSError,
            ValueError,
        ) as exc:
            self._set_dxf_import_status(
                "DXF 重新連結失敗",
                source=file_path,
                error=exc,
            )
            self.show_result(f"DXF 重新連結失敗：{exc}")

    @staticmethod
    def _paused_review_relink_details(result):
        lines = [str(result.summary)]
        lines.extend(str(line) for line in result.detail_lines if str(line))
        return "\n".join(lines)

    def _adopt_paused_review_relink(self, result):
        """Atomically adopt one Application-validated Review source result."""

        if (
            not result.accepted
            or result.relinked_state is None
            or result.dxf_status_report is None
            or result.workflow_status != DxfWorkflowStatus.REVIEW
        ):
            raise ValueError("Paused DXF Review 重新連結結果不可採用。")
        if self._current_dxf_workflow_status() != DxfWorkflowStatus.REVIEW:
            raise RuntimeError("目前不是可採用重新連結結果的 DXF Review。")

        previous_state = getattr(self, "dxf_last_import_debug", None)
        previous_report = getattr(self, "dxf_asset_status_report", None)
        previous_compatibility = getattr(
            self,
            "last_dxf_compatibility_report",
            None,
        )
        previous_recovery_summary = getattr(
            self,
            "last_dxf_recovery_summary",
            None,
        )
        previous_review_session = getattr(self, "dxf_review_session", None)
        previous_dirty = getattr(self, "project_dirty", False)
        previous_dirty_reason = getattr(self, "project_dirty_reason", "")
        try:
            self.dxf_last_import_debug = copy.deepcopy(result.relinked_state)
            self.dxf_asset_status_report = result.dxf_status_report
            self.last_dxf_compatibility_report = None
            self.last_dxf_recovery_summary = result.recovery_summary
            if (
                result.status
                == PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE
            ):
                if result.candidate_world_result is None:
                    raise ValueError(
                        "Compatible recovery 缺少候選 world_result cache。"
                    )
                self.dxf_review_session = {
                    "source_fingerprint": str(
                        result.relinked_state.get("source_fingerprint", "")
                    ).strip().upper(),
                    "world_result": result.candidate_world_result,
                }
            self._mark_project_dirty(result.dirty_reason)
        except Exception:
            self.dxf_last_import_debug = previous_state
            self.dxf_asset_status_report = previous_report
            self.last_dxf_compatibility_report = previous_compatibility
            self.last_dxf_recovery_summary = previous_recovery_summary
            self.dxf_review_session = previous_review_session
            self.project_dirty = previous_dirty
            self.project_dirty_reason = previous_dirty_reason
            try:
                self._update_window_title()
            except Exception:
                pass
            raise

    def _relink_paused_dxf_review(self):
        """Relink REVIEW by exact bytes or explicit compatible recovery."""

        if self._current_dxf_workflow_status() != DxfWorkflowStatus.REVIEW:
            raise RuntimeError("目前沒有可重新連結來源的 DXF Review。")
        while True:
            file_path = filedialog.askopenfilename(
                title="重新連結 DXF Review 來源",
                filetypes=(("DXF 圖檔", "*.dxf"), ("所有檔案", "*.*")),
                parent=self.root,
            )
            if not file_path:
                return None

            service = self._ensure_project_service()
            evaluation = service.evaluate_paused_review_relink(
                PausedReviewRelinkRequest(
                    candidate_path=Path(file_path),
                    saved_state=getattr(self, "dxf_last_import_debug", None),
                    workflow_status=self._current_dxf_workflow_status(),
                    material_specs=self.material_specs,
                )
            )
            if evaluation.status in {
                PausedReviewRelinkStatus.INCOMPATIBLE_SOURCE,
                PausedReviewRelinkStatus.VALIDATION_FAILED,
            } or evaluation.plan is None:
                details = self._paused_review_relink_details(evaluation)
                self._set_dxf_import_status(
                    "DXF Review 來源重新連結未套用",
                    source=file_path,
                    error=details,
                )
                retry = messagebox.askretrycancel(
                    "DXF Review 來源未通過驗證",
                    details + "\n\n是否選擇另一個 DXF 重試？",
                    parent=self.root,
                )
                if retry:
                    continue
                return None

            if (
                evaluation.status
                == PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE
            ):
                if evaluation.recovery_summary is None:
                    details = "Compatible recovery 缺少可檢視的摘要。"
                    self._set_dxf_import_status(
                        "DXF Review 來源重新連結未套用",
                        source=file_path,
                        error=details,
                    )
                    return None
                if not confirm_review_recovery(
                    self.root,
                    evaluation.recovery_summary,
                ):
                    return None
            elif evaluation.status != PausedReviewRelinkStatus.EXACT_MATCH:
                return None

            result = service.commit_paused_review_relink(
                evaluation.plan,
                current_saved_state=getattr(
                    self,
                    "dxf_last_import_debug",
                    None,
                ),
                current_workflow_status=self._current_dxf_workflow_status(),
            )
            if not result.accepted:
                details = self._paused_review_relink_details(result)
                self._set_dxf_import_status(
                    "DXF Review 來源重新連結未套用",
                    source=file_path,
                    error=details,
                )
                retry = messagebox.askretrycancel(
                    "DXF Review 來源驗證已失效",
                    details + "\n\n是否重新選擇 DXF？",
                    parent=self.root,
                )
                if retry:
                    continue
                return None

            try:
                self._adopt_paused_review_relink(result)
            except Exception as exc:
                self._set_dxf_import_status(
                    "DXF Review 來源重新連結失敗",
                    source=file_path,
                    error=exc,
                )
                messagebox.showerror(
                    "DXF Review 來源重新連結失敗",
                    str(exc),
                    parent=self.root,
                )
                return None

            self._set_dxf_import_status(
                "DXF Review 來源已重新連結，等待儲存專案",
                source=file_path,
            )
            self.show_result(
                (
                    "DXF Review 已採用候選重新辨識的恢復結果；"
                    "需重新檢查或已停用的項目仍保留在 Review。"
                    if result.status
                    == PausedReviewRelinkStatus.COMPATIBLE_RECOVERY_AVAILABLE
                    else "DXF Review 已重新連結至內容完全相同的來源；"
                    "既有人工修正與確認均已保留。"
                )
            )
            return self._continue_dxf_import()

    def _load_default_inventory(self):
        repository = getattr(self, "inventory_repository", None)
        if repository is None:
            return []
        return repository.list_items()

    def save_project_case(self, project_name):
        self._ensure_mutation_allowed()
        path = self._managed_project_case_path(project_name)
        if path is None:
            raise ValueError("專案名稱不可空白。")
        payload = self._build_project_payload(path)
        result = self._ensure_project_service().save_project(
            SaveProjectRequest(
                project_path=path,
                payload=payload,
                current_project_path=getattr(self, "current_project_path", None),
                existing_asset=getattr(self, "dxf_asset", None),
                import_state=getattr(self, "dxf_last_import_debug", None),
                current_dxf_report=getattr(
                    self,
                    "dxf_asset_status_report",
                    None,
                ),
                has_solver_result=bool(self.result_items),
            )
        )
        staged_results = copy.deepcopy(self._ensure_project_results())
        staged_results.persisted_payload = copy.deepcopy(
            result.payload.get("result")
        )
        outcome = replace(
            self._current_runtime_outcome(),
            project_results=staged_results,
            dxf_asset=copy.deepcopy(result.dxf_asset),
            current_project_path=result.project_path,
            dxf_asset_status_report=result.dxf_status_report,
            project_dirty=False,
            project_dirty_reason="",
        )
        self._commit_runtime_outcome(outcome)
        self._project_after_commit(self._update_window_title)
        return result.project_path

    def load_project_case(self, project_name, *, silent=False):
        self._ensure_mutation_allowed()
        path = self._project_case_path(project_name)
        if path is None or not path.is_file():
            raise FileNotFoundError(f"找不到專案：{project_name}")

        result = self._ensure_project_service().load_project(
            path,
            default_inventory=self._load_default_inventory(),
        )
        payload = result.payload
        self._adopt_hydrated_project(
            result.hydrated_project,
            dxf_status_report=result.dxf_status_report,
        )
        display_name = self._project_case_name_from_path(path)
        self._refresh_project_case_list(selected_name=display_name)
        if not silent:
            dxf_notice = f"DXF 狀態：{self.dxf_asset_status_report.summary}"
            if self.dxf_asset_status_report.status == DxfStatus.LEGACY_NO_STATE:
                dxf_notice = (
                    "此專案建立於舊版，未保存 DXF 構件綁定資訊。"
                    "既有 Solver 輸入、最佳化結果與材料配置仍可使用。"
                    "若要匯出 DXF，請重新建立 DXF 關聯。"
                    "此操作不會重新執行 Solver，也不會清除既有最佳化結果，"
                    "但可能需要重新確認構件對應。"
                )
            if self.result_items:
                self.show_result(
                    f"已載入專案：{display_name}\n已恢復計算結果與材料統計。\n"
                    f"{dxf_notice}"
                )
            else:
                self.show_result(
                    f"已載入專案：{display_name}\n此專案尚無計算結果。\n"
                    f"{dxf_notice}"
                )
        return payload

    def _build_material_summary_payload(
        self,
        project_results=None,
        project_data=None,
    ):
        if project_results is None and project_data is None:
            return ProjectResultModel.build_material_summary(
                self._collect_visible_material_usage(),
                self._inventory_quantity,
                unlimited_quantity=UNLIMITED_INVENTORY_QTY,
            )
        project_results = project_results or self._ensure_project_results()
        project_data = project_data or self._ensure_project_data()
        return ProjectResultModel.build_material_summary(
            project_results.collect_visible_material_usage(),
            InventoryLookup(project_data.inventory).quantity,
            unlimited_quantity=UNLIMITED_INVENTORY_QTY,
        )

    def _commit_manual_result_outcome(self, outcome):
        """Adopt prepared fields while preserving the established result owner."""
        owner = self._ensure_project_results()
        prepared = outcome.project_results
        owner_outcome = replace(outcome, project_results=owner)
        # Everything fallible precedes these plain assignments; no Tk callbacks
        # or serialization run between layout, metadata, time and dirty commit.
        owner._legacy_result_items = prepared._legacy_result_items
        owner._history = prepared._history
        owner._history_projection_context = prepared._history_projection_context
        owner.last_calculated_time = prepared.last_calculated_time
        owner.persisted_payload = prepared.persisted_payload
        self._commit_runtime_outcome(owner_outcome)

    def _stage_result_model_outcome(self, staged_results):
        """Prepare canonical result state without copying a mutable UI projection."""
        from bracing_optimizer.application.result_history import ResultHistory
        from bracing_optimizer.application.history_input_changes import owners
        ResultHistory.from_data(staged_results.enable_history().to_data(), owners=owners(self._ensure_project_data()))
        staged_results.refresh_history_projection(self._ensure_project_data())
        staged_results.persisted_payload = staged_results.to_payload([])
        return replace(self._current_runtime_outcome(), project_results=staged_results,
                       project_dirty=True, project_dirty_reason="成果配置已變更")

    def _show_current_validation_details(self):
        from bracing_optimizer.application.result_status import validation_details
        dialog = tk.Toplevel(self.root)
        dialog.title("目前結果驗證明細")
        dialog.geometry("900x650")
        details = scrolledtext.ScrolledText(dialog, wrap="word")
        details.pack(fill="both", expand=True, padx=12, pady=12)
        details.insert("1.0", validation_details(self._ensure_project_results()))
        details.configure(state="disabled")

    def _validate_current_results(self) -> None:
        """Resolve visible engineering edits before explicit result validation."""
        if not self._complete_engineering_edits_before_solver():
            return
        self._schedule_result_validation()

    def _schedule_result_validation(self):
        """Run one explicit/adoption validation; late snapshots never self-retry."""
        from bracing_optimizer.application.result_validation import ValidateProjectResults
        try:
            self._ensure_mutation_allowed()
        except RuntimeError as exc:
            self.show_result(str(exc))
            return
        if hasattr(self, "result_validation_var"):
            self.result_validation_var.set("結果驗證中；目前方案與勾選保持。")
        use_case = ValidateProjectResults()
        try:
            snapshot = use_case.snapshot(self._ensure_project_data(), self._ensure_project_results())
        except Exception as exc:
            LOGGER.exception("Result validation snapshot failed")
            self.show_result(f"成果已保留，結果驗證無法開始：{exc}")
            return

        def finish(outcome, error):
            if error is not None:
                if hasattr(self, "result_validation_var"):
                    self.result_validation_var.set("結果驗證執行失敗，請再次執行結果驗證。")
                self.show_result(f"成果已保留，結果驗證執行失敗：{error}；請再次執行結果驗證。")
                return
            if not use_case.commit(self._ensure_project_data(), self._ensure_project_results(), outcome):
                return
            self._mark_project_dirty("結果驗證已更新")
            self._project_after_commit(lambda: self._project_result_adoption())

        def worker():
            try:
                outcome, error = use_case.evaluate(snapshot), None
            except Exception as exc:
                LOGGER.exception("Result validation failed")
                outcome, error = None, exc
            try:
                self.root.after(0, lambda: finish(outcome, error))
            except (RuntimeError, tk.TclError):
                LOGGER.info("Result validation discarded after window close")

        try:
            threading.Thread(target=worker, daemon=True).start()
        except Exception as exc:
            LOGGER.exception("Could not start result validation worker")
            self.show_result(f"成果已保留，結果驗證無法開始：{exc}")

    def _project_result_adoption(self, *, selected_id=None, message=None):
        self._refresh_results_tree(selected_id=selected_id)
        self._update_material_summary()
        self._select_results_tab()
        self.update_preview()
        self._update_window_title()
        if message:
            self.show_result(message)

    @staticmethod
    def _serialize_support_plan(plan):
        return ProjectResultModel.serialize_support_plan(plan)

    @staticmethod
    def _deserialize_support_plan(data):
        return ProjectResultModel.deserialize_support_plan(data)

    @staticmethod
    def _serialize_result_item(result_id, item):
        return ProjectResultModel.serialize_result_item(result_id, item)

    @staticmethod
    def _deserialize_result_item(payload):
        return ProjectResultModel.deserialize_result_item(payload)

    def _build_project_result_payload(self):
        return self._ensure_project_results().to_payload(
            self._build_material_summary_payload()
        )

    def _mark_results_updated(self):
        self._ensure_project_results().mark_updated(
            self._build_material_summary_payload()
        )
        self._mark_project_dirty("成果配置已變更")

    def _build_project_payload(self, path=None):
        project_name = (
            self._project_case_name_from_path(path)
            if path
            else "未命名專案"
        )
        return self._ensure_project_service().build_project_payload(
            BuildProjectPayloadRequest(
                project_name=project_name,
                project_data=self._ensure_project_data(),
                project_results=self._ensure_project_results(),
                workflow_status=self._current_dxf_workflow_status(),
                dxf_import_state=getattr(
                    self,
                    "dxf_last_import_debug",
                    None,
                ),
                dxf_asset=getattr(self, "dxf_asset", None),
            )
        )

    def _apply_project_payload(self, payload, path=None):
        self._ensure_mutation_allowed()
        hydrated = self._ensure_project_service().hydrate_project(
            payload,
            project_path=path,
            default_inventory=self._load_default_inventory(),
        )
        self._adopt_hydrated_project(hydrated)

    def _adopt_hydrated_project(self, hydrated, *, dxf_status_report=None):
        """Adopt an already validated application state, then refresh the UI."""

        self._ensure_mutation_allowed()
        self._member_draft = None

        outcome = replace(
            self._current_runtime_outcome(),
            project_data=hydrated.project_data,
            project_results=hydrated.project_results,
            solver_memory={},
            support_candidate_cache={},
            dxf_workflow_status=hydrated.workflow_status,
            dxf_review_session=None,
            dxf_last_import_debug=hydrated.dxf_import_state,
            dxf_asset=hydrated.dxf_asset,
            dxf_asset_status_report=(
                dxf_status_report
                if dxf_status_report is not None
                else getattr(self, "dxf_asset_status_report", None)
            ),
            last_dxf_compatibility_report=None,
            last_dxf_recovery_summary=None,
            last_cad_validation_report=None,
            current_project_path=hydrated.project_path,
            project_dirty=False,
            project_dirty_reason="",
        )
        self._commit_runtime_outcome(outcome)
        self._reset_preview_selection_scope()

        def refresh_project():
            self._reset_result_history_views()
            self._project_all_runtime_state()

        self._project_after_commit(refresh_project)

    def _on_results_tree_click(self, event):
        if self.results_tree.identify_region(event.x, event.y) != "cell":
            return
        column_id = self.results_tree.identify_column(event.x)
        if self._tree_column_key(self.results_tree, column_id) != "Visible":
            return
        item_id = self.results_tree.identify_row(event.y)
        if not item_id:
            return
        self.results_tree.selection_set(item_id)
        if self._is_result_group_iid(item_id):
            self._toggle_result_group_visibility(item_id)
        elif self._is_support_plan_iid(item_id):
            zoning, support_id = self._parse_support_plan_iid(item_id)
            self._toggle_support_plan_visibility(zoning, support_id)
        else:
            self._toggle_result_visibility(item_id)
        return "break"

    def _visible_result_scope(self):
        counts = {"waler": 0, "support": 0}
        member_occurrences = Counter()
        for result_id, item in self.result_items.items():
            result_type = item.get("type")
            result = item.get("result")
            if result_type == "waler":
                if not item.get("visible", True) or not isinstance(result, dict):
                    continue
                member_id = str(result.get("waler_id", "") or result_id).strip()
                counts["waler"] += 1
                member_occurrences[("圍令", member_id)] += 1
                continue
            if result_type != "support" or result is None:
                continue
            for plan in list(getattr(result, "plans", []) or []):
                support_id = str(getattr(plan, "support_id", "") or "").strip()
                if support_id and self._support_plan_visible(item, support_id):
                    counts["support"] += 1
                    member_occurrences[("支撐", support_id)] += 1
        conflicts = tuple(
            (kind, member_id, quantity)
            for (kind, member_id), quantity in sorted(member_occurrences.items())
            if quantity > 1
        )
        return counts, conflicts

    def _update_result_action_states(self, _event=None):
        if not hasattr(self, "results_tree"):
            return

        counts, conflicts = self._visible_result_scope()
        total = counts["waler"] + counts["support"]
        can_export_excel = total > 0 and not conflicts
        self.export_results_excel_button.configure(
            text=f"匯出目前 {total} 個配置成果 Excel",
            state="normal" if can_export_excel else "disabled",
        )
        has_coordinate_metadata = isinstance(
            getattr(self, "dxf_last_import_debug", None),
            dict,
        )
        can_export = total > 0 and not conflicts
        self.export_results_dxf_button.configure(
            text=f"匯出目前 {total} 個配置成果 DXF",
            state="normal" if can_export else "disabled",
        )

        scope_text = (
            f"目前顯示：圍令 {counts['waler']} 個、支撐 {counts['support']} 支；"
            "材料統計、Excel 與 DXF 匯出皆以這些顯示方案為範圍。"
        )
        if conflicts:
            conflict_text = "、".join(
                f"{kind} {member_id} 同時顯示 {quantity} 個方案"
                for kind, member_id, quantity in conflicts
            )
            scope_text += f"  ⚠ {conflict_text}；匯出前請每個構件只保留一個方案。"
            color = "#b71c1c"
        elif total and not has_coordinate_metadata:
            scope_text += (
                "  目前缺少 Project → World 座標資訊；按下 DXF 匯出時"
                "會顯示需要補齊的資料。Excel 材料明細仍可匯出。"
            )
            color = "#8a5a00"
        else:
            color = "#37474f"
        self.result_scope_var.set(scope_text)
        self.result_scope_label.configure(foreground=color)

    def _on_results_tree_space(self, event=None):
        selected = self.results_tree.selection()
        if selected:
            selected_id = selected[0]
            if self._is_result_group_iid(selected_id):
                self._toggle_result_group_visibility(selected_id)
            elif self._is_support_plan_iid(selected_id):
                zoning, support_id = self._parse_support_plan_iid(selected_id)
                self._toggle_support_plan_visibility(zoning, support_id)
            else:
                self._toggle_result_visibility(selected_id)
        return "break"

    def _on_results_tree_double_click(self, event):
        if self.results_tree.identify_region(event.x, event.y) not in ("cell", "tree"):
            return
        result_id = self.results_tree.identify_row(event.y)
        if not result_id:
            return
        self.results_tree.selection_set(result_id)
        if self._is_result_group_iid(result_id):
            is_open = bool(self.results_tree.item(result_id, "open"))
            self.results_tree.item(result_id, open=not is_open)
            return "break"
        if self._is_support_plan_iid(result_id):
            zoning, support_id = self._parse_support_plan_iid(result_id)
            self._open_support_plan_editor(zoning, support_id)
            return "break"
        item = self.result_items.get(result_id)
        if item and item.get("type") == "waler":
            self._open_waler_plan_editor(result_id)
            return "break"
        self._show_result_details(result_id)
        return "break"

    @staticmethod
    def _tree_column_key(tree, column_id):
        if column_id == "#0":
            return None
        try:
            column_index = int(str(column_id).lstrip("#")) - 1
        except ValueError:
            return None
        columns = list(tree["columns"])
        if not 0 <= column_index < len(columns):
            return None
        return columns[column_index]

    def _show_result_details(self, result_id):
        item = self.result_items.get(result_id)
        if item is None:
            return

        result_type = item.get("type", "")
        type_name = "圍令" if result_type == "waler" else "支撐"
        detail_window = tk.Toplevel(self.root)
        detail_window.title(f"結果詳細資料 - {type_name} {result_id}")
        detail_window.geometry("760x620")
        detail_window.minsize(560, 420)
        detail_window.transient(self.root)

        detail_text = scrolledtext.ScrolledText(
            detail_window,
            wrap="word",
            font=("Microsoft JhengHei", 10),
            padx=12,
            pady=12,
        )
        detail_text.pack(fill="both", expand=True, padx=8, pady=(8, 4))
        detail_text.insert("1.0", self._format_result_details(result_id, item))
        detail_text.configure(state="disabled")

        ttk.Button(
            detail_window,
            text="關閉",
            command=detail_window.destroy,
        ).pack(anchor="e", padx=8, pady=(4, 8))

    def _visible_dxf_export_plans(self, legality_rows=None):
        result_model = self._ensure_project_results()
        if legality_rows is None:
            legality_rows = result_model.collect_visible_export_legality()
        legality_by_member = {
            (row.result_id, row.member_kind, row.member_id): row
            for row in legality_rows
        }
        plans = []
        for result_id, item in self.result_items.items():
            if not item.get("visible", True):
                continue
            result_type = item.get("type")
            result = item.get("result")
            if result_type == "waler" and isinstance(result, dict):
                plan = result.get("selected_plan") or {}
                member_id = str(result.get("waler_id", "") or "").strip()
                if not member_id or not isinstance(plan, dict):
                    continue
                raw_pieces = list(plan.get("pieces", []) or [])
                if not raw_pieces:
                    raw_pieces = [
                        ("steel", length)
                        for length in list(plan.get("segments", []) or [])
                    ]
                    adjustment = float(plan.get("tail_adjustment", 0) or 0)
                    if adjustment > 0:
                        raw_pieces.append(("shim", adjustment))
                pieces = tuple(
                    ExportPiece(str(kind).lower(), float(length))
                    for kind, length in raw_pieces
                )
                if pieces:
                    legality = legality_by_member.get(
                        (str(result_id), "waler", member_id)
                    )
                    if legality is None:
                        raise ValueError(
                            f"圍令 {member_id} 缺少匯出合法性投影"
                        )
                    plans.append(
                        MemberExportPlan(
                            member_id,
                            "waler",
                            pieces,
                            float(plan.get("gap", 0) or 0),
                            str(result_id),
                            legality.valid,
                            legality.reasons,
                            elevation_status=legality.elevation_status,
                            validation_state=legality.validation_state,
                        )
                    )
                continue

            if result_type != "support" or result is None:
                continue
            for plan in list(getattr(result, "plans", []) or []):
                member_id = str(getattr(plan, "support_id", "") or "").strip()
                if not member_id or not self._support_plan_visible(item, member_id):
                    continue
                pieces = tuple(
                    ExportPiece(str(kind).lower(), float(length))
                    for kind, length in list(getattr(plan, "pieces", []) or [])
                )
                if pieces:
                    legality = legality_by_member.get(
                        (str(result_id), "support", member_id)
                    )
                    if legality is None:
                        raise ValueError(
                            f"支撐 {member_id} 缺少匯出合法性投影"
                        )
                    plans.append(
                        MemberExportPlan(
                            member_id,
                            "strut",
                            pieces,
                            float(getattr(plan, "gap", 0) or 0),
                            str(result_id),
                            legality.valid,
                            legality.reasons,
                            result_model.support_export_provenance(str(result_id), member_id, result),
                            legality.elevation_status,
                            validation_state=legality.validation_state,
                        )
                    )
        return plans

    def _export_visible_results_to_excel(self):
        counts, conflicts = self._visible_result_scope()
        total = counts["waler"] + counts["support"]
        if not total:
            messagebox.showwarning(
                "匯出 Excel",
                "目前沒有勾選為可見的圍令或支撐配置。",
                parent=self.root,
            )
            return
        if conflicts:
            details = "\n".join(
                f"- {kind} {member_id}：{quantity} 個方案"
                for kind, member_id, quantity in conflicts
            )
            messagebox.showwarning(
                "匯出範圍衝突",
                (
                    "同一構件不能同時匯出多個方案：\n\n"
                    f"{details}\n\n請先取消多餘方案的顯示。"
                ),
                parent=self.root,
            )
            return

        try:
            result_model = self._ensure_project_results()
            legality_rows = result_model.collect_visible_export_legality()
            detail_rows = result_model.collect_visible_material_details(
                legality_rows
            )
            summary_rows = self._build_material_summary_payload()
        except MaterialDetailBuildError as exc:
            messagebox.showerror(
                "匯出 Excel 失敗",
                f"可見方案含有無法匯出的材料資料：\n{exc}",
                parent=self.root,
            )
            return
        if not detail_rows:
            messagebox.showwarning(
                "匯出 Excel",
                "目前顯示的配置成果沒有可匯出的材料。",
                parent=self.root,
            )
            return

        initial_directory = Path.cwd()
        project_path = getattr(self, "current_project_path", None)
        if project_path is not None and Path(project_path).parent.is_dir():
            initial_directory = Path(project_path).parent
        project_name = self._project_display_name()
        output_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="匯出配置材料明細 Excel",
            initialdir=str(initial_directory),
            initialfile=f"{project_name}_配置材料明細.xlsx",
            defaultextension=".xlsx",
            filetypes=(("Excel 活頁簿", "*.xlsx"), ("所有檔案", "*.*")),
        )
        if not output_path:
            return

        try:
            from bracing_optimizer.application.result_status import status_rows
            report = self.excel_result_exporter.export(
                output_path,
                detail_rows,
                summary_rows,
                project_name=project_name,
                status_rows=status_rows(self._ensure_project_data(), result_model),
                combination=result_model.current_validation["combination"],
            )
        except (ExcelResultExportError, OSError) as exc:
            messagebox.showerror(
                "匯出 Excel 失敗",
                str(exc),
                parent=self.root,
            )
            return

        messagebox.showinfo(
            "配置材料明細已匯出",
            (
                f"已匯出 {report.detail_row_count} 筆逐根材料明細，"
                f"共 {self._format_result_value(report.material_quantity)} 件材料。\n"
                f"材料彙總：{report.summary_row_count} 筆。\n\n"
                f"成果檔：\n{report.output_path}"
            ),
            parent=self.root,
        )

    def _export_visible_results_to_dxf(self):
        dxf_state = getattr(self, "dxf_last_import_debug", None)
        try:
            export_mode, coordinate_system = resolve_dxf_export_context(dxf_state)
        except DXFResultExportError as exc:
            messagebox.showwarning(
                "缺少 Project → World 座標資訊",
                (
                    f"{exc}\n\n"
                    "目前 schema 3 尚未把座標系獨立保存為 Project metadata；"
                    "請先由 DXF Import 建立明確的 world/local 座標資訊。"
                ),
                parent=self.root,
            )
            return

        try:
            plans = self._visible_dxf_export_plans()
        except (TypeError, ValueError) as exc:
            messagebox.showerror(
                "匯出 DXF 失敗",
                f"可見方案含有無法匯出的分段資料：\n{exc}",
                parent=self.root,
            )
            return

        if not plans:
            messagebox.showwarning(
                "匯出 DXF",
                "目前沒有勾選為可見的圍令或支撐配置。",
                parent=self.root,
            )
            return
        duplicate_members = [
            (role, member_id, quantity)
            for (role, member_id), quantity in Counter(
                (plan.role, plan.member_id) for plan in plans
            ).items()
            if quantity > 1
        ]
        if duplicate_members:
            labels = {"waler": "圍令", "strut": "支撐"}
            details = "\n".join(
                f"- {labels.get(role, role)} {member_id}：{quantity} 個方案"
                for role, member_id, quantity in duplicate_members
            )
            messagebox.showwarning(
                "匯出範圍衝突",
                f"同一構件不能同時匯出多個方案：\n\n{details}\n\n請先取消多餘方案的顯示。",
                parent=self.root,
            )
            return

        if export_mode is DXFExportMode.RESULT_ONLY:
            messagebox.showinfo(
                "DXF 匯出模式：Result-only",
                (
                    "本次將建立 result-only DXF。\n"
                    "檔案只包含目前可見的 Solver 結果，不包含來源背景或 "
                    "Project geometry。\n"
                    "Project 座標會直接作為圖面座標。"
                ),
                parent=self.root,
            )
        else:
            messagebox.showinfo(
                "DXF 匯出模式：Source-backed",
                (
                    "本次將建立 source-backed DXF，沿用已保存的 Project → WCS "
                    "座標資訊與既有來源支援輸出內容。"
                ),
                parent=self.root,
            )

        source_text = (
            str(dxf_state.get("source_path", "") or "").strip()
            if isinstance(dxf_state, Mapping)
            else ""
        )
        source_hint = Path(source_text) if source_text else None
        dxf_asset = getattr(self, "dxf_asset", None)
        asset_name = (
            str(dxf_asset.get("original_file_name", "") or "").strip()
            if isinstance(dxf_asset, dict)
            else ""
        )
        if source_hint is not None and source_hint.stem:
            source_stem = source_hint.stem
        elif asset_name:
            source_stem = Path(asset_name).stem
        else:
            source_stem = "支撐配置"

        initial_directory = Path.cwd()
        if source_hint is not None and source_hint.parent.is_dir():
            initial_directory = source_hint.parent
        else:
            project_path = getattr(self, "current_project_path", None)
            if project_path is not None and Path(project_path).parent.is_dir():
                initial_directory = Path(project_path).parent

        default_name = f"{source_stem}_支撐配置成果.dxf"
        output_path = filedialog.asksaveasfilename(
            parent=self.root,
            title="建立乾淨支撐配置成果DXF",
            initialdir=str(initial_directory),
            initialfile=default_name,
            defaultextension=".dxf",
            filetypes=(("DXF 圖檔", "*.dxf"), ("所有檔案", "*.*")),
        )
        if not output_path:
            return

        try:
            from bracing_optimizer.application.result_status import status_rows
            model = self._ensure_project_results()
            report = export_results_to_dxf(
                output_path,
                plans,
                self.walers,
                self.struts,
                self.braces,
                coordinate_system,
                export_mode=export_mode,
                status_rows=status_rows(self._ensure_project_data(), model),
                combination=model.current_validation["combination"],
                background_state=(
                    dxf_state if isinstance(dxf_state, Mapping) else None
                ),
            )
        except (DXFResultExportError, OSError, ezdxf.DXFError) as exc:
            messagebox.showerror(
                "匯出 DXF 失敗",
                str(exc),
                parent=self.root,
            )
            return

        role_labels = {
            "waler": "圍令",
            "strut": "支撐",
            "brace": "斜撐",
            "corner_brace": "角撐",
            "column": "中間柱",
            "beam": "托梁",
            "auxiliary": "輔助線",
            "continuous_wall": "連續壁",
        }
        background_summary = "、".join(
            f"{role_labels.get(role, role)} {count}"
            for role, count in report.background_counts
        ) or "無"
        fallback_summary = ""
        if report.layer_name_fallbacks:
            fallback_summary = "\n圖層名稱替代：\n" + "\n".join(
                f"- {item.original_name or '<空白>'} → {item.output_name}"
                for item in report.layer_name_fallbacks
            )
        if report.export_mode is DXFExportMode.RESULT_ONLY:
            context_summary = (
                "模式：Result-only\n"
                "座標：使用 Project 座標直接輸出；未對齊任何來源圖面。\n"
                "合併至其他圖面時需自行定位。\n"
            )
        else:
            context_summary = (
                "模式：Source-backed\n"
                f"座標：原始世界座標；單位：{report.coordinate_units}\n"
                f"背景：{report.background_layer_count}個圖層、"
                f"{report.background_segment_count}條線段\n"
                f"背景內容：{background_summary}\n"
                f"目前 Project 工程線：{report.project_geometry_count} 條\n"
                "Project 圖層：SD_PROJECT_WALER、SD_PROJECT_STRUT、"
                "SD_PROJECT_BRACE\n"
            )
        result_layers = []
        if report.result_waler_count:
            result_layers.append("SD_RESULT_WALER")
        if report.result_support_count:
            result_layers.append("SD_RESULT_SUPPORT")
        result_layer_summary = "、".join(result_layers)
        messagebox.showinfo(
            "支撐配置成果DXF已建立",
            (
                "已建立乾淨DXF成果檔；原始DXF未被重新儲存或修改。\n"
                f"DXF版本：{report.dxf_version}\n"
                f"{context_summary}"
                f"成果圖層：{result_layer_summary}\n"
                f"最終結構檢查：{report.final_audit.error_count}項錯誤、"
                f"{report.final_audit.fix_count}項修復\n"
                f"Dimension：{report.actual_dimension_count}／"
                f"{report.dimension_count}\n"
                f"Jack Block Reference：{report.actual_jack_count}／"
                f"{report.jack_count}\n\n"
                f"成果構件：圍令{report.result_waler_count}、"
                f"支撐{report.result_support_count}\n"
                f"成果檔：\n{report.output_path}\n\n"
                f"{report.merge_guidance}"
                f"{fallback_summary}"
            ),
            parent=self.root,
        )

    def _support_plan_editing(self):
        support_builder, _ = self._ensure_solver_input_builders()
        return SupportPlanEditing(
            self._ensure_project_data(),
            support_builder,
        )

    @staticmethod
    def _support_plan_piece_rows(plan):
        return [
            (str(piece_type).lower(), int(round(length)))
            for piece_type, length in list(getattr(plan, "pieces", []) or [])
        ]

    @staticmethod
    def _support_kind_label(kind):
        return {
            "steel": "鋼材",
            "shim": "調整塊",
            "jack": "千斤頂",
        }.get(str(kind).lower(), str(kind))

    @staticmethod
    def _support_kind_key(value):
        text = str(value or "").strip().lower()
        return {
            "steel": "steel",
            "鋼材": "steel",
            "shim": "shim",
            "墊片": "shim",
            "調整塊": "shim",
            "jack": "jack",
            "千斤頂": "jack",
        }.get(text, "")

    @staticmethod
    def _find_support_forbidden_zone_hit(plan, config):
        return SupportPlanEditing.find_forbidden_zone_hit(plan, config)

    def _format_support_status(self, plan, config):
        valid = bool(getattr(plan, "valid", False)) and not getattr(plan, "reason", "")
        if valid:
            return "狀態：✅ 合法\n✅ 所有檢查均符合規範"

        lines = ["狀態：❌ 不合法"]
        reason = str(getattr(plan, "reason", "") or "").strip()
        if reason:
            for part in reason.split(";"):
                part = part.strip()
                if part:
                    lines.append(f"❌ {part}")

        lines.extend(format_support_issue_details(plan))
        zone_hit = self._find_support_forbidden_zone_hit(plan, config)
        if zone_hit:
            joint, zone_start, zone_end, zone_type = zone_hit
            lines.extend([
                "",
                "違規位置說明",
                f"接頭位置：{self._format_result_value(joint)} mm",
                f"禁止區：{self._format_result_value(zone_start)} ~ {self._format_result_value(zone_end)} mm",
                f"類型：{zone_type}",
            ])
        return "\n".join(lines)

    def _format_support_plan_breakdown(
        self,
        plan,
        config,
        neighbor_checks=None,
        solution=None,
        analysis=None,
        lifecycle=None,
    ):
        if lifecycle and lifecycle.get("engineering_assessment") == "invalidated":
            neighbor_checks = ()
        breakdown = dict(getattr(plan, "breakdown", {}) or {})
        short_penalty = breakdown.get("short_penalty", 0.0)
        joint_penalty = breakdown.get("joint_penalty", 0.0)
        gap_penalty = breakdown.get("gap_penalty", 0.0)
        jack_edge_penalty = breakdown.get("jack_edge_penalty", 0.0)
        invalid_penalty = breakdown.get("invalid_penalty", 0.0)
        analysis = analysis or SupportPlanEditing.analyze_plan(
            plan,
            neighbor_checks,
            solution,
        )
        lines = [
            f"支撐：{getattr(plan, 'support_id', '')}",
            f"總長：{self._format_result_value(getattr(config, 'total_length', '無資料'))} mm",
            f"目標千斤頂區域：{config.target_jack_regions}",
            "",
            self._format_support_status(plan, config),
            "",
            f"千斤頂完整位置：{format_jack_placements(plan)}",
            f"接頭位置：{self._format_result_list(getattr(plan, 'joints', []))}",
            f"餘長(mm)：{self._format_result_value(getattr(plan, 'gap', '無資料'))}",
            "",
            "【品質評分】",
            f"短鋼材：{analysis.short_count} × {self._format_result_value(analysis.short_penalty_weight)} = {self._format_result_value(short_penalty)}",
            f"接頭數：{analysis.joint_count} × {self._format_result_value(analysis.joint_penalty_weight)} = {self._format_result_value(joint_penalty)}",
            f"餘長：|{self._format_result_value(getattr(plan, 'gap', 0))} - {analysis.target_gap}| × {self._format_result_value(analysis.gap_penalty_weight)} = {self._format_result_value(gap_penalty)}",
            f"千斤頂靠近端部：{self._format_result_value(jack_edge_penalty)}",
            "-" * 50,
            f"品質分數：{self._format_result_value(analysis.quality_score)}",
            "",
            "【群組檢查】",
        ]
        if neighbor_checks:
            for item in neighbor_checks:
                relation = item.get("relation", "相鄰支撐")
                historical_common = item.get("comparison_semantics") is SupportComparisonSemantics.COMMON_REGIONS_V1
                empty_pair_text = "保存評估無同共同區域配對" if historical_common else "無實際 Jack 配對"
                lines.extend([
                    f"與{relation}：{item.get('support_id', '')}",
                    "比較資料：已保存快照" if item.get("comparison_source") == "saved" else "比較資料：本次完整投影評估",
                    f"千斤頂投影間距：{self._format_result_value(item['distance']) + ' mm' if item['distance'] is not None else '不適用（' + empty_pair_text + '）'}",
                    "不適用：" + empty_pair_text if item["distance"] is None else "✅ 合法" if item.get("ok") else f"❌ 小於規定 {self._format_result_value(item.get('minimum_distance', analysis.minimum_jack_distance))} mm",
                    (
                        "歷史共同區域配對；新投影間距規則未重算" if historical_common
                        else "不分區域比較全部實際 Jack 投影間距；區域差異懲罰：0"
                    ),
                    "",
                ])
                for comparison in item.get("comparisons", ()):
                    lines.append(
                        f"投影配對：{comparison.first_member_id} piece_index={comparison.first_piece_index}"
                        f"（局部區{comparison.first_local_region}／{comparison.first_local_center:g} mm；投影{comparison.first_center:g} mm）"
                        f" ↔ {comparison.second_member_id} piece_index={comparison.second_piece_index}"
                        f"（局部區{comparison.second_local_region}／{comparison.second_local_center:g} mm；投影{comparison.second_center:g} mm），距離 {comparison.distance:g} mm，"
                        f"{'合法' if comparison.valid else '不合法'}"
                    )
        else:
            saved_view = support_comparison_view("", solution, lifecycle=lifecycle)
            if saved_view is not None and saved_view.spacing_status in ("unassessed", "saved_assessment_inconsistent", "assessment_invalidated"):
                lines.append("相鄰投影比較未重算或保存證據不足；請參閱比較來源。")
            else:
                lines.append("無相鄰支撐")
                lines.append("Jack 距離：不適用")
            lines.append("")
        lines.extend([
            "【求解器排序分數】",
            f"品質分數：{self._format_result_value(analysis.quality_score)}",
            f"不合法懲罰：{self._format_result_value(invalid_penalty)}",
            f"Jack Region 群組懲罰：{self._format_result_value(analysis.region_group_penalty)}",
            f"材料比例懲罰：{self._format_result_value(analysis.material_ratio_penalty)}",
            f"群組懲罰合計：{self._format_result_value(analysis.group_penalty)}",
            "-" * 50,
            f"排序用總分：{self._format_result_value(analysis.ranking_score)}",
        ])
        if lifecycle and lifecycle.get("engineering_assessment") == "invalidated":
            if "【求解器排序分數】" in lines:
                lines = lines[:lines.index("【求解器排序分數】")]
        if solution is not None:
            lines.extend(self._format_support_global_analysis_lines(solution, lifecycle=lifecycle))
        return "\n".join(lines)

    def _adopt_support_plan_edit(self, item, staged, zoning, support_id):
        """Commit one changed Support edit and refresh formal result views."""

        self._ensure_mutation_allowed()
        if not staged.changed:
            return False

        from bracing_optimizer.application.manual_result_history import stage_support_history_edit
        prepared = stage_support_history_edit(self._ensure_project_data(), self._ensure_project_results(), zoning, staged)
        if not prepared.changed:
            return False
        self._commit_manual_result_outcome(self._stage_result_model_outcome(prepared.project_results))
        selected_id = self._support_plan_iid(prepared.view_key, support_id)

        def refresh_projection():
            self._refresh_results_tree(selected_id=selected_id)
            parent_id = (
                self.results_tree.parent(selected_id)
                if self.results_tree.exists(selected_id)
                else ""
            )
            if parent_id:
                self.results_tree.item(parent_id, open=True)
            self.update_preview(preserve_view=True)

        self._project_after_commit(refresh_projection)
        return True

    def _stage_support_plan_confirmation(
        self,
        zoning,
        support_id,
        baseline,
        pieces,
    ):
        """Re-stage current Support input and reject a stale editor session."""

        current_item = self._ensure_project_results().support_item_view(zoning)
        if not current_item or current_item.get("type") != "support":
            raise ValueError("正式支撐結果已移除或變更，請重新開啟編輯器。")
        current_solution = current_item.get("result")
        current_editing_service = self._support_plan_editing()
        staged = current_editing_service.stage_edit(current_solution, support_id, pieces)
        if not current_editing_service.semantic_baseline_matches(
            current_solution,
            baseline,
        ):
            raise ValueError("正式支撐結果已變更，請重新開啟編輯器。")
        return current_item, staged

    @staticmethod
    def _discard_manual_plan_editor(editor):
        """Close an editor without touching any committed project state."""

        editor.destroy()

    def _open_support_plan_editor(self, zoning, support_id):
        item = self._ensure_project_results().support_item_view(zoning)
        solution = item.get("result") if isinstance(item, dict) else None
        editing_service = self._support_plan_editing()
        try:
            context = editing_service.edit_context(solution, support_id)
            baseline = editing_service.semantic_baseline(
                solution,
                support_id,
            )
        except ValueError as exc:
            messagebox.showwarning("支撐編輯器", str(exc))
            return
        plan = context.plan
        config = context.config
        options = context.options
        allowed_steel_lengths = list(options.steel_lengths)

        editor = tk.Toplevel(self.root)
        editor.title(f"支撐配置編輯器 - {zoning} / {support_id}")
        editor.transient(self.root)
        configure_responsive_dialog(
            editor,
            self.root,
            preferred_width=780,
            preferred_height=760,
            minimum_width=680,
            minimum_height=520,
        )
        footer_frame = ttk.Frame(editor)
        footer_frame.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
        status_var = tk.StringVar(value="狀態：檢查中...")
        ttk.Label(
            editor,
            text=(
                f"支撐：{support_id}\n"
                f"總長：{config.total_length} mm\n"
                f"目標千斤頂區域：{config.target_jack_regions}"
            ),
            font=("Microsoft JhengHei", 10, "bold"),
            justify="left",
        ).pack(fill="x", padx=10, pady=(10, 4))

        ttk.Label(
            editor,
            textvariable=status_var,
            font=("Microsoft JhengHei", 11, "bold"),
        ).pack(fill="x", padx=10, pady=(0, 6))

        ttk.Label(
            editor,
            text=(
                "雙擊「類型」可選鋼材／調整塊／千斤頂；雙擊「長度」可修改。"
                "鋼材長度必須存在於可用鋼材長度；調整塊使用下拉選單；千斤頂長度固定。"
            ),
            wraplength=680,
        ).pack(fill="x", padx=10, pady=(10, 6))

        table_frame = ttk.Frame(editor)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 6))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)
        columns = ("index", "type", "length")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        tree.heading("index", text="段次")
        tree.heading("type", text="類型")
        tree.heading("length", text="長度(mm)")
        tree.column("index", width=70, anchor="center", stretch=False)
        tree.column("type", width=130, anchor="center")
        tree.column("length", width=130, anchor="center")
        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=y_scroll.set)

        button_frame = ttk.Frame(editor)
        button_frame.pack(fill="x", padx=10, pady=(0, 6))

        summary_text = scrolledtext.ScrolledText(
            editor,
            height=10,
            wrap="word",
            font=("Microsoft JhengHei", 10),
            state="disabled",
        )
        summary_text.pack(fill="both", padx=10, pady=(0, 8))

        editing_entry = {
            "widget": None,
            "row_id": None,
            "column": None,
        }
        input_state = {"valid": True, "committing": False}
        latest_successful = {"staged": None}
        action_buttons = []

        def normalize_kind(value):
            return self._support_kind_key(value)

        def rows():
            data = []
            for child in tree.get_children(""):
                kind = normalize_kind(tree.set(child, "type"))
                raw_length = tree.set(child, "length")
                try:
                    length = int(round(float(raw_length)))
                except ValueError:
                    return None
                if kind not in ("steel", "shim", "jack") or length <= 0:
                    return None
                if kind == "jack":
                    length = options.jack_length
                    tree.set(child, "length", length)
                data.append((kind, length))
            return data

        def refresh_rows(piece_rows):
            tree.delete(*tree.get_children(""))
            for index, (kind, length) in enumerate(piece_rows, start=1):
                tree.insert("", "end", iid=f"piece_{index}", values=(index, self._support_kind_label(kind), length))

        def renumber():
            for index, child in enumerate(tree.get_children(""), start=1):
                tree.set(child, "index", index)

        def show_error(message):
            status_var.set(f"狀態：❌ {message}")
            summary_text.configure(state="normal")
            summary_text.delete("1.0", "end")
            summary_text.insert("1.0", str(message))
            summary_text.configure(state="disabled")

        def evaluate_and_refresh():
            piece_rows = rows()
            if piece_rows is None:
                input_state["valid"] = False
                show_error("類型或長度格式錯誤，請修正表格內容。")
                return False
            try:
                staged = editing_service.stage_edit(
                    solution,
                    support_id,
                    piece_rows,
                )
            except ValueError as exc:
                input_state["valid"] = False
                show_error(exc)
                return False

            input_state["valid"] = True
            latest_successful["staged"] = staged
            new_plan = staged.plan
            input_error = (
                None
                if staged.validation.valid
                else staged.validation.message
            )
            neighbor_checks = list(staged.neighbor_checks)

            valid = bool(getattr(new_plan, "valid", False)) and not getattr(new_plan, "reason", "") and not input_error
            if valid:
                status_var.set("狀態：✅ 合法")
            else:
                reason = input_error or getattr(new_plan, "reason", "") or "不合法"
                status_var.set(f"狀態：❌ {reason}")

            summary_text.configure(state="normal")
            summary_text.delete("1.0", "end")
            summary_text.insert("1.0", self._format_support_plan_breakdown(
                new_plan,
                config,
                neighbor_checks,
                solution=staged.solution,
                analysis=staged.analysis,
                lifecycle=item.get("lifecycle") if not staged.changed or not staged.complete_assessment else None,
            ))
            summary_text.configure(state="disabled")
            return True

        def add_piece(kind, length):
            index = len(tree.get_children("")) + 1
            if kind == "jack":
                length = options.jack_length
            tree.insert("", "end", iid=f"piece_{index}", values=(index, self._support_kind_label(kind), length))
            evaluate_and_refresh()

        def delete_piece():
            selected = tree.selection()
            if not selected:
                return
            tree.delete(selected[0])
            renumber()
            evaluate_and_refresh()

        def move_piece(delta):
            selected = tree.selection()
            if not selected:
                return
            child = selected[0]
            children = list(tree.get_children(""))
            index = children.index(child)
            new_index = index + delta
            if not 0 <= new_index < len(children):
                return
            tree.move(child, "", new_index)
            renumber()
            evaluate_and_refresh()

        default_steel_length = options.default_steel_length
        add_steel_button = ttk.Button(
            button_frame,
            text="新增鋼材",
            command=lambda: add_piece("steel", default_steel_length),
        )
        add_steel_button.pack(side="left", padx=(0, 5))
        add_shim_button = ttk.Button(
            button_frame,
            text="新增調整塊",
            command=lambda: add_piece("shim", options.default_shim_length),
        )
        add_shim_button.pack(side="left", padx=5)
        add_jack_button = ttk.Button(
            button_frame,
            text="新增千斤頂",
            command=lambda: add_piece("jack", options.jack_length),
        )
        add_jack_button.pack(side="left", padx=5)
        delete_button = ttk.Button(
            button_frame,
            text="刪除構件",
            command=delete_piece,
        )
        delete_button.pack(side="left", padx=5)
        move_up_button = ttk.Button(
            button_frame,
            text="上移",
            command=lambda: move_piece(-1),
        )
        move_up_button.pack(side="left", padx=5)
        move_down_button = ttk.Button(
            button_frame,
            text="下移",
            command=lambda: move_piece(1),
        )
        move_down_button.pack(side="left", padx=5)
        action_buttons.extend([
            add_steel_button,
            add_shim_button,
            add_jack_button,
            delete_button,
            move_up_button,
            move_down_button,
        ])

        def finish_edit(row_id, column, widget):
            if not widget.winfo_exists():
                return input_state["valid"]
            value = widget.get().strip()
            if column == "type":
                normalized = normalize_kind(value)
                if normalized not in ("steel", "shim", "jack"):
                    input_state["valid"] = False
                    messagebox.showerror("輸入錯誤", "類型必須是鋼材、調整塊或千斤頂。", parent=editor)
                    return False
                tree.set(row_id, "type", self._support_kind_label(normalized))
                if normalized == "jack":
                    tree.set(row_id, "length", options.jack_length)
                elif normalized == "shim":
                    current_length = self._to_number(tree.set(row_id, "length"))
                    if current_length not in options.shim_lengths:
                        tree.set(row_id, "length", options.shim_lengths[0])
            elif column == "length":
                kind = normalize_kind(tree.set(row_id, "type"))
                if kind == "jack":
                    tree.set(row_id, "length", options.jack_length)
                try:
                    length = int(round(float(value)))
                except ValueError:
                    input_state["valid"] = False
                    messagebox.showerror("輸入錯誤", "長度(mm) 必須是數字。", parent=editor)
                    return False
                if length <= 0:
                    input_state["valid"] = False
                    messagebox.showerror("輸入錯誤", "長度(mm) 必須大於 0。", parent=editor)
                    return False
                if kind == "steel" and length not in allowed_steel_lengths:
                    input_state["valid"] = False
                    messagebox.showerror(
                        "輸入錯誤",
                        f"鋼材長度必須存在於可用鋼材長度：{allowed_steel_lengths}",
                        parent=editor,
                    )
                    return False
                if kind == "shim" and length not in options.shim_lengths:
                    input_state["valid"] = False
                    messagebox.showerror(
                        "輸入錯誤",
                        f"調整塊長度必須存在於可用調整塊長度：{list(options.shim_lengths)}",
                        parent=editor,
                    )
                    return False
                tree.set(row_id, "length", length)
            widget.destroy()
            editing_entry.update({
                "widget": None,
                "row_id": None,
                "column": None,
            })
            return evaluate_and_refresh()

        def finish_active_edit():
            widget = editing_entry["widget"]
            if widget is None or not widget.winfo_exists():
                return input_state["valid"]
            return finish_edit(
                editing_entry["row_id"],
                editing_entry["column"],
                widget,
            )

        def start_edit(event):
            if tree.identify_region(event.x, event.y) != "cell":
                return
            row_id = tree.identify_row(event.y)
            column_id = tree.identify_column(event.x)
            column = self._tree_column_key(tree, column_id)
            if not row_id or column not in ("type", "length"):
                return
            if column == "length" and normalize_kind(tree.set(row_id, "type")) == "jack":
                messagebox.showinfo("千斤頂長度固定", f"千斤頂長度固定為 {options.jack_length} mm，不可修改。", parent=editor)
                return
            bbox = tree.bbox(row_id, column_id)
            if not bbox:
                return
            if editing_entry["widget"] is not None and editing_entry["widget"].winfo_exists():
                if not finish_active_edit():
                    return
            x, y, width, height = bbox
            if column == "type":
                widget = ttk.Combobox(tree, values=("鋼材", "調整塊", "千斤頂"), state="readonly")
                widget.set(tree.set(row_id, column))
            elif normalize_kind(tree.set(row_id, "type")) == "shim":
                widget = ttk.Combobox(tree, values=[str(value) for value in options.shim_lengths], state="readonly")
                widget.set(tree.set(row_id, column))
            else:
                widget = tk.Entry(tree)
                widget.insert(0, tree.set(row_id, column))
            widget.place(x=x, y=y, width=width, height=height)
            widget.focus_set()
            widget.bind("<Return>", lambda _event: finish_edit(row_id, column, widget))
            widget.bind("<FocusOut>", lambda _event: finish_edit(row_id, column, widget))
            if isinstance(widget, ttk.Combobox):
                widget.bind("<<ComboboxSelected>>", lambda _event: finish_edit(row_id, column, widget))
            editing_entry.update({
                "widget": widget,
                "row_id": row_id,
                "column": column,
            })

        def discard():
            self._discard_manual_plan_editor(editor)

        def confirm():
            if input_state["committing"]:
                return
            if not finish_active_edit():
                return
            piece_rows = rows()
            if piece_rows is None:
                input_state["valid"] = False
                show_error("類型或長度格式錯誤，請修正表格內容。")
                return
            try:
                current_item, staged = self._stage_support_plan_confirmation(
                    zoning,
                    support_id,
                    baseline,
                    piece_rows,
                )
            except ValueError as exc:
                show_error(exc)
                messagebox.showwarning("無法確認支撐修改", str(exc), parent=editor)
                return
            if not staged.changed:
                editor.destroy()
                return

            input_state["committing"] = True
            for button in action_buttons:
                button.configure(state="disabled")
            try:
                self._adopt_support_plan_edit(
                    current_item,
                    staged,
                    zoning,
                    support_id,
                )
            except Exception as exc:
                if current_item.get("result") is staged.solution:
                    editor.destroy()
                    messagebox.showerror(
                        "結果已提交但畫面更新失敗",
                        str(exc),
                        parent=self.root,
                    )
                else:
                    input_state["committing"] = False
                    for button in action_buttons:
                        button.configure(state="normal")
                    show_error(exc)
                return
            editor.destroy()

        tree.bind("<Double-1>", start_edit)
        refresh_rows(self._support_plan_piece_rows(plan))
        evaluate_and_refresh()

        cancel_button = ttk.Button(
            footer_frame,
            text="取消",
            command=discard,
        )
        cancel_button.pack(side="right")
        confirm_button = ttk.Button(
            footer_frame,
            text="確認",
            command=confirm,
        )
        confirm_button.pack(side="right", padx=(0, 8))
        action_buttons.extend([confirm_button, cancel_button])
        editor.protocol("WM_DELETE_WINDOW", discard)

    def _open_waler_plan_editor(self, result_id):
        item = self.result_items.get(result_id)
        if not item or item.get("type") != "waler":
            return

        result = item.get("result") or {}
        plan = result.get("selected_plan") or {}
        editing_service = WalerPlanEditing(self._ensure_project_data(), project_results=self._ensure_project_results())
        try:
            baseline = editing_service.semantic_baseline(result_id, result)
        except (TypeError, ValueError) as exc:
            messagebox.showwarning("圍令方案編輯", str(exc), parent=self.root)
            return
        waler_id = str(result.get("waler_id", "")).strip()
        option_index = result.get("option_index")
        option_label = (
            f"方案{option_index}"
            if option_index is not None
            else str(result_id).replace(f"{waler_id}-", "")
        )
        ratio_targets = result.get("ratio_targets") or plan.get("ratio_targets")
        material_spec = str(result.get("material_spec", "") or "").strip()
        allowed_steel_lengths = InventoryLookup(
            self._ensure_project_data().inventory
        ).purchasable_lengths(material_spec, "圍令")
        if not list(plan.get("segments", []) or []):
            messagebox.showwarning(
                "圍令方案編輯",
                "選取的圍令方案沒有可編輯的鋼材分段資料。",
                parent=self.root,
            )
            return

        editor = tk.Toplevel(self.root)
        pair_link = (result.get("shared_layout_candidate") if any(
            str(row.get("WalerID", "")).strip() == waler_id and row.get("SharedLayoutGroup")
            for row in self.walers) else None)
        editor.title((f"雙圍令共同編輯 - {'／'.join(pair_link['member_ids'])} / {option_label}"
                      if pair_link else f"圍令方案編輯 - {waler_id} / {option_label}"))
        editor.transient(self.root)
        configure_responsive_dialog(
            editor,
            self.root,
            preferred_width=720,
            preferred_height=720,
            minimum_width=620,
            minimum_height=500,
        )
        footer_frame = ttk.Frame(editor)
        footer_frame.pack(side="bottom", fill="x", padx=10, pady=(0, 10))
        ttk.Label(
            editor,
            text=(
                "雙擊「料長(mm)」可更換鋼材；也可新增、刪除、上移或下移。"
                "每次修改都會在編輯器內檢查接頭禁止區、完成長度與庫存並重新計分；"
                "按下確認後才會更新正式結果與預覽。"
            ),
            wraplength=660,
        ).pack(fill="x", padx=10, pady=(10, 6))

        status_var = tk.StringVar(value="方案狀態：檢查中")
        status_label = ttk.Label(
            editor,
            textvariable=status_var,
            font=("Microsoft JhengHei", 11, "bold"),
        )
        status_label.pack(fill="x", padx=10, pady=(0, 8))

        table_frame = ttk.Frame(editor)
        table_frame.pack(fill="both", expand=True, padx=10, pady=(0, 8))
        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        columns = ("segment_index", "length")
        tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        tree.heading("segment_index", text="段次")
        tree.heading("length", text="料長(mm)")
        tree.column("segment_index", width=80, minwidth=60, anchor="center", stretch=False)
        tree.column("length", width=160, minwidth=100, anchor="center")
        tree.grid(row=0, column=0, sticky="nsew")
        y_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
        y_scroll.grid(row=0, column=1, sticky="ns")
        tree.configure(yscrollcommand=y_scroll.set)

        button_frame = ttk.Frame(editor)
        button_frame.pack(fill="x", padx=10, pady=(0, 6))

        summary_text = scrolledtext.ScrolledText(
            editor,
            height=10,
            wrap="word",
            font=("Microsoft JhengHei", 10),
            state="disabled",
        )
        summary_text.pack(fill="both", padx=10, pady=(0, 8))

        editing_entry = {"widget": None, "row_id": None}
        input_state = {"valid": True, "committing": False}
        latest_successful = {"staged": None}
        action_buttons = []

        def current_segments():
            values = []
            for child_id in tree.get_children(""):
                raw_value = tree.set(child_id, "length")
                try:
                    value = int(round(float(raw_value)))
                except ValueError:
                    return None
                if value <= 0:
                    return None
                values.append(value)
            return values

        def refresh_table(segments):
            tree.delete(*tree.get_children(""))
            for index, length in enumerate(segments, start=1):
                tree.insert("", "end", values=(index, length))

        def renumber():
            for index, child_id in enumerate(tree.get_children(""), start=1):
                tree.set(child_id, "segment_index", index)

        def update_summary(latest_result, latest_plan):
            legality = latest_plan.get("legality") or {}
            if legality.get("summary"):
                status_summary = legality["summary"]
                is_valid = bool(legality.get("valid"))
            else:
                is_valid = bool(latest_plan.get("valid", False))
                status_summary = "✅ 合法" if is_valid else "❌ 不合法"
            status_var.set(f"方案狀態：{status_summary}")
            status_label.configure(
                foreground="#2e7d32" if is_valid else "#c62828"
            )
            steel_length = sum(latest_plan.get("segments", []) or [])
            assembled_length = (
                steel_length
                + int(latest_plan.get("tail_adjustment", 0) or 0)
                + int(latest_plan.get("gap", 0) or 0)
            )
            required_length = latest_result.get(
                "required_length",
                latest_plan.get("required_length", "無資料"),
            )
            modified_text = " [已修改]" if latest_result.get("manual_modified") else ""
            lines = [
                f"{waler_id}-{option_label}{modified_text}",
                f"方案狀態：{status_summary}",
                (
                    f"鋼材總長：{self._format_result_value(steel_length)} mm；"
                    f"完成長度：{self._format_result_value(assembled_length)} mm；"
                    f"圍令需求長度：{self._format_result_value(required_length)} mm"
                ),
                "",
                self._format_waler_score_breakdown(
                    latest_plan,
                    option_index=option_index,
                    ratio_targets=ratio_targets,
                    segment_counts=latest_plan.get("segment_counts"),
                ),
            ]
            errors = list(latest_plan.get("errors", []) or [])
            if latest_plan.get("paired_gaps"):
                lines.extend(["", "共同排列／各支 Gap：" + "；".join(
                    f"{identifier}：{self._format_result_value(gap)} mm"
                    for identifier, gap in latest_plan["paired_gaps"])])
            legality_details = list(legality.get("details", []) or [])
            if legality_details:
                lines.extend(["", "合法性檢查：", *legality_details])
            legality_warnings = list(legality.get("warnings", []) or [])
            if legality_warnings:
                lines.extend(["", "庫存檢查：", *[f"- {warning}" for warning in legality_warnings]])
            if errors:
                lines.extend(["", "提醒：", *[f"- {error}" for error in errors]])
            summary_text.configure(state="normal")
            summary_text.delete("1.0", "end")
            summary_text.insert("1.0", "\n".join(lines))
            summary_text.configure(state="disabled")

        def show_error(message):
            status_var.set(f"方案狀態：❌ {message}")
            status_label.configure(foreground="#c62828")
            summary_text.configure(state="normal")
            summary_text.delete("1.0", "end")
            summary_text.insert("1.0", str(message))
            summary_text.configure(state="disabled")

        def stage_segments(segments):
            try:
                staged = editing_service.stage_edit(result, segments, result_id=result_id)
            except ValueError as exc:
                input_state["valid"] = False
                show_error(exc)
                return False
            input_state["valid"] = True
            latest_successful["staged"] = staged
            update_summary(staged.result, staged.plan)
            return True

        def apply_tree_segments():
            segments = current_segments()
            if segments is None:
                input_state["valid"] = False
                show_error("料長格式錯誤，請修正表格內容。")
                return False
            return stage_segments(segments)

        def add_segment():
            try:
                length = int(selected_length_var.get())
            except (TypeError, ValueError):
                messagebox.showwarning(
                    "新增鋼材",
                    "目前沒有可新增的圍令庫存料長。",
                    parent=editor,
                )
                return
            child_id = tree.insert(
                "",
                "end",
                values=(len(tree.get_children("")) + 1, length),
            )
            tree.selection_set(child_id)
            tree.focus(child_id)
            apply_tree_segments()

        def delete_segment():
            selected = tree.selection()
            if not selected:
                return
            children = list(tree.get_children(""))
            index = children.index(selected[0])
            tree.delete(selected[0])
            renumber()
            remaining = list(tree.get_children(""))
            if remaining:
                next_id = remaining[min(index, len(remaining) - 1)]
                tree.selection_set(next_id)
                tree.focus(next_id)
            apply_tree_segments()

        def move_segment(delta):
            selected = tree.selection()
            if not selected:
                return
            child_id = selected[0]
            children = list(tree.get_children(""))
            index = children.index(child_id)
            new_index = index + delta
            if not 0 <= new_index < len(children):
                return
            tree.move(child_id, "", new_index)
            renumber()
            tree.selection_set(child_id)
            tree.focus(child_id)
            apply_tree_segments()

        selected_length_var = tk.StringVar(
            value=str(allowed_steel_lengths[0]) if allowed_steel_lengths else ""
        )
        ttk.Label(button_frame, text="新增料長：").pack(side="left")
        length_selector = ttk.Combobox(
            button_frame,
            textvariable=selected_length_var,
            values=[str(length) for length in allowed_steel_lengths],
            state="readonly" if allowed_steel_lengths else "disabled",
            width=10,
        )
        length_selector.pack(side="left", padx=(0, 5))
        add_button = ttk.Button(
            button_frame,
            text="新增鋼材",
            command=add_segment,
            state="normal" if allowed_steel_lengths else "disabled",
        )
        add_button.pack(side="left", padx=(0, 5))
        delete_button = ttk.Button(
            button_frame,
            text="刪除鋼材",
            command=delete_segment,
        )
        delete_button.pack(side="left", padx=5)
        move_up_button = ttk.Button(
            button_frame,
            text="上移",
            command=lambda: move_segment(-1),
        )
        move_up_button.pack(side="left", padx=5)
        move_down_button = ttk.Button(
            button_frame,
            text="下移",
            command=lambda: move_segment(1),
        )
        move_down_button.pack(side="left", padx=5)
        action_buttons.extend([
            add_button,
            delete_button,
            move_up_button,
            move_down_button,
        ])

        def finish_edit(row_id, widget):
            if not widget.winfo_exists():
                return input_state["valid"]
            new_value = widget.get().strip()
            try:
                parsed = int(round(float(new_value)))
            except ValueError:
                input_state["valid"] = False
                messagebox.showerror("輸入錯誤", "料長(mm) 必須是大於 0 的數字", parent=editor)
                return False
            if parsed <= 0:
                input_state["valid"] = False
                messagebox.showerror("輸入錯誤", "料長(mm) 必須大於 0", parent=editor)
                return False
            if parsed not in allowed_steel_lengths:
                input_state["valid"] = False
                messagebox.showerror(
                    "輸入錯誤",
                    f"鋼材料長必須存在於可用庫存料長：{allowed_steel_lengths}",
                    parent=editor,
                )
                return False
            tree.set(row_id, "length", parsed)
            widget.destroy()
            editing_entry.update({"widget": None, "row_id": None})
            return apply_tree_segments()

        def finish_active_edit():
            widget = editing_entry["widget"]
            if widget is None or not widget.winfo_exists():
                return input_state["valid"]
            return finish_edit(editing_entry["row_id"], widget)

        def start_edit(event):
            if tree.identify_region(event.x, event.y) != "cell":
                return
            row_id = tree.identify_row(event.y)
            column_id = tree.identify_column(event.x)
            if not row_id or column_id != "#2":
                return
            bbox = tree.bbox(row_id, column_id)
            if not bbox:
                return
            if editing_entry["widget"] is not None and editing_entry["widget"].winfo_exists():
                if not finish_active_edit():
                    return
            x, y, width, height = bbox
            widget = ttk.Combobox(
                tree,
                values=[str(length) for length in allowed_steel_lengths],
                state="readonly",
            )
            widget.set(tree.set(row_id, "length"))
            widget.place(x=x, y=y, width=width, height=height)
            widget.focus_set()
            widget.bind("<Return>", lambda _event: finish_edit(row_id, widget))
            widget.bind("<FocusOut>", lambda _event: finish_edit(row_id, widget))
            widget.bind(
                "<<ComboboxSelected>>",
                lambda _event: finish_edit(row_id, widget),
            )
            editing_entry.update({"widget": widget, "row_id": row_id})

        def discard():
            self._discard_manual_plan_editor(editor)

        def confirm():
            if input_state["committing"]:
                return
            if not finish_active_edit():
                return
            segments = current_segments()
            if segments is None:
                input_state["valid"] = False
                show_error("料長格式錯誤，請修正表格內容。")
                return
            try:
                current_item, staged = self._stage_waler_plan_confirmation(
                    result_id,
                    baseline,
                    segments,
                )
            except ValueError as exc:
                show_error(exc)
                messagebox.showwarning("無法確認圍令修改", str(exc), parent=editor)
                return
            if not staged.changed:
                editor.destroy()
                return

            input_state["committing"] = True
            for button in action_buttons:
                button.configure(state="disabled")
            try:
                self._adopt_waler_plan_edit(
                    current_item,
                    staged,
                    result_id,
                )
            except Exception as exc:
                if current_item.get("result") is staged.result:
                    editor.destroy()
                    messagebox.showerror(
                        "結果已提交但畫面更新失敗",
                        str(exc),
                        parent=self.root,
                    )
                else:
                    input_state["committing"] = False
                    for button in action_buttons:
                        button.configure(state="normal")
                    show_error(exc)
                return
            editor.destroy()

        tree.bind("<Double-1>", start_edit)
        refresh_table(plan.get("segments", []) or [])
        stage_segments(plan.get("segments", []) or [])

        cancel_button = ttk.Button(
            footer_frame,
            text="取消",
            command=discard,
        )
        cancel_button.pack(side="right")
        confirm_button = ttk.Button(
            footer_frame,
            text="確認",
            command=confirm,
        )
        confirm_button.pack(side="right", padx=(0, 8))
        action_buttons.extend([confirm_button, cancel_button])
        editor.protocol("WM_DELETE_WINDOW", discard)

    @staticmethod
    def _result_group_iid(result_type, group_id):
        return f"__result_group__:{result_type}:{group_id}"

    @staticmethod
    def _is_result_group_iid(item_id):
        return str(item_id).startswith("__result_group__:")

    @staticmethod
    def _support_plan_iid(zoning, support_id):
        return f"__support_plan__:{zoning}:{support_id}"

    @staticmethod
    def _is_support_plan_iid(item_id):
        return str(item_id).startswith("__support_plan__:")

    @staticmethod
    def _parse_support_plan_iid(item_id):
        parts = str(item_id).split(":", 2)
        if len(parts) != 3:
            return "", ""
        return parts[1], parts[2]

    def _get_result_tree_info(self, result_id, item):
        result_type = item.get("type", "")
        result = item.get("result")

        if result_type == "waler":
            waler_id = ProjectResultModel.waler_result_identity(
                result_id,
                item,
            )
            option_index = None
            if isinstance(result, dict):
                option_index = result.get("option_index")
            if option_index is None:
                child_label = str(result_id).replace(f"{waler_id}-", "")
            elif isinstance(result, dict) and result.get("global_selected"):
                child_label = f"全域方案{option_index}"
            elif (
                isinstance(result, dict)
                and result.get("result_series") == "single"
            ):
                child_label = f"單支方案{option_index}"
            else:
                child_label = f"方案{option_index}"
            if isinstance(result, dict) and result.get("manual_modified"):
                plan = result.get("selected_plan") or {}
                legality = plan.get("legality") or {}
                is_valid = legality.get("valid", plan.get("valid", False))
                child_label += f" [已修改] {'✅' if is_valid else '❌'}"
            if item.get("lifecycle", {}).get("optimization_assessment") == "invalidated":
                child_label += " [整體判定失效]"
            try:
                option_sort = int(option_index)
            except (TypeError, ValueError):
                option_sort = 9999
            series_sort = (
                0
                if isinstance(result, dict) and result.get("global_selected")
                else 1
            )
            return {
                "group_iid": self._result_group_iid("waler", waler_id),
                "group_id": waler_id,
                "group_label": waler_id,
                "child_label": child_label,
                "type_label": "圍令",
                "sort_key": (
                    0,
                    waler_id,
                    series_sort,
                    option_sort,
                    str(result_id),
                ),
            }

        group_id = str(result_id).split("-方案", 1)[0]
        child_label = str(result_id).replace(f"{group_id}-", "")
        if child_label == str(result_id):
            child_label = "配置"
        return {
            "group_iid": self._result_group_iid(result_type or "support", group_id),
            "group_id": group_id,
            "group_label": (item.get("lifecycle", {}).get("scope_key") or "未分區的保留成果")
                           if "lifecycle" in item else group_id,
            "child_label": child_label,
            "type_label": "支撐" if result_type == "support" else str(result_type),
            "sort_key": (
                {"waler": 0, "support": 1}.get(result_type, 2),
                group_id,
                str(result_id),
            ),
        }

    def _get_result_group_entries(self, group_iid):
        grouped_entries = []
        for result_id, item in self.result_items.items():
            info = self._get_result_tree_info(result_id, item)
            if info["group_iid"] == group_iid:
                grouped_entries.append((result_id, item, info))
        grouped_entries.sort(key=lambda entry: entry[2]["sort_key"])
        return grouped_entries

    @staticmethod
    def _result_group_visible_mark(items):
        if not items:
            return "☐"
        visible_count = sum(1 for item in items if item.get("visible", True))
        if visible_count == len(items):
            return "☑"
        if visible_count == 0:
            return "☐"
        return "▣"

    @staticmethod
    def _result_item_visible_mark(item):
        return "☑" if item.get("visible", True) else "☐"

    @staticmethod
    def _support_plan_ids(item):
        result = item.get("result") if isinstance(item, dict) else None
        return [
            str(getattr(plan, "support_id", "") or "").strip()
            for plan in list(getattr(result, "plans", []) or [])
            if str(getattr(plan, "support_id", "") or "").strip()
        ]

    def _support_plan_visible(self, item, support_id):
        return ProjectResultModel.support_plan_visible(item, support_id)

    def _support_group_visible_mark(self, group_items):
        visible_states = []
        for item in group_items:
            for support_id in self._support_plan_ids(item):
                visible_states.append(self._support_plan_visible(item, support_id))
        if not visible_states:
            return "☐"
        if all(visible_states):
            return "☑"
        if not any(visible_states):
            return "☐"
        return "▣"

    def _select_history_plan(self, plan_id):
        self._ensure_mutation_allowed()
        staged = copy.deepcopy(self._ensure_project_results())
        record = staged.enable_history().plan_records[plan_id]
        selected = staged.selected_plan_ids.get(record.member)
        try:
            changed = staged.select_plan(*record.member, None if selected == plan_id else plan_id,
                                         project_data=self._ensure_project_data())
        except ValueError as exc:
            self.show_result(str(exc))
            return
        if not changed:
            return
        outcome = self._stage_result_model_outcome(staged)
        self._ensure_mutation_allowed()
        self._commit_runtime_outcome(outcome)
        self._project_after_commit(lambda: (self._refresh_results_tree(), self.update_preview(preserve_view=True)))

    def _select_history_batch(self, batch_id):
        self._ensure_mutation_allowed()
        staged = copy.deepcopy(self._ensure_project_results())
        try:
            changed = staged.select_batch(batch_id, project_data=self._ensure_project_data())
        except ValueError as exc:
            self.show_result(str(exc))
            return
        if not changed:
            return
        outcome = self._stage_result_model_outcome(staged)
        self._ensure_mutation_allowed()
        self._commit_runtime_outcome(outcome)
        self._project_after_commit(lambda: (self._refresh_results_tree(), self.update_preview(preserve_view=True)))

    def _toggle_result_group_visibility(self, group_iid):
        self._ensure_mutation_allowed()
        grouped_entries = self._get_result_group_entries(group_iid)
        if not grouped_entries:
            return

        if all(item.get("type") == "support" for _result_id, item, _info in grouped_entries):
            all_support_ids = [
                (item, support_id)
                for _result_id, item, _info in grouped_entries
                for support_id in self._support_plan_ids(item)
            ]
            make_visible = not all(
                self._support_plan_visible(item, support_id)
                for item, support_id in all_support_ids
            )
            for item, support_id in all_support_ids:
                item.setdefault("support_visibility", {})[support_id] = make_visible
            for _result_id, item, _info in grouped_entries:
                item["visible"] = make_visible
            self._mark_project_dirty("結果顯示狀態已變更")
            self._refresh_results_tree(selected_id=group_iid)
            self.update_preview(preserve_view=True)
            return

        make_visible = not all(item.get("visible", True) for _result_id, item, _info in grouped_entries)
        for _result_id, item, _info in grouped_entries:
            item["visible"] = make_visible

        self._mark_project_dirty("結果顯示狀態已變更")
        self._refresh_results_tree(selected_id=group_iid)
        self.update_preview(preserve_view=True)

    def _toggle_result_visibility(self, result_id):
        self._ensure_mutation_allowed()
        model = self._ensure_project_results()
        if model._history is not None and result_id in model.plan_records:
            return self._select_history_plan(result_id)
        item = self.result_items.get(result_id)
        if item is None:
            return

        item["visible"] = not item.get("visible", True)
        self._mark_project_dirty("結果顯示狀態已變更")
        self._refresh_results_tree(selected_id=result_id)
        self.update_preview(preserve_view=True)

    def _toggle_support_plan_visibility(self, zoning, support_id):
        self._ensure_mutation_allowed()
        model = self._ensure_project_results()
        if model._history is not None:
            record = next((record for record in model.plan_records.values()
                           if record.batch_id == zoning and record.member == ("support", str(support_id))), None)
            return self._select_history_plan(record.plan_id) if record else None
        item = self.result_items.get(zoning)
        if not item or item.get("type") != "support":
            return
        visibility = item.setdefault("support_visibility", {})
        support_id = str(support_id)
        visibility[support_id] = not self._support_plan_visible(item, support_id)
        item["visible"] = any(
            self._support_plan_visible(item, plan_id)
            for plan_id in self._support_plan_ids(item)
        )
        self._mark_project_dirty("結果顯示狀態已變更")
        self._refresh_results_tree(selected_id=self._support_plan_iid(zoning, support_id))
        parent_id = self.results_tree.parent(self._support_plan_iid(zoning, support_id)) if self.results_tree.exists(self._support_plan_iid(zoning, support_id)) else ""
        if parent_id:
            self.results_tree.item(parent_id, open=True)
        self.update_preview(preserve_view=True)

    _format_result_value = staticmethod(format_result_value)
    _format_result_list = staticmethod(format_result_list)
    _format_waler_score_breakdown = staticmethod(
        format_waler_score_breakdown
    )

    def _recalculate_waler_plan(
        self,
        base_plan,
        segments,
        ratio_targets=None,
        *,
        waler_id=None,
        result_context=None,
    ):
        return WalerPlanEditing(self._ensure_project_data()).recalculate(
            base_plan,
            segments,
            ratio_targets,
            waler_id=waler_id,
            result_context=result_context,
        )

    def _stage_waler_plan_confirmation(
        self,
        result_id,
        baseline,
        segments,
    ):
        """Re-stage current Waler input and reject a stale editor session."""

        current_item = self.result_items.get(result_id)
        if not current_item or current_item.get("type") != "waler":
            raise ValueError("正式圍令結果已移除或變更，請重新開啟編輯器。")
        current_result = current_item.get("result")
        current_editing_service = WalerPlanEditing(
            self._ensure_project_data(), project_results=self._ensure_project_results()
        )
        staged = current_editing_service.stage_edit(current_result, segments, result_id=result_id)
        if not current_editing_service.semantic_baseline_matches(
            result_id,
            current_result,
            baseline,
        ):
            raise ValueError("正式圍令結果已變更，請重新開啟編輯器。")
        return current_item, staged

    def _adopt_waler_plan_edit(
        self,
        item,
        staged,
        result_id,
        *,
        refresh=True,
    ):
        """Commit one changed Waler edit and optionally refresh formal views."""

        self._ensure_mutation_allowed()
        if not staged.changed:
            return False
        from bracing_optimizer.application.manual_result_history import stage_waler_history_edit
        prepared = stage_waler_history_edit(self._ensure_project_data(), self._ensure_project_results(), result_id, staged)
        if not prepared.changed:
            return False
        result_id = prepared.view_key
        self._commit_manual_result_outcome(self._stage_result_model_outcome(prepared.project_results))
        if not refresh:
            return True

        def refresh_projection():
            self._refresh_results_tree(selected_id=result_id)
            parent_id = (
                self.results_tree.parent(result_id)
                if self.results_tree.exists(result_id)
                else ""
            )
            if parent_id:
                self.results_tree.item(parent_id, open=True)
            self.update_preview(preserve_view=True)

        self._project_after_commit(refresh_projection)
        return True

    def _apply_waler_plan_segments(self, result_id, segments):
        item = self.result_items.get(result_id)
        if not item or item.get("type") != "waler":
            raise ValueError("找不到要修改的圍令方案")
        result = item.get("result")
        if not isinstance(result, dict):
            raise ValueError("圍令方案資料格式不正確")

        staged = WalerPlanEditing(
            self._ensure_project_data(), project_results=self._ensure_project_results()
        ).stage_edit(result, segments, result_id=result_id)
        self._adopt_waler_plan_edit(
            item,
            staged,
            result_id,
            refresh=False,
        )
        return staged.plan

    def _get_waler_required_length(self, waler_id, result=None):
        return WalerPlanEditing(self._ensure_project_data()).required_length(
            waler_id,
            result,
        )

    def _validate_waler_plan(
        self,
        *,
        waler_id,
        segments,
        joints,
        result=None,
    ):
        return WalerPlanEditing(self._ensure_project_data()).validate(
            waler_id=waler_id,
            segments=segments,
            joints=joints,
            result=result,
        )

    @staticmethod
    def _format_support_global_analysis_lines(solution, *, lifecycle=None):
        if solution is None:
            return ["無支撐成果"]
        if lifecycle and lifecycle.get("engineering_assessment") == "invalidated":
            if not lifecycle.get("evaluated_member_ids"):
                return ["", "完整分區工程檢核不適用；尚無完整分區評估。"]
            return ["", "原分區整體工程檢核與最佳化判定不再適用；逐支布局保留。",
                    "原評估涵蓋構件：" + "、".join(lifecycle.get("evaluated_member_ids", ())),
                    "修改前歷史總分：" + str(getattr(solution, "total_score", "無資料")),
                    "修改前歷史最小 Jack 間距：" + str(getattr(solution, "min_jack_distance", "無資料"))]
        analysis = SupportPlanEditing.global_analysis(solution)
        counts = analysis.counts
        ratios = analysis.ratios
        targets = analysis.targets
        total = analysis.classified_total
        deviation = analysis.ratio_deviation
        weight = analysis.material_ratio_weight
        penalty = analysis.material_ratio_penalty

        def percent(value):
            return f"{float(value):.2%}"

        min_distance = analysis.min_jack_distance
        min_distance_text = (
            SupportInputApp._format_result_value(min_distance)
            if min_distance is not None
            else "不適用"
        )
        comparison_view = support_comparison_view("", solution)
        saved_projected = comparison_view.semantics is SupportComparisonSemantics.PROJECTED_SPACING_V1
        status_text = {
            "unassessed": "未重算",
            "historical_common_regions": "歷史共同區域判定；新投影間距規則未重算",
            "saved_assessment_inconsistent": "保存評估證據不足或矛盾",
            "no_neighbor": "不適用（無相鄰支撐）",
            "no_actual_jack_pairs": "不適用（無實際 Jack 配對）",
            "applicable_comparisons": "合法" if analysis.jack_distance_ok else "不合法",
        }[analysis.spacing_status]
        lines = [
            "",
            f"比較來源：{comparison_view.label if comparison_view is not None else '無支撐成果'}",
            "材料比例",
            "類別　實際比例　　　　　　目標比例",
        ]
        if lifecycle and lifecycle.get("optimization_assessment") == "invalidated":
            lines.insert(1, "原整體最佳化判定已失效；工程檢核與逐支布局保留。")
        if not saved_projected:
            lines.insert(2, "新投影間距規則未重算；以下距離為歷史保存值。")
        for key, label in (("short", "短料"), ("mid", "中料"), ("long", "長料")):
            lines.append(
                f"{label}　{percent(ratios.get(key, 0.0))}"
                f"（{int(counts.get(key, 0) or 0)}支/{total}支）　"
                f"{percent(targets.get(key, 0.0))}"
            )
        lines.extend([
            "",
            "比例偏差：",
            f"|{percent(ratios.get('short', 0.0))} - {percent(targets.get('short', 0.0))}|",
            f"+ |{percent(ratios.get('mid', 0.0))} - {percent(targets.get('mid', 0.0))}|",
            f"+ |{percent(ratios.get('long', 0.0))} - {percent(targets.get('long', 0.0))}|",
            f"= {deviation:.4f}",
            "",
            "材料比例懲罰：",
            f"{deviation:.4f} × {weight:.0f} = {penalty:.2f}",
            "",
            "群組評分",
            f"Jack Region 懲罰：{SupportInputApp._format_result_value(analysis.jack_region_penalty, decimals=2)}",
            f"材料比例懲罰：{SupportInputApp._format_result_value(penalty, decimals=2)}",
            f"群組懲罰合計：{SupportInputApp._format_result_value(analysis.jack_region_penalty + penalty, decimals=2)}",
            "",
            "Jack 投影間距檢查（已保存判定）：" if saved_projected else "Jack 距離檢查（歷史保存值）：",
            f"最小相鄰 Jack 距離：{min_distance_text + ' mm' if min_distance is not None else min_distance_text}",
            f"規定最小距離：{SupportInputApp._format_result_value(analysis.minimum_jack_distance)} mm",
            f"狀態：{status_text}",
            f"Material Ratio Weight：{weight:.0f}",
        ])
        return lines

    @staticmethod
    def _solver_diagnostic_summary_lines(value):
        diagnostics = ProjectResultModel.solver_diagnostic_view(value)
        if diagnostics is None:
            return ["搜尋狀態：舊版結果，無診斷資料"]
        lines = [
            f"搜尋狀態：{'已找到合法方案' if diagnostics.legal_solution_found else '未找到合法方案'}"
        ]
        if diagnostics.search_was_escalated:
            lines.append("搜尋調整：系統已自動增加計算強度")
        if diagnostics.result_is_stable:
            lines.append("搜尋穩定度：已穩定")
        elif diagnostics.search_limit_reached:
            lines.append("搜尋穩定度：已達搜尋上限，尚未完全穩定")
        else:
            lines.append("搜尋穩定度：未確認")
        if diagnostics.main_issue_message:
            lines.append(f"主要限制：{diagnostics.main_issue_message}")
        if diagnostics.affected_component_ids:
            component_labels = []
            for component_id in diagnostics.affected_component_ids:
                if component_id in diagnostics.component_candidate_counts:
                    component_labels.append(
                        f"{component_id}（合法候選 "
                        f"{diagnostics.component_candidate_counts[component_id]}）"
                    )
                else:
                    component_labels.append(component_id)
            lines.append("需要檢查：" + "、".join(component_labels))
        return lines

    @classmethod
    def _format_result_details(cls, result_id, item):
        result = item.get("result")
        from bracing_optimizer.application.result_lifecycle import assessment_view
        assessment = assessment_view(item)
        if item.get("type") == "waler":
            plan = (result.get("selected_plan") or {}) if isinstance(result, dict) else {}
            option_index = result.get("option_index") if isinstance(result, dict) else None
            ratio_targets = result.get("ratio_targets") if isinstance(result, dict) else None
            segment_counts = plan.get("segment_counts") if isinstance(plan, dict) else None
            lines = [
                f"圍令：{result.get('waler_id', result_id) if isinstance(result, dict) else result_id}",
            ]
            if assessment.label:
                lines.append(assessment.label)
            lines.extend(cls._solver_diagnostic_summary_lines(
                result.get("search_diagnostics") if isinstance(result, dict) else None
            ))
            if isinstance(result, dict) and result.get("manual_modified"):
                lines.append("[已修改]")
                legality = plan.get("legality") or {}
                lines.append(f"方案狀態：{legality.get('summary', '未檢查')}")
                legality_details = list(legality.get("details", []) or [])
                if legality_details:
                    lines.extend(["合法性檢查：", *legality_details])
                legality_warnings = list(legality.get("warnings", []) or [])
                if legality_warnings:
                    lines.extend(["庫存檢查：", *[f"- {warning}" for warning in legality_warnings]])
            lines.extend([
                "",
                cls._format_waler_score_breakdown(
                    plan,
                    option_index=option_index,
                    ratio_targets=ratio_targets,
                    segment_counts=segment_counts,
                ),
                "",
                f"接頭位置 (mm)：{cls._format_result_list(plan.get('joints', []))}",
            ])
            return "\n".join(lines)

        plans = list(getattr(result, "plans", []) or [])
        lines = [
            f"分區：{result_id}",
            f"支撐數量：{len(plans)}",
            f"總分：{cls._format_result_value(getattr(result, 'total_score', '無資料'), decimals=2)}",
            f"整體是否合法：{'是' if getattr(result, 'valid', False) else '否'}",
        ]
        if assessment.label:
            lines = [f"分區：{item.get('lifecycle', {}).get('scope_key', result_id) or '未分區的保留成果'}",
                     f"保留支撐數量：{len(plans)}", assessment.label]
            if assessment.engineering_applicable:
                lines.extend([
                    f"完整分區工程檢核：{'合法' if getattr(result, 'valid', False) else '不合法'}",
                    f"保存總分（尚未重新最佳化）：{cls._format_result_value(getattr(result, 'total_score', 0), decimals=2)}",
                ])
        if assessment.optimization_applicable:
            lines.extend(cls._solver_diagnostic_summary_lines(getattr(result, "search_diagnostics", None)))
        reason = str(getattr(result, "reason", "") or "").strip()
        if reason:
            lines.append(f"{'說明' if assessment.engineering_applicable else '修改前歷史說明'}：{reason}")
        lines.extend(cls._format_support_global_analysis_lines(result, lifecycle=item.get("lifecycle")))

        piece_names = {"steel": "鋼材", "shim": "調整塊", "jack": "千斤頂"}
        for index, plan in enumerate(plans, start=1):
            pieces = list(getattr(plan, "pieces", []) or [])
            arrangement = " → ".join(
                f"{piece_names.get(piece_type, piece_type)}:{cls._format_result_value(length)}"
                for piece_type, length in pieces
            ) or "無"
            steel_lengths = [length for piece_type, length in pieces if piece_type == "steel"]
            shim_lengths = [length for piece_type, length in pieces if piece_type == "shim"]
            jack_lengths = [length for piece_type, length in pieces if piece_type == "jack"]
            plan_valid = bool(getattr(plan, "valid", False)) and not getattr(plan, "reason", "")

            lines.extend([
                "",
                "-" * 56,
                f"支撐 {index}：{getattr(plan, 'support_id', '')}",
                f"材料規格：{getattr(plan, 'material_spec', '') or '空白（原備援）'}",
                f"鋼材排列：{arrangement}",
                f"鋼材 (mm)：{cls._format_result_list(steel_lengths)}",
                f"調整塊 (mm)：{cls._format_result_list(shim_lengths)}",
                f"千斤頂 (mm)：{cls._format_result_list(jack_lengths)}",
                f"接頭位置 (mm)：{cls._format_result_list(getattr(plan, 'joints', []))}",
                f"{'分數' if assessment.optimization_applicable else '保存分數（尚未重新最佳化）'}：{cls._format_result_value(getattr(plan, 'score', '無資料'), decimals=2)}",
                f"是否合法：{'是' if plan_valid else '否'}",
                f"千斤頂完整位置：{format_jack_placements(plan)}",
            ])
            from bracing_optimizer.application.elevation_rule_evidence import elevation_status
            lines.append(elevation_status(item, getattr(plan, 'support_id', '')) or '已依高程規則驗證')
            plan_reason = str(getattr(plan, "reason", "") or "").strip()
            origin = dict(assessment.origins).get(getattr(plan, "support_id", ""), "unknown")
            lines.append("來源：" + {"manual": "人工修改", "automatic": "自動產生", "unknown": "來源未知"}[origin])
            if plan_reason:
                lines.append(f"不合法原因：{plan_reason}")
            lines.extend(format_support_issue_details(plan))
        return "\n".join(lines)

    def _refresh_results_tree(self, selected_id=None):
        if not hasattr(self, "results_tree"):
            return

        if hasattr(self, "history_panel"):
            model = self._ensure_project_results()
            model.enable_history()
            model.refresh_history_projection(self._ensure_project_data())
            self.history_panel.refresh()
            self.batch_history_panel.refresh()
            from bracing_optimizer.application.result_status import status_text
            combination = model.current_validation["combination"]
            self.result_validation_var.set(f"目前組合：{status_text(combination)}　{combination.get('reason', '')}")
            self._update_material_summary()
            self._update_result_action_states()
            return

        open_groups = {
            child_id
            for child_id in self.results_tree.get_children("")
            if self._is_result_group_iid(child_id)
            and bool(self.results_tree.item(child_id, "open"))
        }
        if selected_id is None:
            selected = self.results_tree.selection()
            selected_id = selected[0] if selected else None
        force_open_groups = set()
        if selected_id:
            if self._is_result_group_iid(selected_id):
                force_open_groups.add(selected_id)
            elif self._is_support_plan_iid(selected_id):
                zoning, _support_id = self._parse_support_plan_iid(selected_id)
                force_open_groups.add(self._result_group_iid("support", zoning))
            elif selected_id in self.result_items:
                selected_item = self.result_items.get(selected_id)
                if selected_item:
                    force_open_groups.add(
                        self._get_result_tree_info(selected_id, selected_item)["group_iid"]
                    )

        children = self.results_tree.get_children()
        if children:
            self.results_tree.delete(*children)

        groups = {}
        for result_id, item in self.result_items.items():
            info = self._get_result_tree_info(result_id, item)
            group = groups.setdefault(
                info["group_iid"],
                {
                    "group_id": info["group_id"],
                    "group_label": info["group_label"],
                    "type_label": info["type_label"],
                    "sort_key": info["sort_key"][:2],
                    "items": [],
                },
            )
            group["items"].append((result_id, item, info))

        for group_iid, group in sorted(
            groups.items(),
            key=lambda pair: pair[1]["sort_key"],
        ):
            group_items = [item for _result_id, item, _info in group["items"]]
            item_count = len(group_items)
            description = "1 個結果" if item_count == 1 else f"{item_count} 個方案"
            if group_items and all(item.get("type") == "support" for item in group_items):
                support_count = sum(
                    len(list(getattr(item.get("result"), "plans", []) or []))
                    for item in group_items
                )
                description = f"{support_count} 支支撐"
                from bracing_optimizer.application.result_lifecycle import assessment_view
                scope_states = [assessment_view(item).label for item in group_items if assessment_view(item).label]
                if scope_states:
                    description += "；" + "；".join(dict.fromkeys(scope_states))
                visible_mark = self._support_group_visible_mark(group_items)
            else:
                visible_mark = self._result_group_visible_mark(group_items)
            self.results_tree.insert(
                "",
                "end",
                iid=group_iid,
                text=group["group_label"],
                open=group_iid in open_groups or group_iid in force_open_groups,
                values=(
                    visible_mark,
                    group["type_label"],
                    group["group_id"],
                    description,
                ),
            )

            for result_id, item, info in sorted(
                group["items"],
                key=lambda entry: entry[2]["sort_key"],
            ):
                if item.get("type") == "support":
                    solution = item.get("result")
                    for plan in list(getattr(solution, "plans", []) or []):
                        support_id = str(getattr(plan, "support_id", "") or "").strip()
                        if not support_id:
                            continue
                        plan_valid = bool(getattr(plan, "valid", False)) and not getattr(plan, "reason", "")
                        from bracing_optimizer.application.elevation_rule_evidence import elevation_status
                        elevation_label = elevation_status(item, support_id)
                        self.results_tree.insert(
                            group_iid,
                            "end",
                            iid=self._support_plan_iid(result_id, support_id),
                            text=support_id + (" [人工修改]" if item.get("lifecycle", {}).get("support_plan_origins", {}).get(support_id) == "manual" else ""),
                            values=(
                                "☑" if self._support_plan_visible(item, support_id) else "☐",
                                info["type_label"],
                                support_id,
                                (
                                    f"單體分數：{self._format_result_value(getattr(plan, 'score', '無資料'), decimals=2)}；"
                                    f"千斤頂：{format_jack_placements(plan)}；"
                                    f"合法：{'是' if plan_valid else '否'}"
                                    + ('；' + elevation_label if elevation_label else '')
                                ),
                            ),
                        )
                    continue

                item_result = item.get("result")
                is_modified_result = (
                    isinstance(item_result, dict)
                    and item_result.get("manual_modified")
                )
                modified_status = ""
                if is_modified_result:
                    plan = item_result.get("selected_plan") or {}
                    legality = plan.get("legality") or {}
                    is_valid = legality.get("valid", plan.get("valid", False))
                    modified_status = " ✅" if is_valid else " ❌"
                self.results_tree.insert(
                    group_iid,
                    "end",
                    iid=result_id,
                    text=info["child_label"],
                    values=(
                        self._result_item_visible_mark(item),
                        info["type_label"],
                        (
                            f"{result_id} [已修改]{modified_status}"
                            if is_modified_result
                            else result_id
                        ),
                        self._describe_result_item(item),
                    ),
                )

        if selected_id and self.results_tree.exists(selected_id):
            self.results_tree.selection_set(selected_id)
            self.results_tree.focus(selected_id)
            parent_id = self.results_tree.parent(selected_id)
            if parent_id:
                self.results_tree.item(parent_id, open=True)
            elif self._is_result_group_iid(selected_id):
                self.results_tree.item(selected_id, open=True)

        self._update_material_summary()
        self._update_result_action_states()

    def _select_results_tab(self):
        if hasattr(self, "notebook") and hasattr(self, "results_tab"):
            self.notebook.select(self.results_tab)
        if hasattr(self, "analysis_notebook") and hasattr(
            self,
            "member_results_tab",
        ):
            self.analysis_notebook.select(self.member_results_tab)

    def _reset_result_history_views(self):
        for name in ("history_panel", "batch_history_panel"):
            panel = getattr(self, name, None)
            if panel is not None:
                panel.reset_view()

    def _describe_result_item(self, item):
        result = item.get("result")
        from bracing_optimizer.application.result_lifecycle import assessment_view
        assessment = assessment_view(item)
        if item.get("type") == "waler":
            plan = (result.get("selected_plan") or {}) if isinstance(result, dict) else {}
            score = self._format_result_value(plan.get("score", "無資料"), decimals=2)
            joint_count = plan.get("joint_count")
            if joint_count is None:
                joint_count = len(plan.get("joints", []) or [])
            distinct_groups = plan.get("distinct_groups", "無資料")
            buy_count = plan.get("buy_count", "無資料")
            modified_text = ""
            is_manually_modified = (
                isinstance(result, dict) and result.get("manual_modified")
            )
            if is_manually_modified:
                legality = plan.get("legality") or {}
                is_valid = legality.get("valid", plan.get("valid", False))
                modified_text = f"[已修改] {'✅' if is_valid else '❌'}；"
            diagnostics = ProjectResultModel.solver_diagnostic_view(
                result.get("search_diagnostics") if isinstance(result, dict) else None
            )
            search_text = (
                "；搜尋已穩定"
                if not is_manually_modified
                and diagnostics
                and diagnostics.result_is_stable
                else "；搜尋達上限"
                if not is_manually_modified
                and diagnostics
                and diagnostics.search_limit_reached
                else ""
            )
            return (
                f"{modified_text}總分：{score}；接頭：{joint_count}；"
                f"材料種類：{distinct_groups}；購買數：{buy_count}{search_text}"
                + ("；" + assessment.label if assessment.label else "")
            )

        plans = getattr(result, "plans", [])
        if assessment.partial or not assessment.engineering_applicable or not assessment.optimization_applicable:
            return f"保留支撐數量={len(plans)}；{assessment.label}"
        total_score = getattr(result, "total_score", 0.0)
        valid = getattr(result, "valid", False)
        diagnostics = ProjectResultModel.solver_diagnostic_view(
            getattr(result, "search_diagnostics", None)
        )
        search_text = (
            "；搜尋已穩定"
            if diagnostics and diagnostics.result_is_stable
            else "；搜尋達上限"
            if diagnostics and diagnostics.search_limit_reached
            else ""
        )
        return (
            f"支撐數量={len(plans)}；總分={total_score:.1f}；"
            f"合法={'是' if valid else '否'}{search_text}"
            + ('；' + assessment.elevation_status if assessment.elevation_status else '')
        )

    _material_length_key = staticmethod(
        ProjectResultModel.material_length_key
    )

    def _collect_visible_material_usage(self):
        return self._ensure_project_results().collect_visible_material_usage()

    def _collect_inventory_quantities(self):
        return ProjectResultModel.collect_inventory_quantities(self.inventory)

    def _inventory_quantity(self, material_spec, usage, length):
        return InventoryLookup(self.project_data.inventory).quantity(
            material_spec,
            usage,
            length,
        )

    def _update_material_summary(self):
        if not hasattr(self, "material_summary_tree"):
            return

        if hasattr(self, "material_assessment_var"):
            model = self._ensure_project_results()
            if model._history is not None:
                from bracing_optimizer.application.result_status import status_text
                combo = model.current_validation["combination"]
                self.material_assessment_var.set(f"統計範圍：目前勾選方案；組合 {status_text(combo)}\n{combo.get('reason', '')}")
            else:
                self.material_assessment_var.set("統計範圍：目前顯示方案；舊版結果，請執行結果驗證。")

        children = self.material_summary_tree.get_children()
        if children:
            self.material_summary_tree.delete(*children)

        usage = self._collect_visible_material_usage()
        for usage_name, material_spec, length in sorted(usage):
            used_quantity = usage[(usage_name, material_spec, length)]
            inventory_quantity = self._inventory_quantity(
                material_spec,
                usage_name,
                length,
            )
            remaining_quantity = (
                UNLIMITED_INVENTORY_QTY
                if not material_spec
                else inventory_quantity - used_quantity
            )
            tags = (
                ("shortage",)
                if material_spec and remaining_quantity < 0
                else ()
            )
            self.material_summary_tree.insert(
                "",
                "end",
                values=(
                    f"=== {material_spec} ===" if material_spec else "=== 未填材料 ===",
                    self._format_result_value(length),
                    self._format_result_value(used_quantity),
                    self._format_result_value(inventory_quantity),
                    self._format_result_value(remaining_quantity),
                ),
                tags=tags,
            )

    def _store_result_item(self, result_id, result_type, result, *, message=None, adoption_event_id=None):
        self._ensure_calculation_allowed()
        staged_results = copy.deepcopy(self._ensure_project_results())
        if not staged_results.store_item(result_id, result_type, result, adoption_event_id=adoption_event_id):
            return False
        outcome = self._stage_result_model_outcome(staged_results)
        batch = max(staged_results.batches.values(), key=lambda value: value.sequence)
        view_key = batch.batch_id if result_type == "support" else batch.plan_ids[0]
        item = staged_results.result_items[view_key]
        group_iid = self._get_result_tree_info(view_key, item)["group_iid"]
        self._commit_runtime_outcome(outcome)
        self._schedule_result_validation()
        self._project_after_commit(lambda: self._project_result_adoption(selected_id=group_iid, message=message))
        return True

    def _build_preview(self, parent):
        self._preview_host = ttk.Frame(parent)
        self._preview_host.pack(fill="both", expand=True)
        surface = self._create_preview_surface(
            self._preview_host,
            owner=self.root,
            figsize=(7, 6),
            include_open_button=True,
            pack_surface=True,
            active=True,
        )
        self._embedded_preview_surface = surface
        self._active_preview_surface = surface
        self._preview_host_mode = self.PREVIEW_EMBEDDED_ACTIVE
        self._bind_preview_aliases(surface)

    def _create_preview_surface(
        self,
        parent,
        *,
        owner,
        figsize,
        include_open_button=False,
        pack_surface=True,
        active=False,
        generation=None,
    ):
        container = ttk.Frame(parent)
        if pack_surface:
            container.pack(fill="both", expand=True)
        figure = Figure(figsize=(7, 6), dpi=100)
        figure.set_size_inches(*figsize, forward=False)
        ax = figure.add_subplot(111)
        ax.set_title("開挖支撐系統輸入預覽")
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.grid(True)
        ax.set_aspect("equal", adjustable="box")
        ax.format_coord = self._format_preview_coordinates
        counts_text = ax.text(
            0.01,
            0.99,
            "",
            transform=ax.transAxes,
            verticalalignment="top",
            horizontalalignment="left",
            fontsize=10,
            bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "black"},
        )
        canvas = FigureCanvasTkAgg(figure, master=container)
        surface = MainPreviewSurface(
            figure=figure,
            ax=ax,
            canvas=canvas,
            owner=owner,
            container=container,
            active=active,
            staged=not active,
        )
        if generation is not None:
            surface.generation = generation
        surface.counts_text = counts_text
        toolbar = PreviewNavigationToolbar(
            canvas,
            container,
            pack_toolbar=False,
            export_callback=lambda: self._export_preview_image(surface),
            zoom_getter=surface.zoom_percent,
            open_window_callback=(
                self._open_preview_popout if include_open_button else None
            ),
        )
        surface.toolbar = toolbar
        toolbar.update()
        toolbar.pack(side="bottom", fill="x", padx=8, pady=(0, 4))
        canvas.get_tk_widget().pack(
            side="top",
            fill="both",
            expand=True,
            padx=8,
            pady=(8, 4),
        )
        canvas.draw()
        surface.set_home(surface.current_viewport())
        surface.connect(
            "scroll_event",
            lambda event, callback_generation=surface.generation: self._on_preview_scroll(
                event,
                surface,
                generation=callback_generation,
            ),
        )
        surface.connect(
            "button_press_event",
            lambda event, callback_generation=surface.generation: self._on_preview_button_press(
                event,
                surface,
                generation=callback_generation,
            ),
        )
        surface.connect(
            "motion_notify_event",
            lambda event, callback_generation=surface.generation: self._on_preview_motion(
                event,
                surface,
                generation=callback_generation,
            ),
        )
        surface.connect(
            "button_release_event",
            lambda event, callback_generation=surface.generation: self._on_preview_button_release(
                event,
                surface,
                generation=callback_generation,
            ),
        )
        toolbar.push_current()
        return surface

    def _sync_embedded_preview_aliases(self):
        """Compatibility hook retained for older call sites.

        Aliases follow the committed active surface, not the embedded slot.
        """

        self._bind_preview_aliases(self._resolve_preview_surface())

    def _bind_preview_aliases(self, surface):
        if surface is None or surface.disposed:
            values = (None,) * 13
        else:
            values = (
                surface.figure,
                surface.ax,
                surface.canvas,
                surface.toolbar,
                surface.interaction,
                surface.counts_text,
                surface.home_xlim,
                surface.home_ylim,
                surface.selection_targets,
                surface.selection_overlay,
                surface.interaction_artist_states,
                surface.pan_pixels_per_data,
                surface.after_ids.get("scroll"),
            )
        (
            self.figure,
            self.ax,
            self.canvas,
            self.preview_toolbar,
            self.preview_interaction,
            self.preview_counts_text,
            self._preview_home_xlim,
            self._preview_home_ylim,
            self._preview_selection_targets,
            self._preview_selection_overlay,
            self._preview_interaction_artist_states,
            self._preview_pan_pixels_per_data,
            self._preview_scroll_after_id,
        ) = values

    def _active_preview_surfaces(self):
        surface = getattr(self, "_active_preview_surface", None)
        if surface is None or surface.disposed or not surface.active:
            return ()
        return (surface,)

    def _resolve_preview_surface(self, surface=None):
        if surface is not None:
            return None if surface.disposed else surface
        return self._resolve_active_preview_surface()

    def _resolve_active_preview_surface(self):
        surfaces = self._active_preview_surfaces()
        return surfaces[0] if surfaces else None

    def _preview_surface_is_committed(self, surface):
        return (
            surface is not None
            and surface is getattr(self, "_active_preview_surface", None)
            and surface.active
            and not surface.disposed
            and self._preview_host_mode != self.PREVIEW_CLOSING
        )

    def _capture_preview_snapshot(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or resolved.disposed:
            return None
        try:
            return self._validated_preview_snapshot(resolved.current_viewport())
        except Exception:
            return None

    @staticmethod
    def _validated_preview_snapshot(viewport):
        try:
            xlim = tuple(float(value) for value in viewport[0])
            ylim = tuple(float(value) for value in viewport[1])
        except (IndexError, TypeError, ValueError):
            return None
        values = (*xlim, *ylim)
        if (
            len(xlim) != 2
            or len(ylim) != 2
            or not all(math.isfinite(value) for value in values)
            or math.isclose(xlim[0], xlim[1])
            or math.isclose(ylim[0], ylim[1])
        ):
            return None
        return xlim, ylim

    def _remember_committed_preview_snapshot(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        snapshot = self._capture_preview_snapshot(resolved)
        if snapshot is not None:
            self._preview_last_committed_snapshot = snapshot

    @staticmethod
    def _format_preview_coordinates(x, y):
        return f"X={x:.0f}  Y={y:.0f}"

    def _capture_preview_home_view(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or not self._preview_surface_is_committed(resolved):
            return
        resolved.set_home(resolved.current_viewport())
        self._bind_preview_aliases(resolved)
        self._remember_committed_preview_snapshot(resolved)

    def _get_preview_zoom_percent(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is not None:
            return resolved.zoom_percent()
        return 100.0

    def _begin_preview_interaction(self, surface=None):
        """互動期間暫時隱藏文字、標註框與圖例以降低重畫成本。"""
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        ax = resolved.ax
        existing = resolved.interaction_artist_states
        if existing is not None:
            return

        artists = list(ax.texts)
        if resolved.zone_annotation_artist is not None:
            artists.append(resolved.zone_annotation_artist)
        artists.extend([
            ax.title,
            ax.xaxis.label,
            ax.yaxis.label,
            ax.xaxis.get_offset_text(),
            ax.yaxis.get_offset_text(),
        ])
        artists.extend(ax.get_xticklabels())
        artists.extend(ax.get_yticklabels())
        legend = ax.get_legend()
        if legend is not None:
            artists.append(legend)

        states = []
        seen = set()
        for artist in artists:
            artist_id = id(artist)
            if artist_id in seen:
                continue
            seen.add(artist_id)
            states.append((artist, artist.get_visible()))
            artist.set_visible(False)
        resolved.interaction_artist_states = states
        self._bind_preview_aliases(resolved)

    def _begin_preview_pan_interaction(self, surface=None):
        """開始平移時接管尚未結束的滾輪互動，避免計時器提早恢復標註。"""
        self._cancel_preview_scroll_redraw(surface)
        self._begin_preview_interaction(surface)

    def _end_preview_interaction(self, redraw=True, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or resolved.disposed:
            return
        states = resolved.interaction_artist_states
        if states is None:
            return
        resolved.interaction_artist_states = None
        for artist, was_visible in states:
            try:
                artist.set_visible(was_visible)
            except Exception:
                pass
        if redraw:
            resolved.canvas.draw_idle()
        if self._preview_surface_is_committed(resolved):
            self._bind_preview_aliases(resolved)

    def _ask_export_scale(self, parent=None):
        parent = parent or self.root
        selected = {"scale": None}
        dialog = tk.Toplevel(parent)
        dialog.title("匯出圖片")
        dialog.resizable(False, False)
        dialog.transient(parent)

        content = ttk.Frame(dialog, padding=14)
        content.pack(fill="both", expand=True)
        ttk.Label(content, text="匯出倍率").grid(
            row=0,
            column=0,
            padx=(0, 10),
            pady=(0, 12),
            sticky="w",
        )
        scale_var = tk.StringVar(value="400%")
        scale_combo = ttk.Combobox(
            content,
            textvariable=scale_var,
            values=[f"{scale}%" for scale in self.EXPORT_SCALE_OPTIONS],
            state="readonly",
            width=10,
        )
        scale_combo.grid(row=0, column=1, pady=(0, 12), sticky="ew")
        scale_combo.focus_set()

        base_width, base_height = self.EXPORT_BASE_FIGSIZE
        ttk.Label(
            content,
            text=(
                f"100% = {base_width * self.EXPORT_DPI} × "
                f"{base_height * self.EXPORT_DPI} px"
            ),
            foreground="#555555",
        ).grid(row=1, column=0, columnspan=2, pady=(0, 12), sticky="w")

        button_frame = ttk.Frame(content)
        button_frame.grid(row=2, column=0, columnspan=2, sticky="e")

        def confirm():
            selected["scale"] = int(scale_var.get().rstrip("%"))
            dialog.destroy()

        ttk.Button(button_frame, text="取消", command=dialog.destroy).pack(
            side="right",
            padx=(6, 0),
        )
        ttk.Button(button_frame, text="選擇儲存位置", command=confirm).pack(
            side="right",
        )

        dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
        dialog.bind("<Return>", lambda _event: confirm())
        dialog.bind("<Escape>", lambda _event: dialog.destroy())
        dialog.grab_set()
        dialog.wait_window()
        return selected["scale"]

    def _export_preview_image(self, source_surface=None):
        source_surface = self._resolve_preview_surface(source_surface)
        dialog_parent = (
            source_surface.owner
            if source_surface is not None and source_surface.owner is not None
            else self.root
        )
        scale_percent = self._ask_export_scale(dialog_parent)
        if scale_percent is None:
            return

        file_path = filedialog.asksaveasfilename(
            parent=dialog_parent,
            title="匯出完整配置圖",
            defaultextension=".png",
            filetypes=[
                ("PNG 圖片", "*.png"),
                ("JPEG 圖片", "*.jpg *.jpeg"),
                ("所有檔案", "*.*"),
            ],
        )
        if not file_path:
            return

        scale = scale_percent / 100.0
        base_width, base_height = self.EXPORT_BASE_FIGSIZE
        export_size = (base_width * scale, base_height * scale)
        export_surface = MainPreviewSurface.create_export(
            export_size,
            self.EXPORT_DPI,
        )

        try:
            self._render_preview_surface(export_surface, preserve_view=False)
            self._draw_export_validation_status(export_surface)
            export_surface.figure.savefig(
                file_path,
                dpi=self.EXPORT_DPI,
                bbox_inches=None,
                facecolor=export_surface.figure.get_facecolor(),
            )
        except Exception as exc:
            messagebox.showerror(
                "匯出失敗",
                f"無法匯出圖片：\n{exc}",
                parent=dialog_parent,
            )
            return
        finally:
            export_surface.dispose()

        pixel_width = int(round(export_size[0] * self.EXPORT_DPI))
        pixel_height = int(round(export_size[1] * self.EXPORT_DPI))
        messagebox.showinfo(
            "匯出完成",
            f"已匯出完整配置圖。\n倍率：{scale_percent}%\n尺寸："
            f"{pixel_width} × {pixel_height} px",
            parent=dialog_parent,
        )

    def _draw_export_validation_status(self, surface: MainPreviewSurface) -> None:
        """Label an exported image without evaluating or changing its results."""
        from bracing_optimizer.application.result_status import status_text

        model = self._ensure_project_results()
        text = (
            f"組合驗證狀態：{status_text(model.current_validation['combination'])}"
            if model.selected_plan_ids else "無勾選配置成果"
        )
        surface.figure.text(
            *self.EXPORT_STATUS_POSITION, text,
            fontsize=self.EXPORT_STATUS_FONT_SIZE, color="#8a5300", va="bottom",
        )

    def _register_preview_segment(
        self,
        kind,
        identifier,
        start,
        end,
        *,
        table_name=None,
        row_index=None,
        key=None,
        surface=None,
        result_scope="",
        zoning="",
    ):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None:
            return
        targets = resolved.selection_targets
        target_key = key or PreviewTargetKey(
            int(getattr(self, "_preview_project_scope", 0)),
            str(kind),
            str(identifier),
            str(result_scope or ""),
            str(zoning or ""),
        )
        targets.append(
            {
                "key": target_key,
                "kind": kind,
                "identifier": str(identifier),
                "geometry": "segment",
                "start": (float(start[0]), float(start[1])),
                "end": (float(end[0]), float(end[1])),
                "table_name": table_name,
                "row_index": row_index,
            }
        )

    def _register_preview_point(
        self,
        kind,
        identifier,
        point,
        *,
        table_name=None,
        row_index=None,
        key=None,
        surface=None,
        result_scope="",
        zoning="",
    ):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None:
            return
        targets = resolved.selection_targets
        target_key = key or PreviewTargetKey(
            int(getattr(self, "_preview_project_scope", 0)),
            str(kind),
            str(identifier),
            str(result_scope or ""),
            str(zoning or ""),
        )
        targets.append(
            {
                "key": target_key,
                "kind": kind,
                "identifier": str(identifier),
                "geometry": "point",
                "point": (float(point[0]), float(point[1])),
                "table_name": table_name,
                "row_index": row_index,
            }
        )

    @staticmethod
    def _preview_kind_label(kind):
        return {
            "waler": "圍令",
            "strut": "支撐",
            "brace": "斜撐",
            "beam": "托梁",
            "column": "中間柱",
            "jack": "Jack",
        }.get(kind, str(kind))

    def _preview_target_at_event(self, event, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return None
        ax = resolved.ax
        targets = resolved.selection_targets
        interaction = resolved.interaction
        if event.inaxes is not ax:
            return None
        screen_point = float(event.x), float(event.y)
        point_targets = []
        segment_targets = []
        target_by_key = {
            target["key"]: target for target in targets
        }
        for target in targets:
            if target["geometry"] == "point":
                screen = ax.transData.transform(target["point"])
                point_targets.append(
                    (target["key"], (float(screen[0]), float(screen[1])))
                )
            else:
                start = ax.transData.transform(target["start"])
                end = ax.transData.transform(target["end"])
                segment_targets.append(
                    (
                        target["key"],
                        (float(start[0]), float(start[1])),
                        (float(end[0]), float(end[1])),
                    )
                )
        point_hits = interaction.point_hits(
            screen_point,
            point_targets,
            10.0,
        )
        if point_hits:
            return target_by_key.get(point_hits[0])
        segment_key = interaction.nearest_segment(
            screen_point,
            segment_targets,
            10.0,
        )
        return target_by_key.get(segment_key)

    def _draw_preview_selection_highlight(self, surface=None, *, clear_missing=False):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or resolved.ax is None:
            return
        ax = resolved.ax
        overlays = resolved.selection_overlay
        targets = resolved.selection_targets
        for artist in tuple(overlays):
            try:
                artist.remove()
            except (ValueError, AttributeError):
                pass
        overlays.clear()
        selected_key = getattr(self, "_preview_selected_key", None)
        target = next(
            (
                item
                for item in targets
                if item["key"] == selected_key
            ),
            None,
        )
        if target is None:
            if selected_key is not None and clear_missing:
                self._preview_selected_key = None
            return
        if target["geometry"] == "point":
            artist = ax.scatter(
                [target["point"][0]],
                [target["point"][1]],
                s=150,
                facecolors="none",
                edgecolors="#1565c0",
                linewidths=3,
                zorder=30,
            )
            overlays.append(artist)
        else:
            artist, = ax.plot(
                [target["start"][0], target["end"][0]],
                [target["start"][1], target["end"][1]],
                color="#1565c0",
                linewidth=7,
                alpha=0.75,
                solid_capstyle="round",
                zorder=30,
            )
            overlays.append(artist)
        if self._preview_surface_is_committed(resolved):
            self._bind_preview_aliases(resolved)

    def _redraw_preview_selection_overlays(self):
        surfaces = self._active_preview_surfaces()
        if not surfaces:
            return
        for surface in surfaces:
            self._draw_preview_selection_highlight(surface)
            if surface.active:
                surface.canvas.draw_idle()

    def _select_preview_target(self, target, surface=None):
        selected_key = (
            target["key"]
            if target is not None
            else (None if self._active_preview_surfaces() else "")
        )
        self._preview_selected_key = selected_key
        self._note_preview_projection_change()
        if target is None:
            for table_name in ("walers", "struts", "braces"):
                tree = self.treeviews.get(table_name)
                if tree is None:
                    continue
                selection = tree.selection()
                if selection:
                    tree.selection_remove(*selection)
            message = "左鍵選取｜中鍵平移｜滾輪縮放"
        else:
            table_name = target.get("table_name")
            row_index = target.get("row_index")
            if table_name in self.treeviews and isinstance(row_index, int):
                self.current_table = table_name
                if hasattr(self, "engineering_workspace"):
                    self.notebook.select(self.engineering_workspace)
                member_tab = getattr(self, "table_tabs", {}).get(table_name)
                if member_tab is not None and hasattr(self, "engineering_notebook"):
                    self.engineering_notebook.select(member_tab)
                elif not hasattr(self, "engineering_workspace"):
                    expected_tab_text = self.table_tab_labels.get(table_name)
                    for tab_id in self.notebook.tabs():
                        if self.notebook.tab(tab_id, "text") == expected_tab_text:
                            self.notebook.select(tab_id)
                            break
                self._select_input_row(table_name, row_index)
            label = self._preview_kind_label(target["kind"])
            message = f"已選取 {label} {target['identifier']}｜中鍵平移｜滾輪縮放"
        surfaces = self._active_preview_surfaces()
        if surfaces:
            for active_surface in surfaces:
                if active_surface.toolbar is not None:
                    active_surface.toolbar.set_message(message)
        self._redraw_preview_selection_overlays()

    def _on_preview_button_press(self, event, surface=None, *, generation=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        if generation is not None and generation != resolved.generation:
            return
        ax = resolved.ax
        interaction = resolved.interaction
        if interaction.is_select_button(event.button):
            target = (
                self._preview_target_at_event(event, resolved)
                if event.inaxes is ax
                else None
            )
            self._select_preview_target(target, resolved)
            return
        if event.inaxes is not ax:
            return
        if not interaction.is_pan_button(event.button):
            return
        if getattr(event, "dblclick", False):
            return
        interaction.begin_pan(
            (float(event.x), float(event.y)),
            (
                *ax.get_xlim(),
                *ax.get_ylim(),
            ),
        )
        x_limits = ax.get_xlim()
        y_limits = ax.get_ylim()
        pan_scale = (
            max(
                float(ax.bbox.width)
                / max(abs(x_limits[1] - x_limits[0]), 1e-12),
                1e-12,
            ),
            max(
                float(ax.bbox.height)
                / max(abs(y_limits[1] - y_limits[0]), 1e-12),
                1e-12,
            ),
        )
        resolved.pan_pixels_per_data = pan_scale
        self._begin_preview_pan_interaction(resolved)
        try:
            resolved.canvas.get_tk_widget().configure(cursor="fleur")
        except tk.TclError:
            pass

    def _on_preview_motion(self, event, surface=None, *, generation=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        if generation is not None and generation != resolved.generation:
            return
        ax = resolved.ax
        canvas = resolved.canvas
        interaction = resolved.interaction
        pan_scale = resolved.pan_pixels_per_data
        if not interaction.pan_active:
            return
        bounds = interaction.pan_to(
            (float(event.x), float(event.y)),
            pan_scale,
            y_axis_screen_down=False,
        )
        if bounds is None:
            return
        ax.set_xlim(bounds[0], bounds[1])
        ax.set_ylim(bounds[2], bounds[3])
        canvas.draw_idle()

    def _on_preview_button_release(self, event, surface=None, *, generation=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        if generation is not None and generation != resolved.generation:
            return
        interaction = resolved.interaction
        toolbar = resolved.toolbar
        canvas = resolved.canvas
        if not interaction.pan_active:
            if toolbar is not None:
                toolbar.sync_zoom_display()
            return
        interaction.end_pan()
        resolved.pan_pixels_per_data = None
        try:
            canvas.get_tk_widget().configure(cursor="arrow")
        except tk.TclError:
            pass
        self._end_preview_interaction(surface=resolved)
        if toolbar is not None:
            toolbar.push_current()
            toolbar.sync_zoom_display()
        self._remember_committed_preview_snapshot(resolved)

    def _on_preview_scroll(self, event, surface=None, *, generation=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        if generation is not None and generation != resolved.generation:
            return
        ax = resolved.ax
        canvas = resolved.canvas
        interaction = resolved.interaction
        if event.inaxes is not ax:
            return
        if event.xdata is None or event.ydata is None:
            return

        direction = getattr(event, "step", 0)
        if not direction:
            direction = 1 if event.button == "up" else -1 if event.button == "down" else 0
        scale_factor = interaction.scroll_factor(direction)
        if scale_factor is None:
            return

        self._begin_preview_interaction(resolved)

        x_min, x_max = ax.get_xlim()
        y_min, y_max = ax.get_ylim()
        mouse_x = event.xdata
        mouse_y = event.ydata

        bounds = interaction.zoom_bounds(
            (x_min, x_max, y_min, y_max),
            (mouse_x, mouse_y),
            scale_factor,
        )
        ax.set_xlim(bounds[0], bounds[1])
        ax.set_ylim(bounds[2], bounds[3])
        canvas.draw_idle()
        self._schedule_preview_scroll_redraw(resolved)

    def _schedule_preview_scroll_redraw(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        resolved.schedule_after(
            "scroll",
            self.PREVIEW_SCROLL_DEBOUNCE_MS,
            lambda: self._flush_preview_scroll_redraw(resolved),
        )
        self._bind_preview_aliases(resolved)

    def _flush_preview_scroll_redraw(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if not self._preview_surface_is_committed(resolved):
            return
        resolved.after_ids.pop("scroll", None)
        self._end_preview_interaction(redraw=False, surface=resolved)
        resolved.canvas.draw_idle()
        if resolved.toolbar is not None:
            resolved.toolbar.push_current()
            resolved.toolbar.set_zoom_percent(resolved.zoom_percent())
        self._bind_preview_aliases(resolved)
        self._remember_committed_preview_snapshot(resolved)

    def _cancel_preview_scroll_redraw(self, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or resolved.disposed:
            return
        resolved.cancel_after("scroll")
        if self._preview_surface_is_committed(resolved):
            self._bind_preview_aliases(resolved)

    @staticmethod
    def _preview_window_exists(window):
        if window is None:
            return False
        try:
            return bool(window.winfo_exists())
        except (AttributeError, tk.TclError):
            return False

    # Single-active preview host lifecycle.
    def _next_preview_transition(self, mode, *, source=None, origin_mode=None):
        self._preview_transition_generation += 1
        generation = self._preview_transition_generation
        self._preview_host_mode = mode
        self._preview_pending_refresh = False
        self._preview_transition_source = source
        self._preview_transition_origin_mode = origin_mode
        return generation

    def _preview_transition_is_current(self, generation, mode):
        return (
            self._preview_host_mode == mode
            and self._preview_transition_generation == generation
            and mode != self.PREVIEW_CLOSING
        )

    def _safe_destroy_preview_window(self, window):
        if self._preview_window_exists(window):
            try:
                window.destroy()
            except (AttributeError, tk.TclError):
                pass

    def _hide_preview_placeholder(self):
        placeholder = getattr(self, "_preview_placeholder", None)
        if placeholder is None:
            return
        try:
            placeholder.destroy()
        except (AttributeError, tk.TclError):
            pass
        self._preview_placeholder = None

    def _show_preview_placeholder(self, *, recovery=False):
        self._hide_preview_placeholder()
        host = getattr(self, "_preview_host", None)
        if host is None or self._preview_host_mode == self.PREVIEW_CLOSING:
            return
        placeholder = ttk.Frame(host, padding=24)
        placeholder.pack(fill="both", expand=True)
        self._preview_placeholder = placeholder
        if recovery:
            title = "預覽暫時無法顯示"
            detail = "工程資料仍保留；可重試主畫面、重新開啟大圖或直接匯出圖片。"
        else:
            title = "預覽已在獨立視窗中開啟"
            detail = "主畫面不再保留第二份繪圖資源。"
        ttk.Label(
            placeholder,
            text=title,
            font=("Microsoft JhengHei", 13, "bold"),
        ).pack(pady=(30, 8))
        ttk.Label(placeholder, text=detail).pack(pady=(0, 18))
        actions = ttk.Frame(placeholder)
        actions.pack()
        if recovery:
            buttons = (
                ("重試主畫面預覽", self._restore_embedded_preview),
                ("重新開啟獨立預覽", self._open_preview_popout),
                ("匯出圖片", lambda: self._export_preview_image(None)),
            )
        else:
            buttons = (
                ("叫回獨立預覽", self._recall_preview_popout),
                ("恢復主畫面預覽", self._restore_embedded_preview),
            )
        for text, command in buttons:
            ttk.Button(actions, text=text, command=command).pack(
                side="left",
                padx=4,
            )

    def _recall_preview_popout(self):
        if self._preview_host_mode not in {
            self.PREVIEW_POPOUT_ACTIVE,
            self.PREVIEW_POPOUT_STAGING,
        }:
            return None
        window = (
            self._preview_popout_window
            if self._preview_host_mode == self.PREVIEW_POPOUT_ACTIVE
            else self._preview_staged_window
        )
        if not self._preview_window_exists(window):
            return None
        try:
            window.deiconify()
            window.lift()
            window.focus_force()
        except tk.TclError:
            pass
        return window

    @staticmethod
    def _reset_preview_toolbar_history(surface):
        toolbar = surface.toolbar
        if toolbar is None:
            return
        nav_stack = getattr(toolbar, "_nav_stack", None)
        if nav_stack is not None:
            try:
                nav_stack.clear()
            except Exception:
                pass
        toolbar.update()
        toolbar.push_current()
        toolbar.set_zoom_percent(surface.zoom_percent())

    def _render_staged_preview(
        self,
        surface,
        *,
        generation,
        mode,
        viewport_snapshot,
    ):
        if (
            surface is None
            or surface.disposed
            or surface.figure is None
            or surface.ax is None
            or surface.canvas is None
            or surface.toolbar is None
        ):
            raise RuntimeError("Staged preview surface is not ready")
        viewport_snapshot = self._validated_preview_snapshot(viewport_snapshot)
        while self._preview_transition_is_current(generation, mode):
            projection_generation = self._preview_projection_generation
            self._preview_pending_refresh = False
            self._render_preview_surface(
                surface,
                preserve_view=False,
                allow_inactive=True,
                clear_missing=False,
            )
            if viewport_snapshot is not None:
                surface.set_viewport(surface.aspect_fit_viewport(viewport_snapshot))
                surface.canvas.draw()
            if not self._preview_transition_is_current(generation, mode):
                return False
            if (
                not self._preview_pending_refresh
                and projection_generation == self._preview_projection_generation
            ):
                break
        else:
            return False

        selected_key = self._preview_selected_key
        if selected_key is not None and not any(
            target.get("key") == selected_key for target in surface.selection_targets
        ):
            self._preview_selected_key = None
        self._draw_preview_selection_highlight(surface, clear_missing=False)
        surface.canvas.draw()
        self._reset_preview_toolbar_history(surface)
        return self._preview_transition_is_current(generation, mode)

    def _report_preview_failure_once(self, generation, error):
        if generation == self._preview_failure_reported_generation:
            return
        self._preview_failure_reported_generation = generation
        LOGGER.error("Preview lifecycle failed: %s", error)
        if self._preview_host_mode == self.PREVIEW_CLOSING:
            return
        try:
            messagebox.showerror(
                "預覽視窗錯誤",
                f"無法完成預覽視窗切換：\n{error}",
                parent=self.root,
            )
        except (AttributeError, tk.TclError):
            pass

    def _rollback_preview_transition(self, generation, mode, error=None):
        if not self._preview_transition_is_current(generation, mode):
            return
        target = self._preview_staged_surface
        window = self._preview_staged_window
        self._preview_staged_surface = None
        self._preview_staged_window = None
        if target is not None:
            target.dispose()
        if window is not getattr(self, "_preview_popout_window", None):
            self._safe_destroy_preview_window(window)
        source = getattr(self, "_preview_transition_source", None)
        origin = getattr(
            self,
            "_preview_transition_origin_mode",
            self.PREVIEW_RECOVERY_PLACEHOLDER,
        )
        self._preview_transition_source = None
        self._preview_transition_origin_mode = None
        if source is not None and source.active and not source.disposed:
            self._active_preview_surface = source
            self._preview_host_mode = origin
            self._bind_preview_aliases(source)
            if origin == self.PREVIEW_POPOUT_ACTIVE:
                self._show_preview_placeholder(recovery=False)
            else:
                self._hide_preview_placeholder()
        else:
            self._active_preview_surface = None
            self._preview_host_mode = self.PREVIEW_RECOVERY_PLACEHOLDER
            self._bind_preview_aliases(None)
            self._show_preview_placeholder(recovery=True)
        if error is not None:
            self._report_preview_failure_once(generation, error)

    def _open_preview_popout(self):
        mode = getattr(
            self,
            "_preview_host_mode",
            self.PREVIEW_EMBEDDED_ACTIVE,
        )
        if mode in {self.PREVIEW_POPOUT_ACTIVE, self.PREVIEW_POPOUT_STAGING}:
            return self._recall_preview_popout()
        if mode in {self.PREVIEW_EMBEDDED_STAGING, self.PREVIEW_CLOSING}:
            return None
        source = self._resolve_preview_surface()
        if mode == self.PREVIEW_EMBEDDED_ACTIVE and source is None:
            return None
        snapshot = self._capture_preview_snapshot(source) or self._validated_preview_snapshot(
            self._preview_last_committed_snapshot
        )
        generation = self._next_preview_transition(
            self.PREVIEW_POPOUT_STAGING,
            source=source,
            origin_mode=mode,
        )
        window = None
        surface = None
        try:
            window = tk.Toplevel(self.root)
            window.withdraw()
            window.title("獨立預覽")
            window.transient(self.root)
            configure_responsive_dialog(
                window,
                self.root,
                preferred_width=1200,
                preferred_height=850,
                minimum_width=720,
                minimum_height=520,
            )
            surface = self._create_preview_surface(
                window,
                owner=window,
                figsize=(10, 7),
                pack_surface=True,
                active=False,
                generation=generation,
            )
            self._preview_staged_surface = surface
            self._preview_staged_window = window
            window.protocol(
                "WM_DELETE_WINDOW",
                lambda: self._cancel_staged_popout(generation),
            )
            surface.bind_tk(
                surface.canvas.get_tk_widget(),
                "<Configure>",
                lambda event: self._on_preview_surface_resize(
                    event,
                    surface,
                    generation=generation,
                ),
            )
            window.update_idletasks()
            if not self._render_staged_preview(
                surface,
                generation=generation,
                mode=self.PREVIEW_POPOUT_STAGING,
                viewport_snapshot=snapshot,
            ):
                return None
            if source is not None:
                source.active = False
            surface.staged = False
            surface.active = True
            self._active_preview_surface = surface
            self._preview_popout_surface = surface
            self._preview_popout_window = window
            self._embedded_preview_surface = None
            self._preview_staged_surface = None
            self._preview_staged_window = None
            self._preview_host_mode = self.PREVIEW_POPOUT_ACTIVE
            self._preview_transition_source = None
            self._preview_transition_origin_mode = None
            self._bind_preview_aliases(surface)
            self._show_preview_placeholder(recovery=False)
            self._remember_committed_preview_snapshot(surface)
            window.protocol(
                "WM_DELETE_WINDOW",
                lambda: self._request_preview_popout_close(
                    surface,
                    window,
                    generation,
                ),
            )
            if source is not None:
                source.dispose()
            window.deiconify()
            window.lift()
            window.focus_force()
            return window
        except Exception as exc:
            if surface is not None and self._preview_staged_surface is None:
                self._preview_staged_surface = surface
            if window is not None and self._preview_staged_window is None:
                self._preview_staged_window = window
            self._rollback_preview_transition(
                generation,
                self.PREVIEW_POPOUT_STAGING,
                exc,
            )
            return None

    def _cancel_staged_popout(self, generation):
        if not self._preview_transition_is_current(
            generation,
            self.PREVIEW_POPOUT_STAGING,
        ):
            return
        self._rollback_preview_transition(
            generation,
            self.PREVIEW_POPOUT_STAGING,
        )

    def _request_preview_popout_close(self, surface, window, generation):
        if (
            generation != surface.generation
            or self._preview_host_mode != self.PREVIEW_POPOUT_ACTIVE
            or surface is not self._active_preview_surface
        ):
            return
        self._restore_embedded_preview()

    def _on_preview_surface_resize(self, event, surface, *, generation=None):
        if not self._preview_surface_is_committed(surface):
            return
        if generation is not None and generation != surface.generation:
            return
        try:
            if event.widget is not surface.canvas.get_tk_widget():
                return
            if int(event.width) <= 1 or int(event.height) <= 1:
                return
        except (AttributeError, TypeError, ValueError, tk.TclError):
            return
        surface.schedule_after(
            "resize",
            80,
            lambda: self._flush_preview_surface_resize(surface),
        )

    def _flush_preview_surface_resize(self, surface):
        if not self._preview_surface_is_committed(surface):
            return
        current = surface.current_viewport()
        surface.set_viewport(surface.aspect_fit_viewport(current))
        if surface.content_viewport is not None:
            surface.set_home(surface.aspect_fit_viewport(surface.content_viewport))
        surface.canvas.draw_idle()
        if surface.toolbar is not None:
            surface.toolbar.set_zoom_percent(surface.zoom_percent())
        self._bind_preview_aliases(surface)
        self._remember_committed_preview_snapshot(surface)

    def _close_preview_popout(self, *, surface=None, window=None):
        if self._preview_host_mode == self.PREVIEW_POPOUT_ACTIVE:
            return self._restore_embedded_preview()
        return None

    def _restore_embedded_preview(self):
        mode = self._preview_host_mode
        if mode == self.PREVIEW_EMBEDDED_ACTIVE:
            return self._active_preview_surface
        if mode in {
            self.PREVIEW_EMBEDDED_STAGING,
            self.PREVIEW_POPOUT_STAGING,
            self.PREVIEW_CLOSING,
        }:
            return None
        source = self._resolve_preview_surface()
        source_window = self._preview_popout_window if source is not None else None
        snapshot = self._capture_preview_snapshot(source) or self._validated_preview_snapshot(
            self._preview_last_committed_snapshot
        )
        return self._stage_embedded_preview(
            source=source,
            source_window=source_window,
            viewport_snapshot=snapshot,
            origin_mode=mode,
        )

    def _stage_embedded_preview(
        self,
        *,
        source,
        source_window,
        viewport_snapshot,
        origin_mode,
        failure_error=None,
        dispose_source_on_failure=False,
    ):
        generation = self._next_preview_transition(
            self.PREVIEW_EMBEDDED_STAGING,
            source=source,
            origin_mode=origin_mode,
        )
        surface = None
        try:
            surface = self._create_preview_surface(
                self._preview_host,
                owner=self.root,
                figsize=(7, 6),
                include_open_button=True,
                pack_surface=False,
                active=False,
                generation=generation,
            )
            self._preview_staged_surface = surface
            if not self._render_staged_preview(
                surface,
                generation=generation,
                mode=self.PREVIEW_EMBEDDED_STAGING,
                viewport_snapshot=viewport_snapshot,
            ):
                return None
            if source is not None:
                source.active = False
            surface.staged = False
            surface.active = True
            self._active_preview_surface = surface
            self._embedded_preview_surface = surface
            self._preview_popout_surface = None
            self._preview_popout_window = None
            self._preview_staged_surface = None
            self._preview_host_mode = self.PREVIEW_EMBEDDED_ACTIVE
            self._preview_transition_source = None
            self._preview_transition_origin_mode = None
            self._hide_preview_placeholder()
            surface.container.pack(fill="both", expand=True)
            self._bind_preview_aliases(surface)
            self._remember_committed_preview_snapshot(surface)
            if source is not None:
                source.dispose()
            self._safe_destroy_preview_window(source_window)
            if failure_error is not None:
                self._report_preview_failure_once(generation, failure_error)
            return surface
        except Exception as exc:
            if surface is not None and self._preview_staged_surface is None:
                self._preview_staged_surface = surface
            if dispose_source_on_failure and source is not None:
                source.dispose()
                self._preview_popout_surface = None
                self._preview_popout_window = None
                self._safe_destroy_preview_window(source_window)
            combined_error = failure_error or exc
            if failure_error is not None:
                combined_error = RuntimeError(
                    f"{failure_error}; embedded fallback: {exc}"
                )
            self._rollback_preview_transition(
                generation,
                self.PREVIEW_EMBEDDED_STAGING,
                combined_error,
            )
            return None

    def _handle_preview_popout_failure(
        self,
        error,
        surface=None,
        *,
        window=None,
        generation=None,
    ):
        surface = surface or getattr(self, "_preview_popout_surface", None)
        window = window or getattr(self, "_preview_popout_window", None)
        if (
            self._preview_host_mode != self.PREVIEW_POPOUT_ACTIVE
            or surface is None
            or surface is not self._active_preview_surface
            or surface.disposed
        ):
            return
        surface.active = False
        surface.generation += 1
        for name in tuple(surface.after_ids):
            surface.cancel_after(name)
        snapshot = self._capture_preview_snapshot(surface)
        if snapshot is not None:
            self._preview_last_committed_snapshot = snapshot
        self._active_preview_surface = None
        self._bind_preview_aliases(None)
        self._stage_embedded_preview(
            source=surface,
            source_window=window,
            viewport_snapshot=snapshot or self._validated_preview_snapshot(
                self._preview_last_committed_snapshot
            ),
            origin_mode=self.PREVIEW_RECOVERY_PLACEHOLDER,
            failure_error=error,
            dispose_source_on_failure=True,
        )

    def _shutdown_preview_surfaces(self):
        self._preview_transition_generation = int(
            getattr(self, "_preview_transition_generation", 0)
        ) + 1
        self._preview_host_mode = self.PREVIEW_CLOSING
        self._preview_pending_refresh = False
        self._preview_transition_source = None
        self._preview_transition_origin_mode = None
        surfaces = {
            id(surface): surface
            for surface in (
                getattr(self, "_active_preview_surface", None),
                getattr(self, "_preview_staged_surface", None),
                getattr(self, "_embedded_preview_surface", None),
                getattr(self, "_preview_popout_surface", None),
            )
            if surface is not None
        }
        self._active_preview_surface = None
        self._preview_staged_surface = None
        self._embedded_preview_surface = None
        self._preview_popout_surface = None
        for surface in surfaces.values():
            surface.active = False
            surface.dispose()
        windows = (
            getattr(self, "_preview_staged_window", None),
            getattr(self, "_preview_popout_window", None),
        )
        self._preview_staged_window = None
        self._preview_popout_window = None
        for window in windows:
            self._safe_destroy_preview_window(window)
        self._bind_preview_aliases(None)

    def _schedule_cad_event_poll(self):
        if getattr(self, "cad_ack_unresolved_event_id", None) is not None:
            return
        if getattr(self, "projection_stale", False):
            return
        if getattr(self, "_cad_poll_after_id", None) is not None:
            return
        try:
            self._cad_poll_after_id = self.root.after(
                POLL_INTERVAL_MS,
                self._poll_cad_event,
            )
        except tk.TclError:
            self._cad_poll_after_id = None

    def _poll_cad_event(self):
        self._cad_poll_after_id = None
        try:
            if self.cad_import_enabled and not getattr(
                self, "dxf_dialog_active", False
            ):
                self.read_cad_event()
        finally:
            self._schedule_cad_event_poll()

    def _set_dxf_import_status(self, status, *, source=None, error=None):
        self.dxf_import_status = str(status)
        self.dxf_import_error = str(error) if error is not None else ""
        if hasattr(self, "dxf_import_status_var"):
            self.dxf_import_status_var.set(self.dxf_import_status)
        if hasattr(self, "dxf_import_error_var"):
            self.dxf_import_error_var.set(self.dxf_import_error)
        if source is not None and hasattr(self, "dxf_import_source_var"):
            self.dxf_import_source_var.set(f"來源檔案：{Path(source)}")
        self._refresh_project_status_display()

    def _set_cad_import_status(self, status, *, event=None, error=None):
        self.cad_import_status = status
        if event is not None:
            self.cad_last_event = copy.deepcopy(event)
        self.cad_last_error = str(error) if error is not None else None
        self._refresh_cad_import_status()

    def _refresh_cad_import_status(self):
        if hasattr(self, "cad_import_status_var"):
            self.cad_import_status_var.set(self.cad_import_status)
        if hasattr(self, "cad_import_error_var"):
            self.cad_import_error_var.set(self.cad_last_error or "")
        if hasattr(self, "cad_import_last_event_var"):
            if self.cad_last_event is None:
                text = "尚無匯入紀錄"
            else:
                event_type = str(self.cad_last_event.get("type", "")).strip()
                event_id = str(self.cad_last_event.get("event_id", "")).strip()
                text = f"{event_type}｜event_id={event_id}"
            self.cad_import_last_event_var.set(text)

    def _toggle_cad_import(self):
        if getattr(self, "cad_ack_unresolved_event_id", None) is not None:
            self.cad_import_enabled = False
            self.cad_import_enabled_var.set(False)
            self._set_cad_import_status(
                "CAD ACK 尚未完成；請先處理待確認事件。",
                error=getattr(self, "cad_last_error", None),
            )
            return
        self.cad_import_enabled = bool(self.cad_import_enabled_var.get())
        status = "等待 CAD 事件" if self.cad_import_enabled else "CAD 自動接收已停止"
        self._set_cad_import_status(status)

    def _import_dxf_file(self):
        workflow = self._current_dxf_workflow_status()
        if workflow == DxfWorkflowStatus.REVIEW:
            return self._continue_dxf_import()
        if workflow == DxfWorkflowStatus.COMPLETED:
            messagebox.showwarning(
                "DXF 匯入已完成",
                "此專案已完成 DXF 匯入，後續請在主畫面修改工程資料。",
                parent=self.root,
            )
            return None
        file_path = filedialog.askopenfilename(
            title="選擇 DXF 檔案",
            filetypes=(("DXF 圖檔", "*.dxf"), ("所有檔案", "*.*")),
            parent=self.root,
        )
        if not file_path:
            return None
        try:
            outcome = self._run_dxf_review_dialog(
                Path(file_path),
                initial_state=None,
                resume_review=False,
            )
            return self._handle_dxf_review_outcome(outcome, Path(file_path))
        except (DXFImportError, ProjectPersistenceError, OSError, ValueError) as exc:
            self._set_dxf_import_status(
                "DXF 匯入失敗",
                source=file_path,
                error=exc,
            )
            messagebox.showerror("DXF 匯入失敗", str(exc), parent=self.root)
            return None

    def _run_dxf_review_dialog(
        self,
        file_path,
        *,
        initial_state,
        resume_review,
        initial_world_result=None,
    ):
        workflow = self._current_dxf_workflow_status()
        if resume_review and workflow != DxfWorkflowStatus.REVIEW:
            raise RuntimeError("只有 REVIEW 狀態可以繼續 DXF 匯入。")
        if not resume_review and workflow == DxfWorkflowStatus.COMPLETED:
            raise RuntimeError("COMPLETED 狀態不可重新開啟 DXF Review。")
        self.dxf_dialog_active = True
        try:
            return DXFImportDialog(
                self.root,
                file_path,
                initial_state=initial_state,
                cad_event_watcher=self.cad_event_watcher,
                material_specs=self.material_specs,
                restore_saved_layer_classification=(True if resume_review else None),
                resume_review=resume_review,
                initial_world_result=initial_world_result,
                support_design_enabled=self._ensure_project_data().support_design_settings is not None,
                support_design_version=2 if self._ensure_project_data().uses_member_design else 1,
                reserved_form_ids=tuple(form.id for form in self._ensure_project_data().support_design_settings.forms)
                    if self._ensure_project_data().uses_member_design else (),
                reserved_zone_names=tuple(zone.name for zone in self._ensure_project_data().support_design_settings.zones)
                    if self._ensure_project_data().uses_member_design else (),
            ).show()
        finally:
            self.dxf_dialog_active = False

    @staticmethod
    def _coerce_dxf_dialog_outcome(payload):
        if isinstance(payload, DXFImportDialogOutcome):
            return payload
        if isinstance(payload, tuple) and len(payload) == 2:
            result, mode = payload
            if hasattr(result, "to_debug_dict"):
                return DXFImportDialogOutcome(
                    action="complete",
                    review_state=result.to_debug_dict(),
                    import_mode=str(mode),
                    result=result,
                    world_result=None,
                )
        return None

    def _remember_dxf_review(self, outcome, file_path):
        self._ensure_mutation_allowed()
        if self._current_dxf_workflow_status() == DxfWorkflowStatus.COMPLETED:
            raise RuntimeError("COMPLETED 狀態不可重新建立 DXF Review。")
        state = copy.deepcopy(dict(outcome.review_state))
        fingerprint = str(state.get("source_fingerprint", "") or "").strip().upper()
        current_fingerprint = source_file_fingerprint(file_path)
        if not fingerprint or fingerprint != current_fingerprint:
            raise DXFImportError(
                "DXF Review 狀態與目前來源內容不一致，已停止保存人工修正。"
            )
        self.dxf_last_import_debug = state
        self.dxf_review_session = {
            "source_fingerprint": fingerprint,
            "world_result": outcome.world_result,
        }
        report = getattr(self, "dxf_asset_status_report", None)
        active_source = getattr(report, "active_source", None)
        if (
            active_source is None
            or str(active_source.sha256).strip().upper() != fingerprint
        ):
            self.dxf_asset_status_report = (
                self._ensure_project_service().runtime_dxf_report(file_path)
            )
        self.last_dxf_compatibility_report = None
        self._transition_dxf_workflow(DxfWorkflowStatus.REVIEW)
        self._mark_project_dirty("DXF Review 尚未完成")

    def _handle_dxf_review_outcome(self, payload, file_path):
        outcome = self._coerce_dxf_dialog_outcome(payload)
        if outcome is None:
            return None
        if outcome.action not in {"pause", "complete"}:
            return None
        if outcome.action == "complete" and not self._complete_active_edit_before_save():
            return None
        self._remember_dxf_review(outcome, file_path)
        if outcome.action == "pause":
            self._set_dxf_import_status(
                "DXF 匯入：尚未完成",
                source=outcome.review_state.get("source_path", file_path),
            )
            return "pause"
        if outcome.action != "complete" or outcome.result is None:
            return None
        self._complete_dxf_review(outcome, file_path)
        return "complete"

    def _complete_dxf_review(self, outcome, file_path):
        if not self._complete_active_edit_before_save():
            return
        self._member_draft = None
        self._ensure_mutation_allowed()
        result = outcome.result
        previous_project_data = self._ensure_project_data()
        previous_results = copy.deepcopy(self._ensure_project_results())
        previous_solver_memory = copy.deepcopy(self.solver_memory)
        previous_support_cache = copy.deepcopy(self.support_candidate_cache)
        had_result = (
            bool(previous_results.result_items)
            or previous_results.persisted_payload is not None
        )
        transition = self._ensure_project_service().stage_dxf_review_apply(
            ApplyDxfReviewRequest(
                current_project_data=previous_project_data,
                current_workflow_status=self._current_dxf_workflow_status(),
                import_mode=outcome.import_mode,
                review_result=result,
                review_state=outcome.review_state,
            )
        )
        imported = transition.imported_rows

        previous_dxf_state = getattr(self, "dxf_last_import_debug", None)
        try:
            self.project_data = transition.project_data
            self._project_results = transition.project_results
            if transition.dxf_import_state is not None:
                self.dxf_last_import_debug = transition.dxf_import_state
            if transition.clear_solver_memory:
                self.solver_memory.clear()
            if transition.clear_support_candidate_cache:
                self.support_candidate_cache.clear()
            for table_name in ("walers", "struts", "braces"):
                self._refresh_tree(table_name)
            self._refresh_results_tree()
            if had_result and hasattr(self, "result_text"):
                self.show_result("輸入條件已變更，方案與勾選已保留；請執行結果驗證。")
            self._mark_project_dirty(transition.dirty_reason)
            self.update_preview(preserve_view=False)
        except Exception:
            self.project_data = previous_project_data
            self.dxf_last_import_debug = previous_dxf_state
            self._project_results = previous_results
            self.solver_memory = previous_solver_memory
            self.support_candidate_cache = previous_support_cache
            for table_name in ("walers", "struts", "braces"):
                self._refresh_tree(table_name)
            self.update_preview(preserve_view=False)
            raise

        self._transition_dxf_workflow(transition.workflow_status)
        self.dxf_review_session = None
        self._set_dxf_import_status(
            f"DXF 匯入成功：圍令 {len(imported['walers'])}、"
            f"支撐 {len(imported['struts'])}、斜撐 {len(imported['braces'])}、"
            f"中間柱 {len(imported['columns'])}、托梁 {len(imported['beams'])}、"
            f"角撐 {len(imported['corner_braces'])}、"
            f"連續壁圖元 {result.source_entity_counts.get('continuous_wall', 0)}、"
            f"輔助線圖元 {result.source_entity_counts.get('auxiliary', 0)}",
            source=file_path,
        )

    def _review_resume_source(self):
        if self._current_dxf_workflow_status() != DxfWorkflowStatus.REVIEW:
            raise RuntimeError("目前沒有可繼續的 DXF Review。")
        state = getattr(self, "dxf_last_import_debug", None)
        if not isinstance(state, Mapping):
            raise DXFImportError("DXF Review 缺少可恢復的狀態。")
        candidates = []
        report = getattr(self, "dxf_asset_status_report", None)
        active_source = getattr(report, "active_source", None)
        if active_source is not None:
            candidates.append(Path(active_source.path))
        source_text = str(state.get("source_path", "") or "").strip()
        if source_text:
            candidates.append(Path(source_text))
        source = next((path for path in candidates if path.is_file()), None)
        if source is None:
            raise DXFImportError(
                "找不到 DXF Review 的來源或專案管理副本，請先重新連結 DXF。"
            )
        fingerprint = source_file_fingerprint(source)
        if not review_state_matches_source(state, fingerprint, source):
            raise DXFImportError(
                "此專案保存的 DXF Review 使用的是不同版本的 DXF。"
                "為避免人工修正套用到錯誤來源，目前無法直接繼續此 Review。"
            )
        return source, fingerprint

    def _continue_dxf_import(self):
        if self._current_dxf_workflow_status() != DxfWorkflowStatus.REVIEW:
            messagebox.showwarning(
                "無法繼續 DXF 匯入",
                "目前專案沒有尚未完成的 DXF Review。",
                parent=self.root,
            )
            return None
        try:
            source, fingerprint = self._review_resume_source()
            session = getattr(self, "dxf_review_session", None)
            initial_world_result = None
            if (
                isinstance(session, Mapping)
                and str(session.get("source_fingerprint", "")).strip().upper()
                == fingerprint
            ):
                candidate_result = session.get("world_result")
                saved_layers = self.dxf_last_import_debug.get(
                    "layer_classification",
                    {},
                )
                if (
                    candidate_result is not None
                    and dict(candidate_result.layer_classification)
                    == dict(saved_layers)
                ):
                    initial_world_result = candidate_result
            outcome = self._run_dxf_review_dialog(
                source,
                initial_state=self.dxf_last_import_debug,
                resume_review=True,
                initial_world_result=initial_world_result,
            )
            return self._handle_dxf_review_outcome(outcome, source)
        except (DXFImportError, ProjectPersistenceError, OSError, ValueError) as exc:
            self._set_dxf_import_status(
                "DXF Review 無法繼續",
                error=exc,
            )
            retry = messagebox.askretrycancel(
                "DXF Review 來源無法使用",
                str(exc)
                + "\n\n按「重試」選擇相同內容或可安全恢復的 DXF 來源，"
                "或按「取消」保留目前 Review。",
                parent=self.root,
            )
            if retry:
                return self._relink_paused_dxf_review()
            return None

    def _manual_read_cad_event(self):
        imported = self.read_cad_event(report_errors=True)
        if not imported and self.cad_last_error is None:
            self._set_cad_import_status("目前沒有待匯入的 CAD 事件")

    def _project_rows_by_table(self):
        return self._ensure_project_data().geometry_rows()

    def _cad_coordinate_system(self):
        state = getattr(self, "dxf_last_import_debug", None)
        if not isinstance(state, Mapping):
            return CoordinateSystem()
        coordinate = state.get("coordinate_system")
        if coordinate is None:
            return CoordinateSystem()
        if not isinstance(coordinate, Mapping):
            raise ValueError("DXF coordinate_system 格式錯誤，無法套用 CAD 事件。")
        mode = str(coordinate.get("mode", "world") or "world").strip().lower()
        try:
            origin_x = float(coordinate.get("origin_x", 0.0) or 0.0)
            origin_y = float(coordinate.get("origin_y", 0.0) or 0.0)
        except (TypeError, ValueError) as exc:
            raise ValueError("DXF local coordinate origin 格式錯誤。") from exc
        return CoordinateSystem(
            mode=mode,
            origin_x=origin_x,
            origin_y=origin_y,
            source=str(coordinate.get("source", "cad_world") or "cad_world"),
        )

    def _stage_stale_dxf_state(self, state, reason):
        if not isinstance(state, Mapping):
            return None
        staged = copy.deepcopy(dict(state))
        staged[self.DXF_BINDING_STALE_KEY] = True
        staged[self.DXF_BINDING_STALE_REASON_KEY] = str(reason)
        return staged

    @classmethod
    def _project_field_affects_dxf_binding(cls, table_name, field_name):
        return field_name in cls.DXF_BINDING_FIELDS.get(table_name, ())

    def _dxf_binding_is_stale(self):
        state = getattr(self, "dxf_last_import_debug", None)
        return bool(
            isinstance(state, dict)
            and state.get(self.DXF_BINDING_STALE_KEY, False)
        )

    def _mark_dxf_binding_stale(self, reason=""):
        state = getattr(self, "dxf_last_import_debug", None)
        if not isinstance(state, dict):
            return
        state[self.DXF_BINDING_STALE_KEY] = True
        if reason:
            state[self.DXF_BINDING_STALE_REASON_KEY] = str(reason)
        self.last_dxf_compatibility_report = None
        self.last_dxf_recovery_summary = None

    def _check_dxf_export_compatibility(self, dxf_state):
        checker = getattr(self, "dxf_compatibility_checker", None)
        if checker is None:
            checker = self._ensure_project_service().dxf_compatibility_checker
        report = checker.compare(
            dxf_state,
            dxf_state,
            self._project_rows_by_table(),
        )
        self.last_dxf_compatibility_report = report
        self._refresh_project_status_display()
        return report.compatible and not self._dxf_binding_is_stale(), report

    def _invalidate_solver_state_after_input_change(self):
        result_model = self._ensure_project_results()
        if result_model._history is not None and not result_model.plan_records:
            return
        if not result_model.result_items and result_model.persisted_payload is None:
            return
        staged = copy.deepcopy(result_model)
        staged.mark_validation_pending()
        staged.refresh_history_projection(self._ensure_project_data())
        staged.persisted_payload = staged.to_payload([])
        registry = self._ensure_solver_operation_registry()
        batch = registry.stage_invalidation_barrier("engineering_input_change")
        outcome = replace(self._current_runtime_outcome(), project_results=staged,
                          solver_memory={}, support_candidate_cache={})
        self._commit_runtime_outcome(outcome)
        errors = batch.notify()
        if errors:
            self._mark_projection_stale(errors[0])
        self._refresh_results_tree()
        if hasattr(self, "result_text"):
            self.show_result("輸入條件已變更，方案與勾選已保留；請執行結果驗證。")

    def _handle_input_data_changed(
        self,
        *,
        preserve_view=True,
        table_name=None,
        field_name=None,
        dxf_binding_changed=None,
        staged_change=None,
        had_result=False,
    ):
        if staged_change is not None:
            if staged_change.clear_solver_memory:
                self._refresh_results_tree()
                if had_result and hasattr(self, "result_text"):
                    self.show_result("輸入條件已變更，方案與勾選已保留；請執行結果驗證。")
            if staged_change.update_material_summary:
                self._update_material_summary()
            self._mark_project_dirty(staged_change.dirty_reason)
            self.update_preview(preserve_view=preserve_view)
            return
        change_plan = self._ensure_project_service().plan_input_change(
            table_name=table_name,
            field_name=field_name,
            dxf_binding_changed=dxf_binding_changed,
        )
        if change_plan.mark_dxf_binding_stale:
            self._mark_dxf_binding_stale(
                f"{table_name or 'project'}.{field_name or 'member'} 已修改"
            )
        if change_plan.invalidate_solver_results:
            self._invalidate_solver_state_after_input_change()
        if change_plan.update_material_summary:
            self._update_material_summary()
        self._mark_project_dirty(change_plan.dirty_reason)
        self.update_preview(preserve_view=preserve_view)

    def _select_input_row(self, table_name, index):
        tree = self.treeviews.get(table_name)
        if tree is None:
            return
        item_id = f"{table_name}_{index}"
        if item_id not in tree.get_children():
            return
        tree.selection_set(item_id)
        tree.focus(item_id)
        tree.see(item_id)
        if table_name == "struts":
            self._load_strut_detail(index)

    def _stage_cad_event(self, event):
        project_rows = self._project_rows_by_table()
        mapped = self.cad_event_mapper.map_command(
            event,
            project_rows,
            coordinate_system=self._cad_coordinate_system(),
        )
        table_name = mapped.table_name
        staged_project = copy.deepcopy(self._ensure_project_data())
        rows = getattr(staged_project, table_name)
        old_state = getattr(self, "dxf_last_import_debug", None)
        binding_synced = False
        binding_report = None
        validation_report = None
        member_label = {
            "walers": "圍令",
            "struts": "支撐",
            "braces": "斜撐",
        }[table_name]

        if mapped.operation == "add":
            staged_state = self._stage_stale_dxf_state(
                old_state,
                f"CAD add 已新增 {table_name}，尚無對應的 DXF binding",
            )
            rows.append(copy.deepcopy(mapped.row))
            if table_name == "struts" and staged_project.support_design_settings is not None:
                rows[-1]["Zoning"] = ""
                rows[-1]["material_spec"] = ""
            staged_project.initialize_new_member_elevation(table_name, rows[-1])
            committed_index = len(rows) - 1
        else:
            if mapped.row_index is None:
                raise ValueError(f"{member_label} update 缺少原資料列索引。")
            committed_index = mapped.row_index
            old_row = copy.deepcopy(rows[committed_index])
            linear_noop = (
                table_name in ("walers", "braces")
                and not mapped.endpoints_changed
            )
            if mapped.row == old_row or linear_noop:
                return (
                    CadEventMutationOutcome(
                        runtime_state=None,
                        table_name=table_name,
                        committed_index=committed_index,
                        committed_row=old_row,
                        no_op=True,
                    ),
                    mapped,
                    member_label,
                    False,
                )
            if self._dxf_binding_is_stale():
                binding_reason = (
                    str(
                        old_state.get(self.DXF_BINDING_STALE_REASON_KEY, "")
                        if isinstance(old_state, Mapping)
                        else ""
                    ).strip()
                    or "DXF Review state 在更新前已過期"
                )
                staged_state = self._stage_stale_dxf_state(
                    old_state,
                    binding_reason,
                )
            else:
                try:
                    staged_state, binding_synced, binding_reason = (
                        self.cad_event_mapper.stage_dxf_update_binding(
                            old_state,
                            mapped,
                            old_row,
                            event_id=event.get("event_id", ""),
                        )
                    )
                except (AttributeError, KeyError, TypeError, ValueError) as exc:
                    staged_state = None
                    binding_synced = False
                    binding_reason = f"DXF binding 無法建立：{exc}"
            if binding_synced and isinstance(staged_state, Mapping):
                staged_rows = copy.deepcopy(project_rows)
                staged_rows[table_name][committed_index] = copy.deepcopy(mapped.row)
                try:
                    checker = getattr(self, "dxf_compatibility_checker", None)
                    if checker is None:
                        checker = self._ensure_project_service().dxf_compatibility_checker
                    binding_report = checker.compare(
                        staged_state,
                        staged_state,
                        staged_rows,
                    )
                    if not binding_report.compatible:
                        binding_synced = False
                        binding_reason = "DXF compatibility check 未通過"
                except (AttributeError, KeyError, TypeError, ValueError) as exc:
                    binding_synced = False
                    binding_reason = f"DXF compatibility check 無法確認：{exc}"
            if not binding_synced:
                staged_state = self._stage_stale_dxf_state(
                    old_state,
                    binding_reason
                    or f"無法可靠同步 {member_label} DXF binding",
                )
            staged_project.replace_row(
                table_name,
                committed_index,
                mapped.row,
            )
            if table_name == 'struts':
                from bracing_optimizer.application.engineering_constraints import mark_constraint_fields_manual, CORNER_FIELDS
                geometry_changed = any(old_row.get(field) != mapped.row.get(field) for field in ('StartX', 'StartY', 'EndX', 'EndY', 'FromWaler', 'ToWaler'))
                fields = ('BeamPositions', *CORNER_FIELDS) if geometry_changed else ('BeamPositions',)
                mark_constraint_fields_manual(staged_project, str(mapped.row['StrutID']).strip(),
                    {field: mapped.row[field] for field in fields}, force=True)
            from bracing_optimizer.application.engineering_constraint_projection import rebuild_traced_constraints
            rebuild_traced_constraints(staged_project)
            validation_report = ProjectDataValidator().validate(staged_project)

        committed_row = copy.deepcopy(rows[committed_index])
        current_results = self._ensure_project_results()
        had_result = bool(
            current_results.result_items
            or current_results.persisted_payload is not None
        )
        from bracing_optimizer.application.history_input_changes import stage_history_input_change
        retained_results, _statuses, _removed = stage_history_input_change(
            self._ensure_project_data(), staged_project, current_results)
        runtime_outcome = replace(
            self._current_runtime_outcome(),
            project_data=staged_project,
            project_results=retained_results,
            solver_memory={},
            support_candidate_cache={},
            dxf_last_import_debug=staged_state,
            last_dxf_compatibility_report=(
                binding_report if binding_synced else None
            ),
            last_cad_validation_report=validation_report,
            project_dirty=True,
            project_dirty_reason="輸入資料已變更",
        )
        staged = CadEventMutationOutcome(
            runtime_state=runtime_outcome,
            table_name=table_name,
            committed_index=committed_index,
            committed_row=committed_row,
            binding_synced=binding_synced,
            binding_report=binding_report,
            validation_report=validation_report,
        )
        return staged, mapped, member_label, had_result

    def _mark_cad_ack_unresolved(self, event, error):
        self.cad_ack_unresolved_event_id = event.get("event_id")
        self.cad_ack_unresolved_event = copy.deepcopy(dict(event))
        self.cad_import_enabled = False
        variable = getattr(self, "cad_import_enabled_var", None)
        if variable is not None:
            variable.set(False)
        self._mark_projection_stale(error)
        self.cad_import_status = "CAD 事件已套用，但 ACK 尚未完成"
        self.cad_last_event = copy.deepcopy(dict(event))
        self.cad_last_error = str(error)
        try:
            self._refresh_cad_import_status()
        except Exception:
            LOGGER.exception("CAD ACK failure status projection failed")

    def _resolve_cad_ack_failure(self):
        event = getattr(self, "cad_ack_unresolved_event", None)
        if event is None:
            return True
        try:
            self.cad_event_watcher.acknowledge(event)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            self._mark_cad_ack_unresolved(event, exc)
            return False
        self.cad_ack_unresolved_event_id = None
        self.cad_ack_unresolved_event = None
        self.cad_import_enabled = True
        variable = getattr(self, "cad_import_enabled_var", None)
        if variable is not None:
            variable.set(True)
        self._set_cad_import_status("CAD ACK 已完成；可重新整理畫面後繼續。")
        if not getattr(self, "projection_stale", False):
            self._schedule_cad_event_poll()
        return True

    def _apply_cad_event(self, event):
        if self.cad_event_mapper.is_cancel_event(event):
            self.cad_event_mapper.validate_cancel_event(event)
            self.cad_event_watcher.acknowledge(event)
            self.cad_ack_unresolved_event_id = None
            self.cad_ack_unresolved_event = None
            self.cad_import_enabled = True
            self._set_cad_import_status(
                "已清除待處理的 CAD 事件；Project 資料未變更。",
                event=event,
            )
            return "control", {}

        event_id = event.get("event_id")
        unresolved_id = getattr(self, "cad_ack_unresolved_event_id", None)
        if unresolved_id is not None:
            if event_id == unresolved_id:
                return "unresolved", {}
            raise RuntimeError("請先處理 ACK 尚未完成的 CAD 事件。")
        self._ensure_mutation_allowed()
        staged, mapped, member_label, had_result = self._stage_cad_event(event)
        if staged.no_op:
            self.cad_event_watcher.acknowledge(event)
            identifier_field = self.table_columns[staged.table_name][0]
            identifier = str(
                staged.committed_row.get(identifier_field, "")
            ).strip()
            self._set_cad_import_status(
                f"{member_label} {identifier} 幾何未變更。",
                event=event,
            )
            return staged.table_name, staged.committed_row

        self._ensure_solver_operation_registry().invalidate_open_and_running(
            "cad_update"
        )
        self._commit_runtime_outcome(staged.runtime_state)
        try:
            self.cad_event_watcher.acknowledge(event)
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            self._mark_cad_ack_unresolved(event, exc)
            raise

        identifier_field = self.table_columns[staged.table_name][0]
        identifier = str(
            staged.committed_row.get(identifier_field, "")
        ).strip()
        if mapped.operation == "add":
            status = f"匯入成功：{identifier}"
        else:
            binding_ready = (
                staged.binding_synced
                and not self._dxf_binding_is_stale()
            )
            status = (
                f"已更新{member_label} {identifier}；DXF 工程線已同步"
                if binding_ready
                else f"已更新{member_label} {identifier}；DXF 圖面定位需重新確認"
            )
            notes = []
            if mapped.associated_ids_cleared:
                notes.append("柱/托梁關聯 ID 已清除")
            if mapped.corner_brace_lengths_cleared:
                notes.append("角撐長度已清除")
            if notes:
                status += "；" + "；".join(notes)
            if (
                staged.validation_report is not None
                and staged.validation_report.errors
            ):
                status += (
                    f"；Validation 發現 "
                    f"{len(staged.validation_report.errors)} 項錯誤"
                )
            status += "。"

        def project_cad_event():
            self._refresh_tree(staged.table_name)
            self._select_input_row(
                staged.table_name,
                staged.committed_index,
            )
            self._refresh_results_tree()
            self._update_material_summary()
            if had_result and hasattr(self, "result_text"):
                self.show_result("輸入條件已變更，方案與勾選已保留；請執行結果驗證。")
            self.update_preview(preserve_view=False)
            self._update_window_title()
            self._set_cad_import_status(status, event=event)

        self._project_after_commit(project_cad_event)
        return staged.table_name, staged.committed_row

    def read_cad_event(self, *, report_errors=False):
        try:
            event = self.cad_event_watcher.check_new_event()
            if event is None:
                return False
            self._apply_cad_event(event)
            return True
        except (OSError, UnicodeError, json.JSONDecodeError, ValueError) as exc:
            error_message = (
                f"{exc}\n事件仍保留；若要放棄這次事件，請在 CAD 執行 SUPCLEAR。"
            )
            self._set_cad_import_status(
                "CAD 事件匯入失敗",
                error=error_message,
            )
            if report_errors:
                messagebox.showerror(
                    "CAD 匯入失敗",
                    error_message,
                    parent=self.root,
                )
        return False

    @staticmethod
    def _main_ui_state_path():
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home())))
        return base / "SupportDistributionUV" / "main_ui_state.json"

    @classmethod
    def _load_main_ui_state(cls):
        try:
            payload = json.loads(
                cls._main_ui_state_path().read_text(encoding="utf-8")
            )
        except (OSError, ValueError, TypeError):
            return {}
        return payload if isinstance(payload, dict) else {}

    def _default_main_window_geometry(self):
        areas = _active_monitor_work_areas(self.root)
        self._main_work_areas = areas
        left, top, right, bottom = areas[0]
        available_width = max(right - left, 1)
        available_height = max(bottom - top, 1)
        width = min(1600, available_width, max(720, int(available_width * 0.90)))
        height = min(900, available_height, max(560, int(available_height * 0.90)))
        x = left + max((available_width - width) // 2, 0)
        y = top + max((available_height - height) // 2, 0)
        x_offset = f"+{x}" if x >= 0 else str(x)
        y_offset = f"+{y}" if y >= 0 else str(y)
        return f"{width}x{height}{x_offset}{y_offset}"

    def _restore_main_window_geometry(self):
        fallback = self._default_main_window_geometry()
        requested = str(self.main_ui_state.get("geometry", fallback))
        geometry = fit_window_geometry_to_work_areas(
            requested,
            fallback,
            self._main_work_areas,
        )
        try:
            self.root.geometry(geometry)
        except tk.TclError:
            self.root.geometry(fallback)
            geometry = fallback
        return geometry

    def _is_main_window_maximized(self):
        try:
            return self.root.state() == "zoomed"
        except tk.TclError:
            try:
                return bool(self.root.attributes("-zoomed"))
            except tk.TclError:
                return False

    def _set_main_window_maximized(self, maximized):
        try:
            self.root.state("zoomed" if maximized else "normal")
        except tk.TclError:
            try:
                self.root.attributes("-zoomed", bool(maximized))
            except tk.TclError:
                pass

    def _on_main_window_configure(self, event):
        if event.widget is not self.root or self._is_main_window_maximized():
            return
        geometry = self.root.geometry()
        if geometry:
            self._last_normal_geometry = geometry

    def _restore_main_paned_position(self):
        paned = getattr(self, "main_paned", None)
        if paned is None:
            return
        try:
            ratio = float(self.main_ui_state.get("main_sash_ratio", 0.60))
        except (TypeError, ValueError):
            ratio = 0.60
        ratio = min(max(ratio, 0.30), 0.80)
        try:
            width = paned.winfo_width()
            if width > 1:
                paned.sashpos(0, int(width * ratio))
        except tk.TclError:
            pass

    def _save_main_ui_state(self):
        paned = getattr(self, "main_paned", None)
        sash_ratio = 0.60
        if paned is not None:
            try:
                width = paned.winfo_width()
                if width > 1:
                    sash_ratio = paned.sashpos(0) / width
            except tk.TclError:
                pass
        payload = {
            "geometry": self._last_normal_geometry,
            "maximized": self._is_main_window_maximized(),
            "main_sash_ratio": min(max(float(sash_ratio), 0.30), 0.80),
        }
        try:
            path = self._main_ui_state_path()
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(payload, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
        except OSError:
            pass

    def _on_main_window_close(self):
        if not self._complete_active_edit_before_save():
            return
        if getattr(self, "project_dirty", False):
            decision = messagebox.askyesnocancel(
                "尚未儲存",
                "目前專案有尚未儲存的變更。\n是否先儲存再關閉？",
                parent=self.root,
            )
            if decision is None:
                return
            if decision:
                outcome = self._save_current_project()
                if outcome.status is not ProjectSaveStatus.SAVED:
                    return
        if self._cad_poll_after_id is not None:
            try:
                self.root.after_cancel(self._cad_poll_after_id)
            except tk.TclError:
                pass
            self._cad_poll_after_id = None
        self._shutdown_preview_surfaces()
        self._save_main_ui_state()
        self.root.destroy()

    def _on_tab_changed(self, event):
        if not self._guard_member_notebook_change(self.notebook, "_member_last_workspace_tab"):
            return
        self._sync_current_table_from_active_tabs()
        self._update_context_toolbar()

    def _on_engineering_tab_changed(self, _event=None):
        if not self._guard_member_notebook_change(self.engineering_notebook, "_member_last_engineering_tab"):
            return
        self._sync_current_table_from_active_tabs()
        self._update_context_toolbar()

    def _on_settings_tab_changed(self, event):
        self._sync_current_table_from_active_tabs()
        self._update_context_toolbar()

    def _on_analysis_tab_changed(self, _event=None):
        self._sync_results_footer()
        self._sync_current_table_from_active_tabs()
        self._update_context_toolbar()

    def _sync_results_footer(self):
        if not hasattr(self, "results_footer"):
            return
        selected = self.analysis_notebook.select()
        if selected in (str(self.member_results_tab), str(self.batch_results_tab)):
            self.results_footer.pack(
                side="bottom", fill="x", before=self.analysis_notebook,
            )
        else:
            self.results_footer.pack_forget()

    def _resize_results_footer(self, event):
        button_width = (
            self.result_validate_button.winfo_reqwidth()
            + self.result_details_button.winfo_reqwidth() + 30
        )
        self.result_validation_label.configure(wraplength=max(100, event.width - button_width))
        self.result_scope_label.configure(wraplength=max(100, event.width - 16))

    @staticmethod
    def _selected_notebook_text(notebook):
        if notebook is None:
            return ""
        selected_tab = notebook.select()
        return notebook.tab(selected_tab, "text") if selected_tab else ""

    def _sync_current_table_from_active_tabs(self):
        workspace = self._selected_notebook_text(getattr(self, "notebook", None))
        self.current_table = None
        if workspace == self.workspace_tab_labels["engineering"]:
            selected = self._selected_notebook_text(
                getattr(self, "engineering_notebook", None)
            )
            for table_name in ("struts", "walers", "braces"):
                if selected == self.table_tab_labels[table_name]:
                    self.current_table = table_name
                    break
        elif workspace == self.workspace_tab_labels["materials"]:
            self._sync_current_settings_table()
        return self.current_table

    def _sync_current_settings_table(self):
        notebook = getattr(self, "materials_notebook", None)
        if notebook is None:
            notebook = getattr(self, "settings_notebook", None)
        if notebook is None:
            return
        selected_tab = notebook.select()
        if not selected_tab:
            return
        selected = notebook.tab(selected_tab, "text")
        for table_name in ("material_specs", "inventory"):
            if selected == self.table_tab_labels[table_name]:
                self.current_table = table_name
                return

    def _update_context_toolbar(self):
        toolbar = getattr(self, "context_toolbar", None)
        if toolbar is None:
            return
        batch_button = getattr(self, "context_toolbar_buttons", {}).get("waler_global_solver")
        if batch_button is not None:
            batch_button.configure(text=("分區圍令配置" if self._ensure_project_data().uses_member_design
                                         else "全部圍令配置"))
        self._sync_current_table_from_active_tabs()
        selected = self._selected_notebook_text(self.notebook)
        context_name = selected
        child_notebook = None
        if selected == self.workspace_tab_labels["engineering"]:
            child_notebook = getattr(self, "engineering_notebook", None)
        elif selected == self.workspace_tab_labels["materials"]:
            child_notebook = getattr(self, "materials_notebook", None)
        elif selected == self.workspace_tab_labels["analysis"]:
            child_notebook = getattr(self, "analysis_notebook", None)
        child_name = self._selected_notebook_text(child_notebook)
        if child_name:
            context_name = f"{selected}／{child_name}"
        if hasattr(self, "context_toolbar_context_var"):
            self.context_toolbar_context_var.set(f"目前區域：{context_name}")
        actions = {
            "walers": (
                "add", "delete", "up", "down", "validate", "redraw",
                "waler_solver", "waler_global_solver"
            ),
            "struts": (
                "add", "delete", "up", "down", "validate", "redraw", "support_solver"
            ),
            "braces": (
                "add", "delete", "up", "down", "validate", "redraw"
            ),
            "material_specs": ("add", "delete", "validate"),
            "inventory": ("add", "delete", "validate"),
        }.get(self.current_table, ())
        if selected == self.workspace_tab_labels['engineering'] and self.current_table in ('walers', 'struts', 'braces'):
            settings_index = actions.index('redraw') + 1
            actions = (*actions[:settings_index], 'support_design', *actions[settings_index:])
        if (selected == self.workspace_tab_labels["engineering"]
                and self.current_table == "struts"
                and child_name == self.table_tab_labels["struts"]):
            actions = (*actions[:-1], 'single_support_solver', actions[-1])
        for button in self.context_toolbar_buttons.values():
            button.pack_forget()
        for name in actions:
            self.context_toolbar_buttons[name].pack(side="left", padx=6)

    def _toggle_execution_messages(self):
        self.execution_message_expanded = not self.execution_message_expanded
        if self.execution_message_expanded:
            self.execution_message_body.pack(fill="both", expand=True)
            self.execution_message_toggle_button.configure(text="隱藏詳細訊息 ▲")
            self.ascii_art_entry.lift()
        else:
            self.execution_message_body.pack_forget()
            self.execution_message_toggle_button.configure(text="顯示詳細訊息 ▼")

    def _load_initial_data(self):
        for table_name in (
            "walers",
            "struts",
            "braces",
            "inventory",
            "material_specs",
        ):
            self._refresh_tree(table_name)
        self._refresh_results_tree()
        self._refresh_project_case_list()

    def _refresh_tree(self, table_name):
        tree = self.treeviews[table_name]
        selected_index = None
        selection = tree.selection()
        if selection:
            selected_index = self._item_id_to_index(selection[0])
        tree.delete(*tree.get_children())
        data = getattr(self, table_name)
        display_columns = tuple(tree["columns"])
        row_columns = tuple(column for column in display_columns if column != "No")
        for index, row in enumerate(data):
            values = [index + 1] + [
                self._format_display_value(row.get(col, ""))
                for col in row_columns
            ]
            tree.insert("", "end", iid=f"{table_name}_{index}", values=values)
        if selected_index is not None and data:
            selected_index = min(selected_index, len(data) - 1)
            item_id = f"{table_name}_{selected_index}"
            tree.selection_set(item_id)
            tree.focus(item_id)
        if table_name == "struts":
            self._on_strut_tree_select()
            if hasattr(self, "context_toolbar_buttons"):
                self._update_context_toolbar()
        elif table_name in ("walers", "braces"):
            self._on_geometry_tree_select(table_name)
        self._mark_member_draft_row()
        if table_name == "inventory":
            self._update_material_summary()
        self._render_engineering_problems()

    @staticmethod
    def _format_display_value(value):
        if value is None:
            return ""
        return str(value)

    def _parse_position_list(self, value):
        from bracing_optimizer.application.project_validation import parse_position_list
        return parse_position_list(value)

    def _table_label(self, table_name):
        return self.table_tab_labels.get(table_name, table_name)

    def _field_label(self, table_name, field_name):
        return self.table_column_labels.get(table_name, {}).get(field_name, field_name)

    def _material_spec_options(self, usage):
        options = []
        seen = set()
        for row in self.material_specs:
            if str(row.get("Usage", "") or "").strip() != usage:
                continue
            spec = str(row.get("Spec", "") or "").strip()
            key = spec.casefold()
            if spec and key not in seen:
                options.append(spec)
                seen.add(key)
        return options

    @staticmethod
    def _material_spec_reference_text(references):
        def values(name):
            if isinstance(references, Mapping):
                return references.get(name, ())
            return getattr(references, name, ())

        return (
            f"庫存：{len(values('inventory'))} 筆\n"
            f"圍令：{len(values('walers'))} 筆\n"
            f"支撐：{len(values('struts'))} 筆"
            + (f"\n構件型式：{len(values('forms'))} 筆" if values('forms') else "")
        )

    @staticmethod
    def _is_required_rc_spec(row):
        return (
            str(row.get("Usage", "") or "").strip() == REQUIRED_RC_SPEC["Usage"]
            and str(row.get("Spec", "") or "").strip().upper() == "RC"
        )

    def _ensure_material_spec_editing(self):
        service = self.__dict__.get("_material_spec_editing")
        if service is None:
            service = MaterialSpecEditing(
                self._ensure_project_service().plan_input_change
            )
            self._material_spec_editing = service
        return service

    def _show_material_spec_edit_error(self, outcome):
        code = outcome.error_code
        values = dict(outcome.display_args)
        usage = str(values.get("usage", "") or "")
        spec = str(values.get("spec", "") or "")
        if code in {
            MaterialSpecEditError.INVALID_ROW,
            MaterialSpecEditError.STALE_REQUEST,
            MaterialSpecEditError.INVALID_FIELD,
        }:
            messagebox.showwarning(
                "輸入錯誤",
                "材料規格資料已變更或無法識別，請重新操作。 已保留原值。",
                parent=self.root,
            )
            return
        if code == MaterialSpecEditError.REQUIRED_SPEC_LOCKED:
            if values.get("operation") == MaterialSpecEditOperation.DELETE.value:
                messagebox.showwarning(
                    "不可刪除",
                    "圍令規格 RC 為必要施工規格，不可刪除。",
                    parent=self.root,
                )
            else:
                messagebox.showinfo(
                    "必要規格",
                    "圍令規格 RC 為必要施工規格，不可修改或刪除。",
                    parent=self.root,
                )
            return
        if code == MaterialSpecEditError.BLANK_SPEC:
            messagebox.showwarning(
                "材料規格不可空白",
                "既有材料規格不可改為空白。",
                parent=self.root,
            )
            return
        if code == MaterialSpecEditError.DUPLICATE_SPEC:
            messagebox.showwarning(
                "規格重複",
                f"{usage}的材料規格「{spec}」已存在。",
                parent=self.root,
            )
            return
        if code == MaterialSpecEditError.REFERENCED_USAGE_LOCKED:
            messagebox.showwarning(
                "用途不可變更",
                (
                    f"材料規格「{spec}」仍被使用，不可直接變更用途。\n\n"
                    f"{self._material_spec_reference_text(outcome.references)}\n\n"
                    "請先移除或更換引用。"
                ),
                parent=self.root,
            )
            return
        if code == MaterialSpecEditError.REFERENCED_DELETE_BLOCKED:
            messagebox.showwarning(
                "材料規格仍被使用",
                (
                    f"材料規格「{spec}」仍被使用。\n\n"
                    f"{self._material_spec_reference_text(outcome.references)}\n\n"
                    "請先移除或更換引用後再刪除。"
                ),
                parent=self.root,
            )
            return
        messagebox.showwarning(
            "輸入錯誤",
            "材料規格無法更新，已保留原值。",
            parent=self.root,
        )

    def _adopt_material_spec_edit(
        self,
        outcome,
        *,
        field_name=None,
        preserve_view=True,
        refresh_material_specs=True,
    ):
        self._ensure_mutation_allowed()
        previous_results = self._ensure_project_results()
        had_result = (
            bool(previous_results.result_items)
            or previous_results.persisted_payload is not None
        )
        staged_solver_memory = (
            {}
            if outcome.clear_solver_memory
            else copy.deepcopy(getattr(self, "solver_memory", {}))
        )
        staged_support_cache = (
            {}
            if outcome.clear_support_candidate_cache
            else copy.deepcopy(getattr(self, "support_candidate_cache", {}))
        )
        runtime_outcome = replace(
            self._current_runtime_outcome(),
            project_data=outcome.project_data,
            project_results=outcome.project_results,
            solver_memory=staged_solver_memory,
            support_candidate_cache=staged_support_cache,
            project_dirty=True,
            project_dirty_reason=outcome.dirty_reason,
        )
        self._commit_runtime_outcome(runtime_outcome)

        def project_material_edit():
            for changed_table in outcome.changed_tables:
                if (
                    changed_table == "material_specs"
                    and not refresh_material_specs
                ):
                    continue
                self._refresh_tree(changed_table)
            if outcome.clear_solver_memory:
                self._refresh_results_tree()
                if had_result and hasattr(self, "result_text"):
                    self.show_result("輸入條件已變更，方案與勾選已保留；請執行結果驗證。")
            if outcome.update_material_summary:
                self._update_material_summary()
            self.update_preview(preserve_view=preserve_view)
            self._update_window_title()

        self._project_after_commit(project_material_edit)

    def _cell_editor_options(self, table_name, column, index):
        """Return (choices, state) for table cells with controlled values."""

        if table_name in ('walers', 'struts') and column == 'material_spec' and self._ensure_project_data().uses_member_design:
            return None, 'disabled'
        if table_name == "struts" and self._ensure_project_data().support_design_settings is not None:
            if column == "Zoning":
                return ("", *(zone.name for zone in self._ensure_project_data().support_design_settings.zones)), "readonly"
            if column == "material_spec":
                return None, "disabled"

        if table_name == "material_specs" and column == "Usage":
            return ("支撐", "圍令", "斜撐", "角撐", "托梁"), "readonly"
        if table_name == "inventory" and column == "Usage":
            return ("支撐", "圍令"), "readonly"
        if table_name == "inventory" and column == "Spec":
            usage = str(self.inventory[index].get("Usage", "") or "").strip()
            return ("", *self._material_spec_options(usage)), "readonly"
        if column == "material_spec" and table_name in ("walers", "struts"):
            usage = "圍令" if table_name == "walers" else "支撐"
            return ("", *self._material_spec_options(usage)), "readonly"
        return None, "normal"

    def _on_tree_double_click(self, event):
        tree = event.widget
        row_id = tree.identify_row(event.y)
        column_id = tree.identify_column(event.x)
        if not row_id or not column_id:
            return

        column = self._tree_column_key(tree, column_id)
        if column in (None, "No"):
            return
        table_name = self._get_table_name_by_tree(tree)
        index = self._item_id_to_index(row_id)
        if table_name is None or index is None:
            return
        self._begin_cell_edit(table_name, index, column, row_id=row_id)

    def _begin_cell_edit(self, table_name, index, column, *, row_id=None):
        """Open the shared in-place editor for mouse and programmatic use."""

        if table_name == "struts" and column == "material_spec" and self._ensure_project_data().support_design_settings is not None:
            return False

        tree = self.treeviews.get(table_name)
        rows = getattr(self, table_name, None)
        if tree is None or rows is None or not (0 <= index < len(rows)):
            return False
        if column in (None, "No"):
            return False
        if table_name in GEOMETRY_TABLES:
            active = getattr(self, "editing_context", None)
            if active and not self._complete_cell_edit(*active, preserve_editor_on_failure=True):
                return False
            if self._ensure_member_draft(table_name, index) is None:
                return False
            if table_name == "struts":
                self._load_strut_detail(index)
            else:
                self._load_geometry_detail(table_name, index)
        if table_name == "struts" and column in ("JackCount", "TargetJackRegions"):
            self._open_strut_jack_settings(index)
            return True
        if table_name == "struts" and column == "RequiredJoints":
            self._load_strut_detail(index)
            self.required_joint_widgets[0][0].focus_set()
            return True
        row_id = row_id or f"{table_name}_{index}"
        if (
            table_name == "material_specs"
            and self._is_required_rc_spec(self.material_specs[index])
            and column in ("Usage", "Spec")
        ):
            messagebox.showinfo(
                "必要規格",
                "圍令規格 RC 為必要施工規格，不可修改或刪除。",
                parent=self.root,
            )
            return False
        tree.see(row_id)
        tree.update_idletasks()
        bbox = tree.bbox(row_id, column)
        if not bbox:
            return False

        x, y, width, height = bbox
        current_value = tree.set(row_id, column)
        if table_name in GEOMETRY_TABLES:
            current_value = self._format_display_value(self._member_draft.values.get(column, ""))

        if self.editing_entry is not None:
            self.editing_entry.destroy()
            self.editing_context = None

        combobox_values, combobox_state = self._cell_editor_options(
            table_name,
            column,
            index,
        )

        if combobox_values is None:
            entry = tk.Entry(tree)
            entry.insert(0, current_value)
        else:
            entry = ttk.Combobox(
                tree,
                values=combobox_values,
                state=combobox_state,
            )
            entry.set(current_value)
        entry.place(x=x, y=y, width=width, height=height)
        entry.focus_set()

        def save_edit(event=None):
            automatic = event is not None and event.type == tk.EventType.FocusOut
            self._finish_edit(tree, row_id, column, entry, automatic=automatic)

        entry.bind("<Return>", save_edit)
        if table_name in GEOMETRY_TABLES:
            entry.bind("<Escape>", lambda _event: self._cancel_engineering_draft())
        if isinstance(entry, ttk.Combobox):
            entry.bind("<<ComboboxSelected>>", save_edit)
        entry.bind("<FocusOut>", save_edit)
        self.editing_entry = entry
        self.editing_context = (tree, row_id, column, entry)
        return True

    def _finish_edit(self, tree, row_id, column, entry_widget, *, automatic=False):
        if getattr(self, "_pending_engineering_edit", False):
            return False
        try:
            return self._complete_cell_edit(
                tree,
                row_id,
                column,
                entry_widget,
                preserve_editor_on_failure=False,
                automatic=automatic,
            )
        except Exception:
            self._close_cell_editor(entry_widget)
            raise

    def _complete_active_edit_before_save(self):
        if getattr(self, "_pending_engineering_edit", False):
            return False
        entry = getattr(self, "editing_entry", None)
        if entry is not None:
            context = getattr(self, "editing_context", None)
            if context is None or len(context) != 4 or context[3] is not entry:
                return False
            if not self._complete_cell_edit(*context, preserve_editor_on_failure=True):
                return False
        return self._resolve_pending_engineering_draft()

    def _close_cell_editor(self, entry_widget):
        try:
            if entry_widget.winfo_exists():
                entry_widget.destroy()
        finally:
            if getattr(self, "editing_entry", None) is entry_widget:
                self.editing_entry = None
                self.editing_context = None

    def _complete_cell_edit(
        self,
        tree,
        row_id,
        column,
        entry_widget,
        *,
        preserve_editor_on_failure,
        automatic=False,
    ):
        if not entry_widget.winfo_exists():
            self._close_cell_editor(entry_widget)
            return True
        new_value = entry_widget.get().strip()

        def abort():
            if not preserve_editor_on_failure:
                self._close_cell_editor(entry_widget)
            return False

        def complete():
            self._close_cell_editor(entry_widget)
            return True

        table_name = self._get_table_name_by_tree(tree)
        if table_name is None:
            return abort()

        index = self._item_id_to_index(row_id)
        if index is None:
            return abort()

        rows = getattr(self, table_name)
        project_field_committed = table_name in GEOMETRY_TABLES
        if project_field_committed:
            if not self._stage_member_inline(table_name, index, column, new_value):
                return False
            return complete()
        value = self._parse_cell_value(table_name, column, new_value)
        old_value = rows[index].get(column, "")
        if value == old_value:
            return complete()

        if table_name == "material_specs":
            row = self.material_specs[index]
            old_usage = str(row.get("Usage", "") or "").strip()
            old_spec = str(row.get("Spec", "") or "").strip()
            request = MaterialSpecEditRequest(
                operation=MaterialSpecEditOperation.EDIT,
                row_index=index,
                expected_usage=old_usage,
                expected_spec=old_spec,
                field_name=column,
                proposed_value=value,
            )
            outcome = self._ensure_material_spec_editing().stage(
                self._ensure_project_data(),
                self._ensure_project_results(),
                request,
            )
            if outcome.status == MaterialSpecEditStatus.CONFIRMATION_REQUIRED:
                confirmed = messagebox.askyesno(
                    "同步更新材料規格",
                    (
                        f"材料規格「{old_spec}」目前正在被引用。\n\n"
                        f"{self._material_spec_reference_text(outcome.references)}\n\n"
                        f"是否同步更新為「{value}」？"
                    ),
                    parent=self.root,
                )
                if not confirmed:
                    return abort()
                outcome = self._ensure_material_spec_editing().stage(
                    self._ensure_project_data(),
                    self._ensure_project_results(),
                    replace(
                        request,
                        allow_reference_sync=True,
                        expected_references=outcome.references,
                    ),
                )
            if outcome.status == MaterialSpecEditStatus.REJECTED:
                self._show_material_spec_edit_error(outcome)
                return abort()
            if outcome.status == MaterialSpecEditStatus.NO_OP:
                return complete()
            if outcome.status != MaterialSpecEditStatus.STAGED:
                self._show_material_spec_edit_error(outcome)
                return abort()
            self._adopt_material_spec_edit(
                outcome,
                field_name=column,
                preserve_view=True,
                refresh_material_specs=False,
            )
            tree.set(row_id, column, self._format_display_value(value))
            return complete()

        if not project_field_committed:
            rows[index][column] = value
        tree_columns = (
            tuple(tree["columns"])
            if hasattr(tree, "__getitem__")
            else tuple(
                getattr(self, "table_columns", self.TABLE_COLUMNS).get(
                    table_name,
                    (),
                )
            )
        )
        if column in tree_columns:
            tree.set(row_id, column, self._format_display_value(value))
        if table_name == "inventory":
            if column == "Usage":
                current_spec = str(rows[index].get("Spec", "") or "").strip()
                if (
                    current_spec
                    and not any(
                        material_spec_key(value, option)
                        == material_spec_key(value, current_spec)
                        for option in self._material_spec_options(value)
                    )
                ):
                    rows[index]["Spec"] = ""
                    tree.set(row_id, "Spec", "")
            self._update_material_summary()
        if not project_field_committed:
            self._handle_input_data_changed(
                preserve_view=True,
                table_name=table_name,
                field_name=column,
            )
        if table_name == "struts" and index == getattr(self, "selected_strut_index", None):
            self._load_strut_detail(index)
            self._sync_preview_to_strut_selection(index)
        elif table_name in ("walers", "braces"):
            if index == getattr(self, "selected_geometry_indices", {}).get(table_name):
                self._load_geometry_detail(table_name, index)
            kind = "waler" if table_name == "walers" else "brace"
            self._sync_preview_to_geometry_selection(table_name, kind, index)
        return complete()

    def _item_id_to_index(self, item_id):
        try:
            return int(str(item_id).rsplit("_", 1)[1])
        except (IndexError, ValueError):
            return None

    def _get_table_name_by_tree(self, tree_widget):
        for name, tree in self.treeviews.items():
            if tree is tree_widget:
                return name
        return None

    def _parse_cell_value(self, table_name, column, value):
        if value == "":
            return ""

        if table_name == "struts" and column in ("BeamPositions", "ColumnPositions"):
            return value.replace("，", ",")

        if column in self.numeric_columns.get(table_name, []):
            try:
                number = float(value)
                if number.is_integer():
                    return int(number)
                return number
            except ValueError:
                return value

        return value

    def add_row(self):
        if not self._complete_active_edit_before_save():
            return
        self._member_draft = None
        table_name = self.current_table
        if table_name not in self.table_columns:
            return
        new_row = {col: "" for col in self.table_columns[table_name]}
        if table_name == "struts":
            new_row["JackCount"] = 1
            new_row["TargetJackRegions"] = [2]
            from bracing_optimizer.domain.support_required_joints import empty_required_joint_data
            new_row["RequiredJoints"] = empty_required_joint_data()
        elif table_name == "material_specs":
            new_row["Usage"] = "支撐"
        elif table_name == "inventory":
            new_row["Usage"] = "支撐"
        getattr(self, table_name).append(new_row)
        self._ensure_project_data().initialize_new_member_elevation(table_name, new_row)
        self._refresh_tree(table_name)
        new_index = len(getattr(self, table_name)) - 1
        self._select_input_row(table_name, new_index)
        self._handle_input_data_changed(preserve_view=True, table_name=table_name)
        if table_name == "material_specs":
            def edit_new_material_spec():
                self._begin_cell_edit(
                    "material_specs",
                    new_index,
                    "Spec",
                )

            self.root.after_idle(edit_new_material_spec)

    def delete_row(self):
        if not self._complete_active_edit_before_save():
            return
        self._member_draft = None
        table_name = self.current_table
        if table_name not in self.treeviews:
            return
        tree = self.treeviews[table_name]
        selection = tree.selection()
        if not selection:
            messagebox.showwarning("刪除列", "請先選取要刪除的列。")
            return

        index = self._item_id_to_index(selection[0])
        if index is None:
            return

        if table_name == "material_specs":
            if 0 <= index < len(self.material_specs):
                row = self.material_specs[index]
                usage = str(row.get("Usage", "") or "").strip()
                spec = str(row.get("Spec", "") or "").strip()
            else:
                usage = ""
                spec = ""
            outcome = self._ensure_material_spec_editing().stage(
                self._ensure_project_data(),
                self._ensure_project_results(),
                MaterialSpecEditRequest(
                    operation=MaterialSpecEditOperation.DELETE,
                    row_index=index,
                    expected_usage=usage,
                    expected_spec=spec,
                ),
            )
            if outcome.status == MaterialSpecEditStatus.REJECTED:
                self._show_material_spec_edit_error(outcome)
                return
            if outcome.status != MaterialSpecEditStatus.STAGED:
                return
            self._adopt_material_spec_edit(
                outcome,
                preserve_view=True,
            )
            return

        rows = getattr(self, table_name)
        if table_name in GEOMETRY_TABLES:
            return self._delete_engineering_member(table_name, index)
        rows.pop(index)
        self._refresh_tree(table_name)
        self._handle_input_data_changed(
            preserve_view=True,
            table_name=table_name,
            dxf_binding_changed=table_name in GEOMETRY_TABLES,
        )

    def _delete_engineering_member(self, table_name, index):
        from bracing_optimizer.application.history_input_changes import prepare_member_deletion, deletion_token
        self._ensure_mutation_allowed()
        field = {"walers": "WalerID", "struts": "StrutID", "braces": "BraceID"}[table_name]
        identifier = self._ensure_project_data().rows(table_name)[index][field]
        while True:
            prepared = prepare_member_deletion(self._ensure_project_data(), self._ensure_project_results(), table_name, identifier)
            registry = self._ensure_solver_operation_registry()
            if not prepared.has_result_effects and registry.has_current_snapshots():
                raise ValueError("請先關閉 Solver 視窗，再刪除構件。")
            message = (f"刪除構件 {identifier}？\n"
                       + f"將刪除該構件全部 {len(prepared.removed_plans)} 個歷史方案（人工 {prepared.manual_count} 個，包含未勾選方案）。\n"
                       + "其他構件的方案會保留並標待驗證。")
            if not self._confirm_engineering_impact(message):
                return False
            if deletion_token(self._ensure_project_data(), self._ensure_project_results(), table_name, identifier) != prepared.token:
                continue
            staged_dxf = self._stage_stale_dxf_state(getattr(self, "dxf_last_import_debug", None), f"{identifier} 已刪除")
            outcome = replace(self._current_runtime_outcome(), project_data=prepared.project_data,
                project_results=prepared.project_results,
                solver_memory={} if prepared.has_result_effects else getattr(self, "solver_memory", {}),
                support_candidate_cache={} if prepared.has_result_effects else getattr(self, "support_candidate_cache", {}),
                dxf_last_import_debug=staged_dxf, last_dxf_compatibility_report=None,
                last_dxf_recovery_summary=None, project_dirty=True, project_dirty_reason="工程構件已刪除")
            batch = registry.stage_invalidation_barrier("engineering_input_change") if prepared.has_result_effects else None
            self._commit_runtime_outcome(outcome)
            errors = batch.notify() if batch is not None else ()
            if errors:
                self._mark_projection_stale(errors[0])
            def refresh():
                self._refresh_tree(table_name)
                self._refresh_results_tree()
                self._update_material_summary()
                self.update_preview(preserve_view=True)
                self._update_window_title()
            self._project_after_commit(refresh)
            return True

    def _move_current_table_row(self, direction):
        if not self._complete_active_edit_before_save():
            return
        self._member_draft = None
        if self.current_table not in ("walers", "struts", "braces"):
            return

        tree = self.treeviews.get(self.current_table)
        if tree is None:
            return
        data_list = getattr(self, self.current_table, None)
        if data_list is None:
            return

        moved_index = self.move_selected_row(tree, data_list, direction)
        if moved_index is None:
            return

        self._refresh_tree(self.current_table)

        moved_item_id = f"{self.current_table}_{moved_index}"
        if moved_item_id in tree.get_children():
            tree.selection_set(moved_item_id)
            tree.focus(moved_item_id)
            tree.see(moved_item_id)

        self._handle_input_data_changed(preserve_view=True, table_name=self.current_table)

    def move_selected_row(self, tree, data_list, direction):
        selection = tree.selection()
        if not selection:
            return None

        index = self._item_id_to_index(selection[0])
        if index is None:
            return None

        target_index = index + direction
        if target_index < 0 or target_index >= len(data_list):
            return None

        data_list[index], data_list[target_index] = data_list[target_index], data_list[index]
        return target_index

    def validate_data(self):
        if not self._complete_engineering_edits_before_solver():
            return False
        self._clear_error_tags()
        checked = self._current_project_check()
        report = checked.basic

        tagged_rows = set()
        for issue in report.errors:
            key = (issue.table, issue.row_index)
            if key not in tagged_rows and issue.row_index > 0:
                self._tag_error_row(issue.table, issue.row_index - 1)
                tagged_rows.add(key)

        def report_lines(title, issues):
            lines = [title]
            for issue in issues:
                if issue.table:
                    lines.append(
                        f"{self._table_label(issue.table)} "
                        f"第 {issue.row_index} 列：{issue.message}"
                    )
                else:
                    lines.append(issue.message)
            return lines

        if report.errors:
            messages = report_lines("【錯誤】", report.errors)
            if report.warnings:
                messages.extend(["", *report_lines("【警告】", report.warnings)])
            messagebox.showerror("驗證失敗", "\n".join(messages))
            return False
        readiness = checked.preparation
        if report.warnings or readiness:
            messages = ["基本資料皆通過驗證。"]
            if report.warnings:
                messages.extend(["", *report_lines("【警告】", report.warnings)])
            if readiness:
                messages.extend(["", "【求解準備】下列操作尚未就緒，不代表全部計算可執行：",
                                 *(f"{item.issue.message}（影響 {item.scope_label}）" for item in readiness)])
            messagebox.showwarning("驗證完成", "\n".join(messages))
            return True
        messagebox.showinfo("驗證成功", "所有基本資料皆通過驗證。")
        return True

    def _current_project_check(self) -> ProjectCheckReport:
        report = check_project(self._ensure_project_data(), validator=ProjectDataValidator(field_label=self._field_label))
        self._publish_project_problems(report)
        return report

    def _check_calculation_basics(self) -> bool:
        checked = self._current_project_check()
        if checked.basic_valid:
            return True
        self._clear_error_tags()
        for issue in checked.basic.errors:
            if issue.row_index > 0:
                self._tag_error_row(issue.table, issue.row_index - 1)
        self._render_engineering_problems()
        messagebox.showerror("驗證失敗", "【錯誤：阻擋全部計算】\n" + "\n".join(
            f"{self._table_label(issue.table)} 第 {issue.row_index} 列：{issue.message}"
            for issue in checked.basic.errors))
        return False

    def _check_calculation_preparation(self, operation: CalculationOperation, target: str = "") -> bool:
        # Target selection/confirmation can dispatch external callbacks. Never
        # carry a previous successful verdict across those modal boundaries.
        checked = self._current_project_check()
        blockers = checked.blockers(operation, target)
        if not blockers:
            return True
        message = "無法開始本次計算：\n" + "\n".join(issue.message for issue in blockers)
        self.show_result(message)
        if operation == CalculationOperation.SINGLE_SUPPORT:
            messagebox.showwarning("無法開始單支支撐配置", message, parent=self.root)
        return False

    def _clear_error_tags(self):
        for tree in self.treeviews.values():
            for item in tree.get_children():
                tree.item(item, tags=tuple(tag for tag in tree.item(item, "tags")
                                          if tag not in ("error", "engineering_error", "engineering_warning")))

    def _tag_error_row(self, table_name, index):
        tree = self.treeviews[table_name]
        item_id = f"{table_name}_{index}"
        if item_id in tree.get_children():
            tags = tuple(tag for tag in tree.item(item_id, "tags") if tag not in ("error", "engineering_error"))
            tree.tag_configure("engineering_error", background="#ffdddd")
            tree.item(item_id, tags=("engineering_error", *tags))

    def _waler_coords(self, waler_row):
        x1 = self._to_number(waler_row.get("StartX"))
        y1 = self._to_number(waler_row.get("StartY"))
        x2 = self._to_number(waler_row.get("EndX"))
        y2 = self._to_number(waler_row.get("EndY"))
        if None in (x1, y1, x2, y2):
            return None
        if not self._line_length_positive(x1, y1, x2, y2):
            return None
        return x1, y1, x2, y2

    def _to_number(self, value):
        if isinstance(value, (int, float)):
            return value
        if value is None:
            return None
        text = str(value).strip()
        if text == "":
            return None
        try:
            number = float(text)
            return int(number) if number.is_integer() else number
        except ValueError:
            return None

    @staticmethod
    def _line_length(x1, y1, x2, y2):
        return math.hypot(x2 - x1, y2 - y1)

    @staticmethod
    def _line_length_positive(x1, y1, x2, y2):
        return math.hypot(x2 - x1, y2 - y1) > 0

    @staticmethod
    def _readable_line_angle(start_x, start_y, end_x, end_y):
        angle = math.degrees(math.atan2(end_y - start_y, end_x - start_x))
        if angle > 90:
            angle -= 180
        elif angle < -90:
            angle += 180
        return angle

    def _draw_segment_length_label(
        self,
        start_x,
        start_y,
        end_x,
        end_y,
        length,
        color,
        fontsize=8,
        zorder=11,
        *,
        ax=None,
    ):
        if ax is None:
            surface = self._resolve_preview_surface()
            if surface is None:
                return None
            ax = surface.ax
        center_x = (start_x + end_x) / 2
        center_y = (start_y + end_y) / 2
        angle = self._readable_line_angle(start_x, start_y, end_x, end_y)
        return ax.annotate(
            f"{length:g}",
            (center_x, center_y),
            xytext=(0, -14),
            textcoords="offset points",
            color=color,
            fontsize=fontsize,
            fontweight="bold",
            horizontalalignment="center",
            verticalalignment="top",
            rotation=angle,
            rotation_mode="anchor",
            bbox={
                "facecolor": "white",
                "alpha": 0.78,
                "edgecolor": "none",
                "pad": 1.2,
            },
            zorder=zorder,
        )

    def _waler_direction_unit(self, waler_row):
        coords = self._waler_coords(waler_row)
        if coords is None:
            return None
        x1, y1, x2, y2 = coords
        length = math.hypot(x2 - x1, y2 - y1)
        if length <= 0:
            return None
        return (x2 - x1) / length, (y2 - y1) / length

    def _draw_strut_angle_brace(
        self,
        strut_start_x,
        strut_start_y,
        strut_end_x,
        strut_end_y,
        from_start_endpoint,
        waler_row,
        length,
        toward_start,
        plotted_labels,
        all_x,
        all_y,
        *,
        ax=None,
    ):
        if ax is None:
            surface = self._resolve_preview_surface()
            if surface is None:
                return
            ax = surface.ax
        if length is None or length <= 0:
            return
        waler_unit = self._waler_direction_unit(waler_row)
        if waler_unit is None:
            return

        strut_dx = strut_end_x - strut_start_x
        strut_dy = strut_end_y - strut_start_y
        strut_length = math.hypot(strut_dx, strut_dy)
        if strut_length <= 0:
            return

        strut_ux = strut_dx / strut_length
        strut_uy = strut_dy / strut_length
        inset = min(1500, strut_length)
        if from_start_endpoint:
            waler_base_x = strut_start_x
            waler_base_y = strut_start_y
            support_x = strut_start_x + strut_ux * inset
            support_y = strut_start_y + strut_uy * inset
        else:
            waler_base_x = strut_end_x
            waler_base_y = strut_end_y
            support_x = strut_end_x - strut_ux * inset
            support_y = strut_end_y - strut_uy * inset

        waler_ux, waler_uy = waler_unit
        direction = -1 if toward_start else 1
        waler_x = waler_base_x + waler_ux * direction * length
        waler_y = waler_base_y + waler_uy * direction * length
        ax.plot(
            [support_x, waler_x],
            [support_y, waler_y],
            color="#1565c0",
            linewidth=2.1,
            solid_capstyle="round",
            label="角撐" if "角撐" not in plotted_labels else None,
            zorder=5,
        )
        plotted_labels.add("角撐")
        all_x.extend([support_x, waler_x])
        all_y.extend([support_y, waler_y])

    def update_preview(self, preserve_view=False):
        self._note_preview_projection_change()
        mode = getattr(
            self,
            "_preview_host_mode",
            self.PREVIEW_EMBEDDED_ACTIVE,
        )
        if mode in {
            self.PREVIEW_POPOUT_STAGING,
            self.PREVIEW_EMBEDDED_STAGING,
        }:
            self._preview_pending_refresh = True
            return
        if mode in {self.PREVIEW_RECOVERY_PLACEHOLDER, self.PREVIEW_CLOSING}:
            return
        surface = self._resolve_preview_surface()
        if surface is None:
            return
        try:
            self._render_preview_surface(
                surface,
                preserve_view=preserve_view,
                clear_missing=True,
            )
        except Exception as exc:
            if mode == self.PREVIEW_POPOUT_ACTIVE:
                self._handle_preview_popout_failure(exc, surface)
                return
            raise

    def _render_preview_surface(
        self,
        surface,
        *,
        preserve_view,
        allow_inactive=False,
        clear_missing=None,
    ):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None or resolved.disposed:
            return
        if resolved.interactive and not resolved.active and not allow_inactive:
            return
        ax = resolved.ax
        canvas = resolved.canvas
        toolbar = resolved.toolbar
        if ax is None or canvas is None:
            raise RuntimeError("Preview surface resources are unavailable")
        self._cancel_preview_scroll_redraw(resolved)
        self._end_preview_interaction(redraw=False, surface=resolved)
        resolved.interaction.end_pan()
        resolved.pan_pixels_per_data = None
        preserved_xlim = None
        preserved_ylim = None
        if preserve_view:
            try:
                preserved_xlim = tuple(ax.get_xlim())
                preserved_ylim = tuple(ax.get_ylim())
            except Exception:
                preserved_xlim = None
                preserved_ylim = None

        ax.clear()
        resolved.selection_targets.clear()
        resolved.selection_overlay.clear()
        ax.set_title("開挖支撐系統輸入預覽")
        ax.set_xlabel("X")
        ax.set_ylabel("Y")
        ax.grid(True)
        ax.set_aspect("equal", adjustable="box")
        ax.format_coord = self._format_preview_coordinates

        legend_handles = []
        plotted_labels = set()

        all_x = []
        all_y = []
        waler_by_id = {
            str(row.get("WalerID", "")).strip(): row
            for row in self.walers
            if str(row.get("WalerID", "")).strip()
        }

        for row_index, row in enumerate(self.walers):
            x1 = self._to_number(row.get("StartX"))
            y1 = self._to_number(row.get("StartY"))
            x2 = self._to_number(row.get("EndX"))
            y2 = self._to_number(row.get("EndY"))
            if None in (x1, y1, x2, y2):
                continue
            ax.plot([x1, x2], [y1, y2], color="black", linewidth=3, label="圍令" if "圍令" not in plotted_labels else None)
            waler_id = str(row.get("WalerID", "") or f"W{row_index + 1}")
            self._register_preview_segment(
                "waler",
                waler_id,
                (x1, y1),
                (x2, y2),
                table_name="walers",
                row_index=row_index,
                surface=resolved,
            )
            plotted_labels.add("圍令")
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            ax.text(mid_x, mid_y, str(row.get("WalerID", "")), color="black", fontsize=9, verticalalignment="center", horizontalalignment="center")
            all_x.extend([x1, x2])
            all_y.extend([y1, y2])

        beam_x = []
        beam_y = []
        column_x = []
        column_y = []
        for row_index, row in enumerate(self.struts):
            x1 = self._to_number(row.get("StartX"))
            y1 = self._to_number(row.get("StartY"))
            x2 = self._to_number(row.get("EndX"))
            y2 = self._to_number(row.get("EndY"))
            if None in (x1, y1, x2, y2):
                continue
            ax.plot([x1, x2], [y1, y2], color="black", linewidth=3, label="支撐" if "支撐" not in plotted_labels else None)
            strut_id = str(row.get("StrutID", "") or f"S{row_index + 1}")
            self._register_preview_segment(
                "strut",
                strut_id,
                (x1, y1),
                (x2, y2),
                table_name="struts",
                row_index=row_index,
                surface=resolved,
            )
            plotted_labels.add("支撐")
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            ax.text(mid_x, mid_y, str(row.get("StrutID", "")), color="black", fontsize=9, verticalalignment="bottom", horizontalalignment="center")
            all_x.extend([x1, x2])
            all_y.extend([y1, y2])

            length = self._line_length(x1, y1, x2, y2)
            beam_positions, _ = self._parse_position_list(row.get("BeamPositions", ""))
            column_positions, _ = self._parse_position_list(row.get("ColumnPositions", ""))
            for positions, point_x, point_y, color, label_name in [
                (beam_positions, beam_x, beam_y, "purple", "Bm"),
                (column_positions, column_x, column_y, "green", "C"),
            ]:
                for station_num in positions:
                    if length <= 0 or not (0 <= station_num <= length):
                        continue
                    point = point_on_line_by_station(x1, y1, x2, y2, station_num)
                    if point is None:
                        continue
                    px, py = point
                    point_x.append(px)
                    point_y.append(py)
                    point_kind = "beam" if label_name == "Bm" else "column"
                    self._register_preview_point(
                        point_kind,
                        f"{strut_id}@{station_num:g}",
                        (px, py),
                        table_name="struts",
                        row_index=row_index,
                        surface=resolved,
                    )
                    ax.text(px, py, label_name, color=color, fontsize=8, verticalalignment="bottom", horizontalalignment="left")
                    all_x.append(px)
                    all_y.append(py)

            from_waler = str(row.get("FromWaler", "") or "").strip()
            to_waler = str(row.get("ToWaler", "") or "").strip()
            if from_waler in waler_by_id:
                self._draw_strut_angle_brace(
                    x1,
                    y1,
                    x2,
                    y2,
                    True,
                    waler_by_id[from_waler],
                    self._to_number(row.get("FromBraceToWalerStartLen")),
                    True,
                    plotted_labels,
                    all_x,
                    all_y,
                    ax=ax,
                )
                self._draw_strut_angle_brace(
                    x1,
                    y1,
                    x2,
                    y2,
                    True,
                    waler_by_id[from_waler],
                    self._to_number(row.get("FromBraceToWalerEndLen")),
                    False,
                    plotted_labels,
                    all_x,
                    all_y,
                    ax=ax,
                )
            if to_waler in waler_by_id:
                self._draw_strut_angle_brace(
                    x1,
                    y1,
                    x2,
                    y2,
                    False,
                    waler_by_id[to_waler],
                    self._to_number(row.get("ToBraceToWalerStartLen")),
                    True,
                    plotted_labels,
                    all_x,
                    all_y,
                    ax=ax,
                )
                self._draw_strut_angle_brace(
                    x1,
                    y1,
                    x2,
                    y2,
                    False,
                    waler_by_id[to_waler],
                    self._to_number(row.get("ToBraceToWalerEndLen")),
                    False,
                    plotted_labels,
                    all_x,
                    all_y,
                    ax=ax,
                )

        if beam_x:
            ax.scatter(
                beam_x,
                beam_y,
                color="purple",
                marker="o",
                s=60,
                label="托梁" if "托梁" not in plotted_labels else None,
            )
            plotted_labels.add("托梁")
        if column_x:
            ax.scatter(
                column_x,
                column_y,
                color="green",
                marker="s",
                s=60,
                label="中間柱" if "中間柱" not in plotted_labels else None,
            )
            plotted_labels.add("中間柱")

        for row_index, row in enumerate(self.braces):
            x1 = self._to_number(row.get("StartX"))
            y1 = self._to_number(row.get("StartY"))
            x2 = self._to_number(row.get("EndX"))
            y2 = self._to_number(row.get("EndY"))
            if None in (x1, y1, x2, y2):
                continue
            ax.plot([x1, x2], [y1, y2], color="orange", linestyle="--", linewidth=2, label="斜撐" if "斜撐" not in plotted_labels else None)
            brace_id = str(row.get("BraceID", "") or f"B{row_index + 1}")
            self._register_preview_segment(
                "brace",
                brace_id,
                (x1, y1),
                (x2, y2),
                table_name="braces",
                row_index=row_index,
                surface=resolved,
            )
            plotted_labels.add("斜撐")
            mid_x = (x1 + x2) / 2
            mid_y = (y1 + y2) / 2
            ax.text(mid_x, mid_y, str(row.get("BraceID", "")), color="orange", fontsize=9, verticalalignment="center", horizontalalignment="center")
            all_x.extend([x1, x2])
            all_y.extend([y1, y2])

        if resolved is None:
            self._draw_result_overlays()
        else:
            self._draw_result_overlays(resolved)

        from bracing_optimizer.application.design_zone_annotation_projection import project_zone_geometry
        zone_geometry = project_zone_geometry(self._ensure_project_data(), owner_scope=str(self._preview_project_scope))
        for member in zone_geometry:
            all_x.extend(point[0] for point in member.points)
            all_y.extend(point[1] for point in member.points)
        if all_x and all_y:
            padding_x = (max(all_x) - min(all_x)) * 0.05 if max(all_x) != min(all_x) else 100
            padding_y = (max(all_y) - min(all_y)) * 0.05 if max(all_y) != min(all_y) else 100
            content_viewport = (
                (min(all_x) - padding_x, max(all_x) + padding_x),
                (min(all_y) - padding_y, max(all_y) + padding_y),
            )
        else:
            content_viewport = (tuple(ax.get_xlim()), tuple(ax.get_ylim()))
        home_viewport = resolved.aspect_fit_viewport(content_viewport)
        ax.set_xlim(home_viewport[0])
        ax.set_ylim(home_viewport[1])

        legend_handles, _legend_labels = ax.get_legend_handles_labels()
        if legend_handles:
            ax.legend()
        counts_text = ax.text(
            0.01,
            0.99,
            f"圍令：{len(self.walers)}\n支撐：{len(self.struts)}\n斜撐：{len(self.braces)}",
            transform=ax.transAxes,
            verticalalignment="top",
            horizontalalignment="left",
            fontsize=10,
            bbox={"facecolor": "white", "alpha": 0.8, "edgecolor": "black"},
        )
        resolved.content_viewport = content_viewport
        resolved.counts_text = counts_text
        resolved.set_home(home_viewport)
        if preserve_view and preserved_xlim is not None and preserved_ylim is not None:
            ax.set_xlim(preserved_xlim)
            ax.set_ylim(preserved_ylim)

        if clear_missing is None:
            clear_missing = self._preview_surface_is_committed(resolved)
        self._draw_preview_selection_highlight(
            resolved,
            clear_missing=False,
        )
        from bracing_optimizer.presentation.zone_annotation_matplotlib import install_main_zone_annotations
        install_main_zone_annotations(resolved, zone_geometry,
            tuple(zip(all_x, all_y)), fit=not (preserve_view and preserved_xlim is not None and preserved_ylim is not None))
        canvas.draw()
        if toolbar is not None:
            if preserve_view and preserved_xlim is not None and preserved_ylim is not None:
                toolbar.set_zoom_percent(
                    resolved.zoom_percent()
                )
            else:
                toolbar.update()
                toolbar.push_current()
                toolbar.set_zoom_percent(100)
        if (
            clear_missing
            and self._preview_selected_key is not None
            and not any(
                target.get("key") == self._preview_selected_key
                for target in resolved.selection_targets
            )
        ):
            self._preview_selected_key = None
        if self._preview_surface_is_committed(resolved):
            self._bind_preview_aliases(resolved)
            self._remember_committed_preview_snapshot(resolved)

    def _draw_result_overlays(self, surface=None):
        for result_id, item in self.result_items.items():
            if not item.get("visible", True):
                continue
            result_type = item.get("type")
            result = item.get("result")
            if result_type == "waler":
                self._draw_single_waler_solution_overlay(result, surface=surface)
            elif result_type == "support":
                self._draw_support_solution_overlay(
                    result_id,
                    result,
                    item,
                    surface=surface,
                )

    def _draw_single_waler_solution_overlay(self, result, *, surface=None):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None:
            return
        ax = resolved.ax
        plan = result.get("selected_plan")
        waler_id = str(result.get("waler_id", "")).strip()
        if not plan or not waler_id:
            return

        waler_row = next(
            (row for row in self.walers if str(row.get("WalerID", "")).strip() == waler_id),
            None,
        )
        if not waler_row:
            return

        x1 = self._to_number(waler_row.get("StartX"))
        y1 = self._to_number(waler_row.get("StartY"))
        x2 = self._to_number(waler_row.get("EndX"))
        y2 = self._to_number(waler_row.get("EndY"))
        if None in (x1, y1, x2, y2):
            return

        total_length = self._line_length(x1, y1, x2, y2)
        if total_length <= 0:
            return

        segments = [int(round(v)) for v in plan.get("segments", []) if isinstance(v, (int, float))]
        joints = [int(round(v)) for v in plan.get("joints", []) if isinstance(v, (int, float))]
        if not segments:
            return

        if len(joints) != len(segments) - 1:
            joints = []
            position = 0
            for seg in segments[:-1]:
                position += seg
                joints.append(position)

        steel_length = sum(segments)
        boundaries = [0] + joints + [steel_length]
        colors = ["red", "green", "blue", "orange", "purple", "cyan", "magenta", "brown"]

        for idx, (seg_len, start_pos, end_pos) in enumerate(zip(segments, boundaries, boundaries[1:])):
            if total_length == 0:
                continue
            frac_start = start_pos / total_length
            frac_end = end_pos / total_length
            sx = x1 + (x2 - x1) * frac_start
            sy = y1 + (y2 - y1) * frac_start
            ex = x1 + (x2 - x1) * frac_end
            ey = y1 + (y2 - y1) * frac_end
            color = colors[idx % len(colors)]
            ax.plot([sx, ex], [sy, ey], color=color, linewidth=6, alpha=0.7, solid_capstyle="round")
            self._draw_segment_length_label(
                sx,
                sy,
                ex,
                ey,
                seg_len,
                color=color,
                fontsize=9,
                ax=ax,
            )

        tail_adjustment = int(round(float(plan.get("tail_adjustment", 0) or 0)))
        tail_gap = int(round(float(plan.get("gap", 0) or 0)))

        def point_at(position):
            fraction = max(0.0, min(1.0, position / total_length))
            return (
                x1 + (x2 - x1) * fraction,
                y1 + (y2 - y1) * fraction,
            )

        if tail_adjustment > 0:
            shim_start = steel_length
            shim_end = steel_length + tail_adjustment
            sx, sy = point_at(shim_start)
            ex, ey = point_at(shim_end)
            ax.plot(
                [sx, ex],
                [sy, ey],
                color="#f9a825",
                linewidth=8,
                alpha=0.9,
                solid_capstyle="butt",
                zorder=14,
            )
            self._draw_segment_length_label(
                sx,
                sy,
                ex,
                ey,
                tail_adjustment,
                color="#9a6700",
                fontsize=9,
                ax=ax,
            )

        if tail_gap > 0:
            gap_start = steel_length + tail_adjustment
            gap_end = gap_start + tail_gap
            sx, sy = point_at(gap_start)
            ex, ey = point_at(gap_end)
            ax.plot(
                [sx, ex],
                [sy, ey],
                color="#616161",
                linewidth=4,
                linestyle="--",
                alpha=0.9,
                zorder=14,
            )
            self._draw_segment_length_label(
                sx,
                sy,
                ex,
                ey,
                tail_gap,
                color="#424242",
                fontsize=9,
                ax=ax,
            )

        direction_x = (x2 - x1) / total_length
        direction_y = (y2 - y1) / total_length
        normal_x = -direction_y
        normal_y = direction_x
        joint_half_length = max(80.0, total_length * 0.008)
        for joint_pos in joints:
            frac = joint_pos / total_length
            jx = x1 + (x2 - x1) * frac
            jy = y1 + (y2 - y1) * frac
            ax.plot(
                [
                    jx - normal_x * joint_half_length,
                    jx + normal_x * joint_half_length,
                ],
                [
                    jy - normal_y * joint_half_length,
                    jy + normal_y * joint_half_length,
                ],
                color="#d62728",
                linewidth=3.5,
                solid_capstyle="butt",
                zorder=13,
            )

    def _draw_support_solution_overlay(
        self,
        zoning,
        solution,
        item=None,
        *,
        surface=None,
    ):
        resolved = self._resolve_preview_surface(surface)
        if resolved is None:
            return
        ax = resolved.ax
        plans = getattr(solution, "plans", None)
        if not plans:
            return

        struts_by_id = {
            str(row.get("SupportID") or row.get("StrutID") or "").strip(): row
            for row in self.struts
            if str(row.get("SupportID") or row.get("StrutID") or "").strip()
        }

        for plan in plans:
            support_id = str(getattr(plan, "support_id", "") or "").strip()
            if item is not None and not self._support_plan_visible(item, support_id):
                continue
            strut_row = struts_by_id.get(support_id)
            if not strut_row:
                continue

            x1 = self._to_number(strut_row.get("StartX"))
            y1 = self._to_number(strut_row.get("StartY"))
            x2 = self._to_number(strut_row.get("EndX"))
            y2 = self._to_number(strut_row.get("EndY"))
            if None in (x1, y1, x2, y2):
                continue

            pieces = list(plan.pieces)
            line_length = self._line_length(x1, y1, x2, y2)
            result_length = sum(length for _, length in pieces) + plan.gap
            if line_length <= 0 or result_length <= 0:
                continue

            def point_at_station(station):
                ratio = min(1.0, max(0.0, float(station) / result_length))
                return (
                    x1 + (x2 - x1) * ratio,
                    y1 + (y2 - y1) * ratio,
                )

            ax.plot(
                [x1, x2],
                [y1, y2],
                color="#607d8b",
                linewidth=3,
                alpha=0.35,
                solid_capstyle="round",
                zorder=8,
            )

            piece_colors = {
                "steel": "#1f77b4",
                "shim": "#2ca02c",
                "jack": "#f2c811",
            }
            piece_text_colors = {
                "steel": "#0b3d91",
                "shim": "#176b2c",
                "jack": "#7a5b00",
            }
            station = 0.0
            for piece_type, piece_length in pieces:
                next_station = station + piece_length
                segment_start = point_at_station(station)
                segment_end = point_at_station(next_station)
                color = piece_colors.get(piece_type, "#7f7f7f")
                text_color = piece_text_colors.get(piece_type, "#444444")
                ax.plot(
                    [segment_start[0], segment_end[0]],
                    [segment_start[1], segment_end[1]],
                    color=color,
                    linewidth=6,
                    alpha=0.92,
                    solid_capstyle="butt",
                    zorder=9,
                )

                self._draw_segment_length_label(
                    segment_start[0],
                    segment_start[1],
                    segment_end[0],
                    segment_end[1],
                    piece_length,
                    color=text_color,
                    fontsize=8,
                    zorder=11,
                    ax=ax,
                )
                station = next_station

            direction_x = (x2 - x1) / line_length
            direction_y = (y2 - y1) / line_length
            normal_x = -direction_y
            normal_y = direction_x
            joint_half_length = max(80.0, line_length * 0.008)
            for joint_position in plan.joints:
                jx, jy = point_at_station(joint_position)
                ax.plot(
                    [
                        jx - normal_x * joint_half_length,
                        jx + normal_x * joint_half_length,
                    ],
                    [
                        jy - normal_y * joint_half_length,
                        jy + normal_y * joint_half_length,
                    ],
                    color="#d62728",
                    linewidth=3.5,
                    solid_capstyle="butt",
                    zorder=13,
                )

            for placement in plan.jack_placements:
                jack_center = placement.center
                if jack_center < 0:
                    continue
                jack_x, jack_y = point_at_station(jack_center)
                strut_index = next(
                    (
                        index
                        for index, row in enumerate(self.struts)
                        if str(row.get("SupportID") or row.get("StrutID") or "").strip()
                        == support_id
                    ),
                    None,
                )
                self._register_preview_point(
                    "jack",
                    support_id,
                    (jack_x, jack_y),
                    table_name="struts",
                    row_index=strut_index,
                    surface=resolved,
                    zoning=zoning,
                )
                ax.annotate(
                    f"★{jack_center:.0f}（#{placement.piece_index}）",
                    (jack_x, jack_y),
                    xytext=(0, 18),
                    textcoords="offset points",
                    color="#7a5b00",
                    fontsize=8,
                    fontweight="bold",
                    horizontalalignment="center",
                    verticalalignment="bottom",
                    bbox={
                        "facecolor": "white",
                        "alpha": 0.78,
                        "edgecolor": "none",
                        "pad": 1.2,
                    },
                    zorder=15,
                )

    def _has_modified_waler_results(self, waler_id, *, include_global=True):
        return any(
            item.get("type") == "waler"
            and isinstance(item.get("result"), dict)
            and ProjectResultModel.waler_result_identity(result_id, item)
            == str(waler_id or "").strip()
            and bool(item["result"].get("manual_modified"))
            and (
                include_global
                or not bool(item["result"].get("global_selected"))
            )
            for result_id, item in self.result_items.items()
        )

    def _complete_engineering_edits_before_solver(self):
        """Drain normal editing before any builder/handle can observe inputs."""
        if getattr(self, "_pending_engineering_edit", False) or getattr(self, "_solver_edit_preflight", False):
            return False
        self._solver_edit_preflight = True
        try:
            return self._complete_active_edit_before_save()
        finally:
            self._solver_edit_preflight = False

    def _open_waler_solver(self):
        if not self._complete_engineering_edits_before_solver():
            return
        waler_solver_guard = self._ensure_waler_solver_guard()
        if waler_solver_guard.is_busy:
            self._show_waler_solver_busy("Single")
            return
        if not self._check_calculation_basics():
            return

        _, waler_builder = self._ensure_solver_input_builders()
        try:
            waler_inputs = waler_builder.build_all(self.project_data)
        except SolverInputBuildError as exc:
            self.show_result(f"無法建立圍令 Solver 輸入：\n{exc}")
            return
        if not waler_inputs:
            self.show_result("錯誤：找不到圍令輸入資料")
            return

        eligible_inputs, _excluded_inputs = partition_waler_optimization_inputs(
            tuple(waler_inputs.values())
        )
        if not eligible_inputs:
            self.show_result("沒有可進行材料配置的 non-RC 圍令。")
            return

        eligible_by_id = {item.waler_id: item for item in eligible_inputs}
        waler_ids = list(eligible_by_id)
        dialog = WalerSelectionDialog(self.root, waler_ids)
        selected_waler = dialog.open()
        if selected_waler is None:
            return
        if not self._check_calculation_preparation(CalculationOperation.SINGLE_WALER, selected_waler):
            return
        try:
            waler_input = waler_builder.build_all(self._ensure_project_data())[selected_waler]
        except (SolverInputBuildError, KeyError) as exc:
            self.show_result(f"無法建立目前圍令輸入：{exc}")
            return
        if waler_input != eligible_by_id[selected_waler]:
            self.show_result("圍令輸入已在選取或確認期間變更，請重新開啟計算。")
            return
        from bracing_optimizer.application.optimize_waler_pair import (
            build_waler_pair_input, OptimizeWalerPair, WalerPairSingleAdapter,
        )
        pair_input = (build_waler_pair_input(self._ensure_project_data(), selected_waler)
                      if waler_input.shared_layout_group else None)
        selected_input = waler_input
        optimizer = self.make_waler_optimizer()
        if pair_input is not None:
            waler_input = pair_input.inputs[0]
            optimizer = WalerPairSingleAdapter(pair_input, OptimizeWalerPair(lambda optimizer=optimizer: optimizer))
        def current_waler_guard():
            self._ensure_calculation_allowed()
            current = waler_builder.build_all(self._ensure_project_data()).get(selected_waler)
            if current != selected_input or (pair_input is not None and
                    build_waler_pair_input(self._ensure_project_data(), selected_waler) != pair_input):
                raise ValueError("圍令工程或材料條件已改變，請重新開啟計算。")

        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(SolverKind.SINGLE_WALER)
        try:
            solver_dialog = WalerSolverDialog(
                self.root,
                waler_input,
                self.solver_memory,
                self._store_waler_result,
                optimize_waler=optimizer,
                waler_solver_guard=waler_solver_guard,
                operation_registry=operation_registry,
                snapshot_handle=snapshot_handle,
                adoption_guard=current_waler_guard,
            )
            solver_dialog.open()
        finally:
            operation_registry.close_snapshot(snapshot_handle)

    def _open_waler_global_solver(self):
        """Open the project-wide exact selector without changing local scoring."""
        if not self._complete_engineering_edits_before_solver():
            return
        waler_solver_guard = self._ensure_waler_solver_guard()
        if waler_solver_guard.is_busy:
            self._show_waler_solver_busy("Global")
            return
        if not self._check_calculation_basics():
            return

        from bracing_optimizer.application.waler_solve_scope import uses_waler_design_zones
        if uses_waler_design_zones(self._ensure_project_data()):
            return self._open_waler_zone_solver()

        _, waler_builder = self._ensure_solver_input_builders()
        try:
            waler_inputs = waler_builder.build_all(self.project_data)
        except SolverInputBuildError as exc:
            self.show_result(f"無法建立全部圍令最佳化輸入：\n{exc}")
            return
        if not waler_inputs:
            self.show_result("錯誤：找不到圍令輸入資料")
            return

        eligible_inputs, _excluded_inputs = partition_waler_optimization_inputs(
            tuple(waler_inputs.values())
        )
        if not eligible_inputs:
            self.show_result("沒有可進行材料配置的 non-RC 圍令。")
            return
        eligible_by_id = {item.waler_id: item for item in eligible_inputs}

        if not self._check_calculation_preparation(CalculationOperation.GLOBAL_WALER):
            return
        try:
            eligible_inputs, _excluded_inputs = partition_waler_optimization_inputs(
                tuple(waler_builder.build_all(self._ensure_project_data()).values()))
        except SolverInputBuildError as exc:
            self.show_result(f"無法建立目前全部圍令輸入：{exc}")
            return
        if {item.waler_id: item for item in eligible_inputs} != eligible_by_id:
            self.show_result("圍令輸入已在確認期間變更，請重新開啟計算。")
            return
        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(
            SolverKind.GLOBAL_WALER
        )
        try:
            from bracing_optimizer.application.optimize_waler_pair import build_waler_pair_input
            pair_inputs = {}
            for item in eligible_inputs:
                if item.shared_layout_group:
                    pair = build_waler_pair_input(self._ensure_project_data(), item.waler_id)
                    pair_inputs[pair.group_id] = pair
            pair_dialog_options = {"pair_inputs": tuple(pair_inputs.values())} if pair_inputs else {}
            dialog = WalerGlobalSolverDialog(
                self.root,
                tuple(eligible_inputs),
                self._apply_waler_global_result,
                optimize_waler_global=self.make_waler_global_optimizer(),
                waler_solver_guard=waler_solver_guard,
                operation_registry=operation_registry,
                snapshot_handle=snapshot_handle,
                adoption_guard=self._ensure_calculation_allowed,
                **pair_dialog_options,
            )
            dialog.open()
        finally:
            operation_registry.close_snapshot(snapshot_handle)

    def _open_waler_zone_solver(self) -> None:
        """Select exactly one canonical zone before allocating an operation."""
        from bracing_optimizer.application.waler_solve_scope import (
            waler_scope_choices, resolve_waler_scope,
        )
        from bracing_optimizer.application.optimize_waler_pair import build_waler_pair_input
        _, builder = self._ensure_solver_input_builders()
        while True:
            try:
                choices = {scope.label: scope.zone_id for scope in waler_scope_choices(self._ensure_project_data())}
            except ValueError as exc:
                self.show_result(str(exc))
                return
            if not choices:
                self.show_result("請先在「設計分區與型式」建立分區並加入圍令。")
                return
            label = SingleSupportSelectionDialog(
                self.root, choices, title="選擇圍令分區", prompt="請選擇本次要配置圍令的一個分區：",
            ).open()
            if label is None:
                return
            try:
                scope = resolve_waler_scope(self._ensure_project_data(), choices[label])
                if not scope.owned_ids or (not scope.eligible_ids and not scope.issues):
                    self.show_result(f"分區 {scope.zone_name} 沒有圍令。" if not scope.owned_ids
                                     else f"分區 {scope.zone_name} 沒有可進行材料配置的 non-RC 圍令。")
                    continue
                if not self._check_calculation_preparation(CalculationOperation.WALER_ZONE, scope.zone_id):
                    return
                inputs = tuple(builder.build_zone(self._ensure_project_data(), scope.zone_id).values())
                pairs = {}
                for item in inputs:
                    if item.shared_layout_group:
                        pair = build_waler_pair_input(self._ensure_project_data(), item.waler_id)
                        pairs[pair.group_id] = pair
            except (ValueError, KeyError) as exc:
                self.show_result(f"無法開始分區圍令配置：{exc}")
                return
            break

        def current_guard() -> None:
            self._ensure_calculation_allowed()
            data = self._ensure_project_data()
            if (resolve_waler_scope(data, scope.zone_id) != scope
                    or tuple(builder.build_zone(data, scope.zone_id).values()) != inputs):
                raise ValueError("圍令分區或工程條件已變更，請重新開啟計算。")

        def adopt(result):
            if result.solve_scope != scope or result.request_inputs != inputs:
                raise ValueError("圍令結果與本次選區範圍不一致。")
            return self._apply_waler_global_result(result)

        registry = self._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.GLOBAL_WALER)
        try:
            WalerGlobalSolverDialog(
                self.root, inputs, adopt, optimize_waler_global=self.make_waler_global_optimizer(),
                waler_solver_guard=self._ensure_waler_solver_guard(), operation_registry=registry,
                snapshot_handle=handle, adoption_guard=current_guard,
                pair_inputs=tuple(pairs.values()), solve_scope=scope,
            ).open()
        finally:
            registry.close_snapshot(handle)

    def _apply_waler_global_result(self, global_result):
        """Commit selected Waler data, then refresh the UI independently."""

        try:
            self._ensure_mutation_allowed()
        except RuntimeError as exc:
            return WalerGlobalApplyOutcome(
                committed=False,
                refreshed=False,
                error=str(exc),
            )

        try:
            staged = self._ensure_project_results().stage_waler_global_result(
                global_result, project_data=self._ensure_project_data())
            self._ensure_calculation_allowed()
            if not staged.changed:
                return WalerGlobalApplyOutcome(committed=True, refreshed=True)
            outcome = self._stage_result_model_outcome(staged.project_results)
        except Exception as exc:
            LOGGER.exception("Global Waler apply staging failed")
            return WalerGlobalApplyOutcome(committed=False, refreshed=False, error=str(exc))
        self._commit_runtime_outcome(outcome)
        self._schedule_result_validation()

        LOGGER.info("Global Waler apply commit success")
        try:
            solution = staged.solution
            changed_ids = staged.changed_waler_ids
            first_id = staged.selected_candidates[0].waler_id
            self._refresh_results_tree(
                selected_id=self._result_group_iid("waler", first_id),
            )
            self._select_results_tab()
            self.update_preview()
            changed_text = (
                "、".join(changed_ids)
                if changed_ids
                else "無（皆採用單支 #1）"
            )
            self.show_result(
                (f"已採用分區 {global_result.solve_scope.zone_name} 的圍令結果"
                 f"（{len(staged.selected_candidates)} 支）。\n"
                 if getattr(global_result, "solve_scope", None) is not None
                 else "已一次套用全部圍令最佳化結果。\n") +
                f"短／中／長／非目標材料：{solution.total_short}／"
                f"{solution.total_mid}／{solution.total_long}／"
                f"{solution.total_out}\n"
                f"比例：{solution.short_ratio:.2%}／"
                f"{solution.mid_ratio:.2%}／{solution.long_ratio:.2%}\n"
                f"全域比例偏差：{solution.ratio_deviation:.6f}\n"
                f"非目標距離合計："
                f"{solution.total_out_distance_mm} mm\n"
                f"改用非 #1 的圍令：{changed_text}\n"
                "注意：第一版未進行全場共用庫存扣除。"
            )
        except Exception as exc:
            LOGGER.exception("Global Waler apply UI refresh failed")
            self._mark_projection_stale(exc)
            return WalerGlobalApplyOutcome(
                committed=True,
                refreshed=False,
                refresh_error=str(exc),
            )

        return WalerGlobalApplyOutcome(committed=True, refreshed=True)

    def _open_single_support_solver(self):
        try:
            self._ensure_mutation_allowed()
        except RuntimeError as exc:
            self.show_result(str(exc))
            return
        if not self._complete_engineering_edits_before_solver():
            return
        if not self._check_calculation_basics():
            return
        choices = {
            f"{row['StrutID']}（分區 {str(row.get('Zoning', '') or '').strip() or '未分區'}）": row["StrutID"]
            for row in self.struts
        }
        if not choices:
            self.show_result("請先建立支撐並指定分區，再執行單支支撐配置。")
            return
        label = SingleSupportSelectionDialog(self.root, choices).open()
        if label is None:
            return
        if not self._check_calculation_preparation(CalculationOperation.SINGLE_SUPPORT, choices[label]):
            return
        builder = SingleSupportInputBuilder()
        try:
            self._ensure_project_results().enable_history()
            request = builder.build(self.project_data, self._ensure_project_results(), choices[label])
            # Validate target automatic gates before allocating a runtime snapshot.
            preflight_single_support(request)
        except ValueError as exc:
            message = f"無法開始單支支撐重算：{exc}"
            self.show_result(message)
            messagebox.showwarning("無法開始單支支撐配置", message, parent=self.root)
            return
        registry = self._ensure_solver_operation_registry()
        handle = registry.register_snapshot(SolverKind.SINGLE_SUPPORT)
        try:
            SingleSupportSolverDialog(
                self.root, request, OptimizeSingleSupport(self.support_candidate_cache),
                self._apply_single_support_result, operation_registry=registry,
                snapshot_handle=handle, adoption_guard=self._ensure_calculation_allowed,
            ).open()
        finally:
            registry.close_snapshot(handle)

    def _apply_single_support_result(self, search, index, handle):
        self._ensure_mutation_allowed()
        status = self._ensure_solver_operation_registry().status(handle)
        if status is None or status.state is not SnapshotState.OPEN:
            raise ValueError("單支重算快照已失效，請關閉後重新計算。")
        staged = stage_single_support_adoption(self.project_data, self._ensure_project_results(), search, index)
        if not staged.changed:
            return
        cache = copy.deepcopy(self.support_candidate_cache)
        cache.update(copy.deepcopy(search.candidate_cache_updates))
        outcome = replace(self._current_runtime_outcome(), project_results=staged.project_results,
                          support_candidate_cache=cache, project_dirty=True,
                          project_dirty_reason="單支支撐自動布局已變更")
        # All validation/serialization has finished. No event-loop yield before commit.
        self._commit_manual_result_outcome(outcome)
        self._schedule_result_validation()
        try:
            self._project_after_commit(lambda: self._project_result_adoption(
                selected_id=self._get_result_tree_info(
                    staged.batch_id, self.result_items[staged.batch_id],
                )["group_iid"],
                message="已套用單支自動布局：" + "、".join(staged.changed_member_ids) +
                        "。分區最佳化結論不適用；完整工程檢核請查看成果詳細資訊。",
            ))
        except Exception:
            LOGGER.exception("Single support adoption projection failed after commit")
            return "新布局已完整套用，但畫面尚未完成重新整理。請關閉後按「重新整理全部畫面」。"

    def _open_support_solver(self):
        if not self._complete_engineering_edits_before_solver():
            return
        if not self._check_calculation_basics():
            return

        zonings = sorted({
            str(row.get("Zoning", "") or "").strip()
            for row in self.struts
            if str(row.get("Zoning", "") or "").strip()
        })
        if not zonings:
            self.show_result("請先依設計圖在支撐表指定分區，再開啟支撐求解。")
            return

        dialog = ZoningSelectionDialog(self.root, zonings)
        selected_zoning = dialog.open()
        if selected_zoning is None:
            return

        if not self._check_calculation_preparation(CalculationOperation.SUPPORT_ZONE, selected_zoning):
            return
        support_builder, _ = self._ensure_solver_input_builders()
        try:
            support_input = support_builder.build_zone(
                self.project_data,
                selected_zoning,
            )
        except SolverInputBuildError as exc:
            self.show_result(
                "無法建立支撐 Solver 輸入：\n"
                + format_support_input_build_error(exc)
            )
            return
        operation_registry = self._ensure_solver_operation_registry()
        snapshot_handle = operation_registry.register_snapshot(SolverKind.SUPPORT)

        try:
            solver_dialog = SupportSolverDialog(
                self.root,
                support_input,
                self._store_support_solution,
                optimize_support_zone=self.make_support_optimizer(
                    self.support_candidate_cache
                ),
                operation_registry=operation_registry,
                snapshot_handle=snapshot_handle,
                adoption_guard=self._ensure_calculation_allowed,
            )
            solver_dialog.open()
        finally:
            operation_registry.close_snapshot(snapshot_handle)

    def _store_support_solution(self, zoning, solution, *, adoption_event_id=None):
        diagnostics = ProjectResultModel.solver_diagnostic_view(
            getattr(solution, "search_diagnostics", None)
        )
        search_status = ""
        if diagnostics is not None:
            if diagnostics.result_is_stable:
                search_status = "，搜尋已穩定"
            elif diagnostics.search_limit_reached:
                search_status = "，搜尋已達上限"
        message = (
            f"已完成分區 {zoning} 支撐配置："
            f"支撐數量={len(solution.plans)}，"
            f"總分={solution.total_score:.1f}，"
            f"合法={'是' if solution.valid else '否'}{search_status}"
        )
        self._store_result_item(
            zoning,
            "support",
            solution,
            message=message,
            adoption_event_id=adoption_event_id,
        )

    def _store_waler_result(self, result):
        self._ensure_calculation_allowed()
        try:
            staged = self._ensure_project_results().stage_single_waler_result(
                result, self.walers, project_data=self._ensure_project_data())
            self._ensure_calculation_allowed()
            if not staged.changed:
                return True
            outcome = self._stage_result_model_outcome(staged.project_results)
        except ValueError as exc:
            self.show_result(str(exc))
            return False
        self._commit_runtime_outcome(outcome)
        self._schedule_result_validation()
        try:
            self._project_after_commit(lambda: self._project_result_adoption(
                selected_id=self._result_group_iid("waler", staged.waler_id),
                message=f"已加入並勾選 {'／'.join(staged.member_ids or (staged.waler_id,))} 所選方案，舊方案已保留。"))
        except Exception:
            LOGGER.exception("Single Waler projection failed after adoption")
            return "所選方案已加入並勾選，畫面尚待重新整理。"
        return True

    def show_result(self, text):
        message = str(text or "").rstrip()
        if not message:
            return
        summary = next(
            (line.strip() for line in message.splitlines() if line.strip()),
            "已更新執行訊息",
        )
        if len(summary) > 90:
            summary = summary[:87] + "..."
        if hasattr(self, "execution_message_summary_var"):
            self.execution_message_summary_var.set(f"狀態：{summary}")
        self.result_text.configure(state="normal")
        existing = self.result_text.get("1.0", "end-1c")
        if existing.strip():
            self.result_text.insert("end", "\n\n" + "-" * 60 + "\n")
        self.result_text.insert("end", message)
        self.result_text.see("end")
        self.result_text.configure(state="disabled")

def main():
    _set_windows_app_user_model_id()
    root = tk.Tk()
    _apply_application_icon(root)
    dependencies = build_dependencies(
        resource_dir=RESOURCE_DIR,
        app_dir=APP_DIR,
    )
    app = SupportInputApp(root, dependencies=dependencies)
    root.mainloop()


if __name__ == "__main__":
    main()
