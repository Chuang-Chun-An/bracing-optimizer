"""Prepare one complete design-settings draft without mutating Project or Review."""

from __future__ import annotations

import copy
from collections.abc import Mapping
from dataclasses import dataclass, fields, is_dataclass
from typing import Any

from .project_data import ProjectDataModel
from .project_results import ProjectResultModel
from .support_design_settings import SupportDesignSettings, resolve_design


class StaleSupportDesignEdit(ValueError):
    pass


def _freeze(value: Any) -> Any:
    if isinstance(value, Mapping):
        return tuple(sorted((str(key), _freeze(item)) for key, item in value.items()))
    if is_dataclass(value) and not isinstance(value, type):
        return tuple((field.name, _freeze(getattr(value, field.name))) for field in fields(value))
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(item) for item in value)
    if isinstance(value, (set, frozenset)):
        return tuple(sorted((_freeze(item) for item in value), key=repr))
    if hasattr(value, "__dict__"):
        return _freeze(value.__dict__)
    return value


def support_design_baseline(data: ProjectDataModel, results: ProjectResultModel) -> tuple:
    """Capture all facts used by this whole-Project transaction, including hidden plans."""
    return _freeze(data.__dict__), _freeze(results.__dict__)


@dataclass(frozen=True)
class SupportDesignEditRequest:
    baseline: tuple
    settings: SupportDesignSettings
    assignments: Mapping[str, str | None]


@dataclass(frozen=True)
class PreparedSupportDesignEdit:
    baseline: tuple
    project_data: ProjectDataModel
    project_results: ProjectResultModel
    changed: bool
    status_changes: tuple[str, ...] = ()

    @property
    def has_result_effects(self) -> bool:
        return bool(self.status_changes)

    @property
    def confirmation_token(self) -> tuple:
        return self.baseline, self.status_changes

    @property
    def clear_solver_memory(self) -> bool:
        return self.has_result_effects

    @property
    def clear_support_candidate_cache(self) -> bool:
        return self.has_result_effects


def validate_prepared_design_edit(
    prepared: PreparedSupportDesignEdit, data: ProjectDataModel, results: ProjectResultModel,
) -> None:
    if support_design_baseline(data, results) != prepared.baseline:
        raise StaleSupportDesignEdit("專案或成果已變更，請重新開啟設計分區與型式。")


class SupportDesignEditing:
    """Validate the final catalog and membership as one isolated transaction."""

    def prepare(
        self, data: ProjectDataModel, results: ProjectResultModel, request: SupportDesignEditRequest,
    ) -> PreparedSupportDesignEdit:
        if support_design_baseline(data, results) != request.baseline:
            raise StaleSupportDesignEdit("專案或成果已變更，請重新開啟設計分區與型式。")
        if data.support_design_settings is None:
            raise ValueError("此專案使用舊版設定模式；請建立新專案使用設計分區與型式。")
        if not isinstance(request.settings, SupportDesignSettings):
            raise ValueError("設計分區設定必須先通過純驗證。")
        data.validate_support_design_settings()
        identifiers = [str(row.get("StrutID", "") or "").strip() for row in data.struts]
        formal = [identifier for identifier in identifiers if identifier]
        if len(set(formal)) != len(formal):
            raise ValueError("正式支撐 ID 重複，無法安全指派設計分區。")
        if set(request.assignments) - set(formal):
            raise ValueError("設計分區指派包含不存在的正式支撐。")
        zones = {zone.id: zone for zone in request.settings.zones}
        staged = copy.deepcopy(data)
        staged.support_design_settings = request.settings
        for row, identifier in zip(staged.struts, identifiers):
            old_zone_id = resolve_design(data.support_design_settings, str(row.get("Zoning", "") or "")).zone_id
            zone_id = request.assignments.get(identifier, old_zone_id)
            if zone_id is not None and zone_id not in zones:
                raise ValueError(f"分區仍被支撐 {identifier} 引用，請先改派或移出。")
            row["Zoning"] = zones[zone_id].name if zone_id is not None else ""
            row["material_spec"] = resolve_design(request.settings, row["Zoning"]).material_spec
        staged.validate_support_design_settings()
        changed = _freeze(data.__dict__) != _freeze(staged.__dict__)
        staged_results, statuses = self._prepare_results(data, staged, results) if changed else (copy.deepcopy(results), ())
        return PreparedSupportDesignEdit(request.baseline, staged, staged_results, changed, statuses)

    def _prepare_results(
        self, before: ProjectDataModel, after: ProjectDataModel, results: ProjectResultModel,
    ) -> tuple[ProjectResultModel, tuple[str, ...]]:
        from .support_design_result_changes import stage_design_result_changes
        return stage_design_result_changes(before, after, results)
