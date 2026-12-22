"""Application workflow for one DXF engineering-review session.

This module deliberately has no Tkinter dependency.  It owns the formal WCS
result and rebuilds every derived local/review projection after a committed
mutation.  Presentation state (selection, windows, canvas items and prompts)
remains in :mod:`dxf_import.dialog`.
"""

from __future__ import annotations

import copy
from collections import Counter
from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path
from types import MappingProxyType
from typing import Any, Mapping, Sequence

from .recognition_progress import ProgressCallback, ProgressReporter

from bracing_optimizer.domain.member_elevation import MemberElevation
from .member_elevations import ElevationChange, MemberElevations, validate_independent_subjects
from .waler_split import ParentEligibilityAssessment, PreSplitProtectionFacts
from .waler_split_transaction import WalerSplitCancelPlan, WalerSplitPlan
from .design_zones import ReviewDesignState, ReviewDesignEntry, design_entries, stage_review_design
from bracing_optimizer.domain.support_design import SupportDesignSettings
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design

from .candidate_points import (
    CandidatePointStore,
    add_cad_candidate_points,
    ambiguous_column_repair_options,
    apply_candidate_point_selection,
    rebuild_component_associations,
)
from .corner_brace_repair import (
    CornerBraceRepairPlan,
    apply_corner_brace_repair,
    plan_corner_brace_repair as build_corner_brace_repair_plan,
    repair_subject_key,
    repair_subject_signature,
)
from .geometry import Point
from .corner_brace_scope import _CornerBraceOperationScope
from .material_recognition import set_member_material_spec
from .models import (
    AuxiliaryComponent,
    Brace,
    ColumnAssociationDecision,
    CoordinateSystem,
    DXFImportError,
    DXFImportResult,
    ExcludedSource,
    ProblemRecord,
    ReviewItem,
    SelectionState,
    Strut,
    Waler,
    ManualDoubleSupportPair,
    DoubleSupportSettingsDraft,
    DoubleSupportSetting,
    DoubleSupportAssessment,
    apply_coordinate_system,
)
from .review_confirmation import (
    confirm_review_item,
    review_confirmation_identity,
    review_confirmations_from_state,
    review_item_is_confirmed,
    serialize_review_confirmations,
    unconfirmed_formal_review_items,
    valid_review_confirmations,
)
from .source_exclusion import (
    ManualReplayReport,
    canonical_source_identity,
    capture_manual_overrides,
    excluded_source_from_review_item,
    excluded_source_to_mapping,
    exclusions_from_review_state,
    manual_overrides_from_review_state,
    manual_override_to_mapping,
    normalize_excluded_sources,
    normalize_source_handles,
    replay_manual_overrides,
    review_state_matches_source,
    shared_handle_conflicts,
)
from .support_pairing import (
    DoubleSupportSourceIdentity,
    apply_double_support_decisions,
    double_support_candidate_identity,
    double_support_decisions_from_review_state,
    preserve_double_support_result_decisions,
    serialize_double_support_decisions,
    ManualDoubleSupportData,
    manual_double_support_from_review_state,
    serialize_manual_double_support,
    rebuild_double_support_projection,
    assess_manual_double_support_pair,
    double_support_occupation,
    double_support_member_choices,
)
from .validation import (
    build_problem_records,
    build_review_items,
    validate_candidate_point_pair,
)
from .waler_contact_adjustment import (
    WalerContactAdjustmentPlan,
    apply_waler_contact_adjustment,
    baseline_for_visible_brace_edit,
    plan_waler_contact_adjustment,
)
from .waler_engineering_line_repair import (
    formalize_waler_engineering_line,
    formalize_waler_source_engineering_line,
    is_waler_engineering_line_repair_eligible,
)
from .waler_source_repair import (
    WalerSourceBaseline,
    WalerSourceTarget,
    resolve_waler_source_baseline,
    resolve_waler_source_occupancy,
)
from .source_engineering_line_repair import (
    SourceEngineeringLineRepairTarget,
    rebuild_source_engineering_line_member,
)
from .source_protection import SourceProtection, project_source_protection
from .waler_block_line_suppression import AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY
from .waler_pair_models import (
    WalerPairSettings, WalerPairDefinition, WalerPairProjection, WalerPairResolution,
)
from .waler_pair_projection import WalerPairPreparation


@dataclass(frozen=True)
class PendingSourceExclusionDraft:
    """Immutable user intent collected before canonical recognition."""

    base_revision: int
    source_fingerprint: str
    generation: int
    sources: tuple[ExcludedSource, ...] = ()
    state: str = "EMPTY"

    @property
    def identities(self) -> tuple[str, ...]:
        return tuple(source.identity for source in self.sources)

    @property
    def is_empty(self) -> bool:
        return not self.sources


@dataclass(frozen=True)
class DXFReviewSnapshot:
    """Read-only application projection consumed by the dialog."""

    world_result: DXFImportResult | None
    result: DXFImportResult | None
    problem_records: tuple[ProblemRecord, ...]
    review_items: tuple[ReviewItem, ...]
    excluded_sources: tuple[ExcludedSource, ...]
    pending_source_exclusion: PendingSourceExclusionDraft
    double_support_decisions: Mapping[DoubleSupportSourceIdentity, bool]
    column_association_decisions: Mapping[tuple[str, ...], ColumnAssociationDecision]
    review_confirmations: Mapping[str, str]
    selected_origin_world: Point | None
    coordinate_valid: bool
    import_mode: str
    last_manual_replay_report: ManualReplayReport
    revision: int
    elevation_values: Mapping[tuple[str, str], MemberElevation] = field(default_factory=dict)
    elevation_group_values_mm: Mapping[str, int | None] = field(default_factory=dict)
    elevation_available_groups: tuple[str, ...] = ()
    support_design_state: ReviewDesignState | None = None
    support_design_entries: tuple[ReviewDesignEntry, ...] = ()
    double_support_settings: tuple[DoubleSupportSetting, ...] = ()


@dataclass(frozen=True)
class ReviewMutation:
    """Observable result of one committed application command."""

    changed: bool
    invalidated_confirmations: tuple[str, ...] = ()
    manual_replay: ManualReplayReport | None = None
    effects: ReviewMutationEffects | None = None
    elevation_changes: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class ReviewMutationEffects:
    """UI-neutral description of projections invalidated by one commit."""

    committed_revision: int
    source_geometry_changed: bool = False
    source_bounds_changed: bool = False
    changed_source_identities: tuple[str, ...] = ()
    changed_source_handles: tuple[str, ...] = ()
    excluded_source_identities: tuple[str, ...] = ()
    engineering_members_changed: bool = False
    problems_changed: bool = False
    review_items_changed: bool = False
    candidate_points_changed: bool = False
    selection_targets_invalidated: bool = False
    hit_index_invalidated: bool = False


@dataclass(frozen=True)
class SourceExclusionPlan:
    """A staged exclusion result that is safe to inspect before commit."""

    base_revision: int
    excluded_sources: tuple[ExcludedSource, ...]
    world_result: DXFImportResult
    result: DXFImportResult
    problem_records: tuple[ProblemRecord, ...]
    review_items: tuple[ReviewItem, ...]
    review_confirmations: Mapping[str, str]
    candidate_point_store: CandidatePointStore
    manual_replay: ManualReplayReport
    effects: ReviewMutationEffects
    source_fingerprint: str
    pending_generation: int | None = None
    pending_source_identities: tuple[str, ...] = ()
    pending_plan_token: int | None = None
    elevation_independent_subjects: frozenset[str] | None = None
    support_design_state: ReviewDesignState | None = None
    formal_subjects_seen: frozenset[tuple[str, str]] | None = None


@dataclass(frozen=True)
class ColumnAssociationRepairPlan:
    """Revision-bound, side-effect-free view of one two-Strut ambiguity."""

    base_revision: int
    column_source_handles: tuple[str, ...]
    column_id: str
    candidate_strut_ids: tuple[str, str]
    candidate_strut_sources: tuple[tuple[str, ...], tuple[str, ...]]
    options: tuple[tuple[float, str, float, Point], ...]
    source_fingerprint: str
    status: str
    selected_strut_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class WalerEngineeringLineRepairPlan:
    """Revision-bound staged adoption of one formal Waler contact line."""

    base_revision: int
    source_fingerprint: str
    member_id: str
    source_handles: tuple[str, ...]
    start_point_id: str
    end_point_id: str
    world_start: Point
    world_end: Point
    input_kind: str
    selected_candidate_id: str
    world_result: DXFImportResult
    result: DXFImportResult
    problem_records: tuple[ProblemRecord, ...]
    review_items: tuple[ReviewItem, ...]
    review_confirmations: Mapping[str, str]
    invalidated_confirmations: tuple[str, ...]
    request_adoption_id: str = ""


@dataclass(frozen=True)
class WalerSourceEngineeringLineRepairPlan:
    """Source-bound staged creation of one manual formal root Waler."""

    target: WalerSourceTarget
    request_adoption_id: str
    world_start: Point
    world_end: Point
    baseline: WalerSourceBaseline
    member_id: str
    world_result: DXFImportResult
    result: DXFImportResult
    problem_records: tuple[ProblemRecord, ...]
    review_items: tuple[ReviewItem, ...]
    review_confirmations: Mapping[str, str]
    invalidated_confirmations: tuple[str, ...]
    candidate_point_store: CandidatePointStore


@dataclass(frozen=True)
class SourceEngineeringLineRepairPlan:
    """One role-neutral, guarded staged source engineering-line adoption."""

    target: SourceEngineeringLineRepairTarget
    request_adoption_id: str
    world_start: Point
    world_end: Point
    member_id: str
    world_result: DXFImportResult
    result: DXFImportResult
    problem_records: tuple[ProblemRecord, ...]
    review_items: tuple[ReviewItem, ...]
    review_confirmations: Mapping[str, str]
    invalidated_confirmations: tuple[str, ...]
    candidate_point_store: CandidatePointStore
    projection_signature: str


@dataclass(frozen=True)
class ReviewCompletionStatus:
    """Import-completion facts without any presentation decisions."""

    coordinate_valid: bool
    can_import: bool
    warning_count: int
    blocking_error_count: int
    unconfirmed_count: int
    missing_elevations: tuple[tuple[str, str, str], ...] = ()


def _body_disposition_inputs(result: DXFImportResult) -> tuple:
    """Exactly the facts the Body disposition finalizer reads."""
    def body(member):
        evidence, assessment = member.body_geometry_evidence, member.relationship_assessment
        return (member.id,
                None if evidence is None else (evidence.signature, evidence.group_key),
                None if assessment is None else assessment.hard_valid)
    return (
        tuple(result._corner_brace_body_dispositions),
        tuple((c.corner_brace_id, c.waler_id, c.strut_id) for c in result.corner_brace_connections),
        tuple(body(member) for member in result.corner_braces),
        tuple((m.id, tuple(sorted(m.source_handles)), m.split_subject) for m in result.walers),
        tuple((m.id, tuple(sorted(m.source_handles))) for m in result.struts),
    )


class DXFReviewWorkflow:
    """Own the formal and derived state for one DXF Review workflow."""

    def __init__(
        self,
        importer: Any,
        file_path: str | Path,
        *,
        initial_state: Mapping[str, Any] | None = None,
        material_specs: Sequence[Mapping[str, Any]] = (),
        resume_review: bool = False,
        initial_world_result: DXFImportResult | None = None,
        support_design_enabled: bool = False,
        support_design_version: int = 1,
        reserved_form_ids: Sequence[str] = (),
        reserved_zone_names: Sequence[str] = (),
    ) -> None:
        self.importer = importer
        self.file_path = Path(file_path)
        self.initial_state = dict(initial_state or {})
        self.reserved_form_ids = frozenset(reserved_form_ids)
        self.reserved_zone_names = frozenset(reserved_zone_names)
        self._initial_design_seen_sources: frozenset[str] = frozenset()
        # Formal zone-role identities seen in this live Review; never saved.
        self._formal_subjects_seen: frozenset[tuple[str, str]] = frozenset()
        from .double_waler_models import DoubleWalerState
        from .double_waler_persistence import validate_double_waler_references
        validate_double_waler_references(self.initial_state)
        if "double_waler_state" in self.initial_state and self.initial_state["double_waler_state"] is None:
            raise ValueError("double_waler_state 不可為 null。")
        self._saved_double_waler_state = DoubleWalerState.from_dict(self.initial_state.get("double_waler_state"))
        if not self.initial_state and initial_world_result is not None:
            self._saved_double_waler_state = initial_world_result.double_waler_state
        from .waler_split_state import WalerSplitState
        self.waler_splits = WalerSplitState.from_dict(self.initial_state.get("waler_splits"))
        if "waler_splits" in self.initial_state and self.initial_state["waler_splits"] is None:
            raise ValueError("waler_splits 不可為 null。")
        if not self.initial_state and initial_world_result is not None:
            self.waler_splits = initial_world_result.waler_splits
        self._committed_waler_split_tokens: frozenset[str] = frozenset()
        if type(support_design_version) is not int or support_design_version not in (1, 2):
            raise ValueError("不支援的 Review 設計設定模式。")
        self.support_design_state = (ReviewDesignState(MemberDesignSettings()) if support_design_version == 2 else ReviewDesignState()) if support_design_enabled else None
        if "support_design_settings" in self.initial_state:
            from .design_zones import review_design_from_data
            if not support_design_enabled:
                raise ValueError("legacy 專案不能採用新 Review 設計設定，請另案導入。")
            self.support_design_state = review_design_from_data(self.initial_state["support_design_settings"])
            if isinstance(self.support_design_state.settings, MemberDesignSettings) != (support_design_version == 2):
                raise ValueError("Project 與 Review 的設計設定模式不一致，請先完成明確整理。")
        independent = self.initial_state.get("elevation_independent_subjects")
        self._saved_elevation_independent_subjects: frozenset[str] = frozenset()
        if "elevation_independent_subjects" in self.initial_state:
            self._saved_elevation_independent_subjects = validate_independent_subjects(independent)
        self.material_specs = tuple(
            dict(row) for row in material_specs if isinstance(row, Mapping)
        )
        self.initial_state_matches_source = review_state_matches_source(
            self.initial_state,
            self.importer.source_fingerprint,
            self.file_path,
        )
        if ("support_design_settings" in self.initial_state and not self.initial_state_matches_source
                and (self.support_design_state.assignments or self._uses_member_design()
                     and self.support_design_state.settings.beam_settings)):
            raise DXFImportError("設計分區來源已變更；請先透過相容來源恢復重新驗證指派。")
        if resume_review and not self.initial_state_matches_source:
            raise DXFImportError(
                "此專案保存的 DXF 檢核使用的是不同版本的 DXF。"
                "為避免人工修正套用到錯誤來源，目前無法直接繼續此檢核。"
            )

        restored = exclusions_from_review_state(
            self.initial_state,
            self.importer.source_fingerprint,
        )
        self.excluded_sources = restored.excluded_sources
        self.exclusion_fingerprint_mismatch = restored.fingerprint_mismatch
        self.double_support_decisions: dict[
            DoubleSupportSourceIdentity, bool
        ] = (
            double_support_decisions_from_review_state(self.initial_state)
            if self.initial_state_matches_source
            else {}
        )
        self.manual_double_support_data = (
            manual_double_support_from_review_state(self.initial_state)
            if self.initial_state_matches_source else ManualDoubleSupportData()
        )
        self.manual_double_support_requires_review = copy.deepcopy(
            self.initial_state.get("manual_double_support_pairs_requires_review")
        )
        from .waler_pair_models import parse_waler_pair_settings
        from .double_waler_persistence import pending_waler_settings
        self.waler_pair_settings = parse_waler_pair_settings(self.initial_state)
        self.waler_pending_settings = pending_waler_settings(self.initial_state)
        if ('double_waler_settings' not in self.initial_state and self.waler_pending_settings.manual_pairs
                and not self.waler_pending_settings.quarantine.locked):
            self.waler_pair_settings = self.waler_pending_settings
        if not self.initial_state and initial_world_result is not None:
            self.waler_pair_settings = initial_world_result.waler_pair_settings
            self.waler_pending_settings = WalerPairSettings(manual_pairs=initial_world_result.waler_pairs_requires_review)
        if self.initial_state and not self.initial_state_matches_source and self.waler_pair_settings.manual_pairs:
            self.waler_pending_settings = self.waler_pair_settings
        self.column_association_decisions: dict[
            tuple[str, ...], ColumnAssociationDecision
        ] = {}
        if self.initial_state_matches_source:
            raw_decisions = self.initial_state.get("column_association_decisions", ())
            if isinstance(raw_decisions, (list, tuple)):
                for raw in raw_decisions:
                    if not isinstance(raw, Mapping):
                        continue
                    try:
                        decision = ColumnAssociationDecision(**raw)
                    except (TypeError, ValueError):
                        continue
                    self.column_association_decisions[decision.column_source_handles] = decision
        self.review_confirmations = (
            review_confirmations_from_state(self.initial_state)
            if self.initial_state_matches_source
            else {}
        )
        self.layer_roles = self._saved_layer_roles()
        cache_matches_source = (
            initial_world_result is not None
            and str(initial_world_result.source_fingerprint).strip().upper()
            == str(self.importer.source_fingerprint).strip().upper()
        )
        if cache_matches_source and (
            not self.initial_state
            or (self.initial_state_matches_source
                and "layer_classification" not in self.initial_state
                and not self.layer_roles
                and "waler_secondary" not in initial_world_result.layer_classification.values())
        ):
            # Fresh recognized results and legacy state without a classification
            # map may supply the original usages. Never infer a new second group
            # for a legacy saved state from a cache.
            self.layer_roles = dict(initial_world_result.layer_classification)
        self.import_mode = self._saved_import_mode()
        self.selected_origin_world = self._saved_origin()
        self.coordinate_valid = False
        self._cached_manual_overrides = (
            capture_manual_overrides(initial_world_result) if cache_matches_source else ()
        )
        self.world_result = self._valid_initial_world_result(initial_world_result)
        if self.initial_state:
            self._initial_design_seen_sources = frozenset(key for key, _ in self._new_source_values(self.layer_roles))
        if not self.initial_state and self.world_result is not None:
            self.double_support_decisions.update(self.world_result.double_support_auto_decisions)
            if not self.world_result.double_support_candidate_graph:
                for candidate in self.world_result.double_support_candidates:
                    identity = double_support_candidate_identity(self.world_result, candidate)
                    if (identity is not None and candidate.origin == "auto" and not candidate.accepted
                            and not candidate.ambiguous and candidate.qualification_status == "eligible"):
                        self.double_support_decisions[identity] = False
            self.manual_double_support_data = ManualDoubleSupportData(self.world_result.manual_double_support_pairs)
        if "center_elevations" in self.initial_state and self.initial_state["center_elevations"] is None:
            raise ValueError("center_elevations 不可為 null。")
        self.member_elevations = MemberElevations(
            self.initial_state.get("center_elevations"),
            source_matches=self.initial_state_matches_source,
        )
        if not self.initial_state and self.world_result is not None and self.waler_splits.operations:
            context = self.world_result.elevation_context
            if context is not None:
                self.member_elevations.records = {record.identity: record for record in context.records}
                self.member_elevations.source_bindings = dict(context.source_bindings)
        self.result: DXFImportResult | None = None
        self.problem_records: tuple[ProblemRecord, ...] = ()
        self.review_items: tuple[ReviewItem, ...] = ()
        self.last_manual_replay_report = ManualReplayReport()
        self.revision = 0
        self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
            base_revision=self.revision,
            source_fingerprint=str(self.importer.source_fingerprint),
            generation=0,
        )
        self._pending_source_exclusion_plan_sequence = 0
        self._active_pending_source_exclusion_plan_token: int | None = None

        candidate_tolerance = min(
            self.importer.tolerances.duplicate_tolerance_mm,
            self.importer.tolerances.endpoint_tolerance_mm,
            1.0,
        )
        self.candidate_point_store = CandidatePointStore(candidate_tolerance)
        if self.world_result is not None:
            cached_context = self.world_result.elevation_context
            if not self.initial_state and not resume_review:
                self.member_elevations.reconcile(self.world_result)
                if not self._uses_member_design():
                    self.member_elevations.initialize_fresh_subjects()
            self._rebuild_derived_state()
            protection = self._block_line_source_protection(
                self.member_elevations, self.excluded_sources,
                capture_manual_overrides(self.world_result),
            )
            if any(AUTO_SUPPRESSED_BY_WALER_BLOCK_GEOMETRY in item.detail
                   and protection.protects((item.handle,)) for item in self.world_result.entity_debug):
                # A same-fingerprint cache cannot hide newly restored source facts.
                self.recognize(self.layer_roles)
                return
            if (self.initial_state and callable(getattr(self.importer, "entities_on_layer", None))):
                from .member_elevations import ROLE_COLLECTIONS, elevation_identity
                owned = set(self.member_elevations.records) | {
                    source for source, owner in self.member_elevations.source_bindings.items()
                    if owner in self.member_elevations.records
                }
                members = tuple((role, member) for role, collection in ROLE_COLLECTIONS.items()
                                for member in getattr(self.world_result, collection)) + tuple(
                    (role, member) for role, member in self.world_result.source_member_catalogue
                    if elevation_identity(role, member) in owned)
                # Unresolved LINE sources also affect integration eligibility.
                # Comparing only formal members would retain stale candidates
                # when Resume makes an unowned source elevation unavailable.
                from types import SimpleNamespace
                loose_members = tuple(("waler", SimpleNamespace(source_handles=(str(entity.dxf.handle),),
                                                                source_layer=layer))
                                 for layer, usage in self.layer_roles.items()
                                 if usage in {"waler", "waler_secondary"} and layer in self.importer.layer_names
                                 for entity in self.importer.entities_on_layer(layer) if entity.dxftype() == "LINE")
                loose_context = self.world_result.waler_loose_source_context
                projected_context = replace(self.world_result.elevation_context, preserved_subjects=(
                    self._saved_elevation_independent_subjects | frozenset(
                        record.source_identity for record in self.member_elevations.records.values()
                        if record.status in {"active", "dormant"}
                    )
                ))

                def can_integrate(context, first, second):
                    owner = context.assembly_owner("waler", first.source_handles)
                    return ((owner is not None and owner == context.assembly_owner("waler", second.source_handles))
                            or context.can_consolidate("waler", first, second))

                if cached_context is None or any(
                    cached_context.reading(role, member) != self.world_result.elevation_context.reading(role, member)
                    for role, member in members
                ) or (loose_members and (loose_context is None or any(
                    loose_context.reading(role, member) != self.world_result.elevation_context.reading(role, member)
                    for role, member in loose_members) or any(
                    can_integrate(loose_context, first, second) != can_integrate(projected_context, first, second)
                    for index, (_role, first) in enumerate(loose_members)
                    for _other_role, second in loose_members[index + 1:]
                    if first.source_layer == second.source_layer
                ))):
                    self.recognize(self.layer_roles)

    def _saved_layer_roles(self) -> dict[str, str]:
        if not self.initial_state_matches_source:
            return {}
        raw = self.initial_state.get("layer_classification")
        if isinstance(raw, Mapping) and raw:
            return {str(key): str(value) for key, value in raw.items()}
        assignments = self.initial_state.get("layer_assignments", ())
        if not isinstance(assignments, (list, tuple)):
            return {}
        return {
            str(item["layer_name"]): str(item.get("layer_type"))
            for item in assignments
            if isinstance(item, Mapping) and item.get("layer_name")
        }

    def _saved_import_mode(self) -> str:
        value = str(
            self.initial_state.get("import_mode", "replace")
            if self.initial_state_matches_source
            else "replace"
        ).strip().lower()
        return value if value in {"replace", "append"} else "replace"

    def _saved_origin(self) -> Point | None:
        if not self.initial_state_matches_source:
            return None
        raw = self.initial_state.get("coordinate_system", {})
        if not isinstance(raw, Mapping) or raw.get("mode") != "local":
            return None
        try:
            coordinate = CoordinateSystem(
                "local",
                float(raw.get("origin_x", 0.0)),
                float(raw.get("origin_y", 0.0)),
                str(raw.get("source", "selected_candidate_point")),
            )
        except (TypeError, ValueError):
            return None
        return coordinate.origin_x, coordinate.origin_y

    def _valid_initial_world_result(
        self,
        result: DXFImportResult | None,
    ) -> DXFImportResult | None:
        if result is None:
            return None
        if (result.corner_brace_body_evidence or any(m.body_geometry_evidence is not None for m in result.corner_braces)):
            if (not result._corner_brace_review_guard
                    or result._corner_brace_review_guard != self._corner_brace_cache_guard(result)):
                return None
        from .waler_contact_face import WALER_CONTACT_GEOMETRY_POLICY
        from .initial_design_settings import INITIAL_DESIGN_POLICY
        if getattr(result, 'waler_contact_geometry_policy', ()) != WALER_CONTACT_GEOMETRY_POLICY:
            return None
        if self._uses_member_design() and (not self.initial_state or
                getattr(result, 'initial_design_geometry_policy', ()) != INITIAL_DESIGN_POLICY):
            return None
        from .double_waler_recognition import double_waler_policy_signature
        if (result.double_waler_state != self._saved_double_waler_state
                or getattr(result, "double_waler_geometry_policy", ()) != double_waler_policy_signature()
                or getattr(result, "double_waler_geometry_tolerances", None) != self.importer.tolerances):
            return None
        if (
            str(result.source_fingerprint).strip().upper()
            != str(self.importer.source_fingerprint).strip().upper()
        ):
            return None
        # A same-fingerprint result cache is usable only for the full source
        # usage classification, not merely equivalent engineering roles.
        layers = set(result.layer_classification) | set(self.layer_roles)
        if any(result.layer_classification.get(layer, "ignore") != self.layer_roles.get(layer, "ignore")
               for layer in layers):
            return None
        from .layer_roles import USAGE_LABELS
        if any(usage not in USAGE_LABELS for usage in self.layer_roles.values()):
            return None
        from .waler_loose_line_recognition import waler_loose_policy_signature
        has_loose_lines = any(
            member.engineering_line_authority == "automatic" and set(member.source_entity_types) == {"LINE"}
            for member in result.walers
        )
        if callable(getattr(self.importer, "entities_on_layer", None)):
            has_loose_lines |= any(
                entity.dxftype() == "LINE"
                for layer, usage in self.layer_roles.items()
                if usage in {"waler", "waler_secondary"} and layer in self.importer.layer_names
                for entity in self.importer.entities_on_layer(layer)
            )
        if has_loose_lines and (result.waler_loose_geometry_policy != waler_loose_policy_signature()
                                or result.waler_loose_geometry_tolerances != self.importer.tolerances):
            return None
        if tuple(result.excluded_sources) != tuple(self.excluded_sources):
            return None
        if result.waler_splits != self.waler_splits:
            return None
        if result.waler_splits.operations:
            from .waler_split_operations import update_leaf_inputs
            if update_leaf_inputs(result.waler_splits, result) != self.waler_splits:
                return None
            if any(operation.source_fingerprint != result.source_fingerprint
                   for operation in self.waler_splits.operations if operation.status in {"active", "dormant"}):
                return None
            context = result.elevation_context
            if context is None or not {node.subject for node in self.waler_splits.node_inputs}.issubset(
                    {record.identity for record in context.records}):
                return None
            if result.waler_split_tolerances != self.importer.tolerances:
                return None
        return result

    def _corner_brace_cache_guard(self, result: DXFImportResult, *, _state=None, _saved_view=None) -> tuple:
        """Small immutable context digest, never a physical identity or proof.

        A matching token only permits reuse after the existing fingerprint,
        usages, exclusions and engineering-policy checks have also passed.
        It contains neither raw evidence nor a reusable owner mapping.

        ``_saved_view`` computes the token exactly as a Resume of that saved
        state reads its own context, so Pause and Resume stay symmetric.
        """
        import hashlib
        import json
        from .corner_brace_diagnostics import _CORNER_BRACE_DIAGNOSTIC_POLICY
        from .corner_brace_activation import _CORNER_BRACE_RECOGNITION_POLICY
        if _saved_view is not None:
            from .design_zones import review_design_from_data
            elevations = MemberElevations(_saved_view.get('center_elevations'), source_matches=True).to_data()
            confirmations = review_confirmations_from_state(_saved_view)
            design = (review_design_from_data(_saved_view['support_design_settings'])
                      if 'support_design_settings' in _saved_view else self.support_design_state)
            pending_exclusions = frozenset()
            independent = (validate_independent_subjects(_saved_view['elevation_independent_subjects'])
                           if 'elevation_independent_subjects' in _saved_view else frozenset())
            initial = _saved_view
        else:
            state = (_state if _state is not None else getattr(self, 'member_elevations', None))
            elevations = (state.to_data() if state is not None
                          else MemberElevations(self.initial_state.get('center_elevations'),
                              source_matches=self.initial_state_matches_source).to_data())
            confirmations = self.review_confirmations
            design = self.support_design_state
            pending_exclusions = getattr(self, '_pending_source_exclusion_draft',
                                         PendingSourceExclusionDraft(0, '', 0)).identities
            independent = self._saved_elevation_independent_subjects
            initial = self.initial_state
        pending = tuple(result.pending_manual_overrides)
        manual = capture_manual_overrides(result)
        payload = (_CORNER_BRACE_RECOGNITION_POLICY, _CORNER_BRACE_DIAGNOSTIC_POLICY, str(self.importer.source_fingerprint).strip().upper(),
            asdict(self.importer.tolerances), tuple(sorted(result.layer_classification.items())),
            tuple(asdict(s) for s in result.excluded_sources), elevations,
            tuple(asdict(o) for o in manual), tuple(asdict(o) for o in pending),
            tuple(sorted(confirmations.items())),
            design.to_data() if design is not None else None,
            tuple(sorted(pending_exclusions)),
            tuple(sorted(independent)),
            tuple(initial.get('manual_overrides', ())),
            tuple(initial.get('excluded_sources', ())),
            result.source_elevation_bindings)
        digest = hashlib.sha256(json.dumps(payload, ensure_ascii=True, sort_keys=True,
            separators=(',', ':'), allow_nan=False).encode('utf8')).hexdigest()
        return ('corner-brace-review-v1', digest)

    @property
    def snapshot(self) -> DXFReviewSnapshot:
        elevations = self._elevation_state()
        return DXFReviewSnapshot(
            world_result=self.world_result,
            result=self.result,
            problem_records=self.problem_records,
            review_items=self.review_items,
            excluded_sources=self.excluded_sources,
            pending_source_exclusion=self.pending_source_exclusion_draft,
            double_support_decisions=dict(self.double_support_decisions),
            column_association_decisions=dict(self.column_association_decisions),
            review_confirmations=dict(self.review_confirmations),
            selected_origin_world=self.selected_origin_world,
            coordinate_valid=self.coordinate_valid,
            import_mode=self.import_mode,
            last_manual_replay_report=self.last_manual_replay_report,
            revision=self.revision,
            elevation_values=MappingProxyType({
                (subject.role, subject.member_id): elevations.reading(subject.role, subject.member_id)
                for subject in elevations.subjects
            }),
            elevation_group_values_mm=MappingProxyType(dict(elevations.group_values_mm)),
            elevation_available_groups=tuple(sorted({subject.group for subject in elevations.subjects if subject.group})),
            support_design_state=getattr(self, "support_design_state", None),
            support_design_entries=self.support_design_entries(),
            double_support_settings=self.world_result.double_support_settings if self.world_result else (),
        )

    def support_design_entries(self) -> tuple[ReviewDesignEntry, ...]:
        state = getattr(self, "support_design_state", None)
        return () if state is None else design_entries(self.result, self.review_items, state,
            tolerances=getattr(getattr(self, "importer", None), "tolerances", None))

    def _uses_member_design(self) -> bool:
        return isinstance(getattr(getattr(self, "support_design_state", None), "settings", None), MemberDesignSettings)

    def set_support_design_settings(
        self, settings: SupportDesignSettings | MemberDesignSettings, assignments: Mapping[str, str] | None = None, *,
        expected_revision: int, source_fingerprint: str,
    ) -> ReviewMutation:
        state = getattr(self, "support_design_state", None)
        if state is None:
            raise ValueError("此專案使用舊版設定模式；請建立新專案使用設計分區與型式。")
        if expected_revision != self.revision or source_fingerprint != self._current_source_fingerprint():
            raise ValueError("DXF Review 已變更，請重新開啟設計分區與型式。")
        if isinstance(settings, MemberDesignSettings):
            return self._set_member_design_settings(settings, expected_revision=expected_revision)
        available = {str(row.get("Spec", "")).strip() for row in self.material_specs
                     if row.get("Usage") == "支撐"}
        for form in settings.forms:
            if form.material_spec and form.material_spec not in available:
                raise ValueError(f"型式 {form.id} 引用未知支撐材料。")
        prepared = stage_review_design(state, settings, assignments or {}, self.support_design_entries())
        if prepared == state:
            return ReviewMutation(False)
        self.support_design_state = prepared
        self.revision += 1
        return ReviewMutation(True)

    def _set_member_design_settings(self, settings: MemberDesignSettings, *, expected_revision: int) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        from bracing_optimizer.application.support_design_settings import validate_form_materials
        from .member_design_projection import review_design_elevations, review_design_key
        validate_form_materials(settings, self.material_specs)
        entries = self.support_design_entries()
        state = stage_review_design(self.support_design_state, settings, {}, entries)
        before_elevations = self._elevation_state()
        # Only this explicit submission can confirm a protected live source.
        # Passive projections retain requires_review even at the same value.
        eligible = {(entry.role, entry.key) for entry in entries if entry.eligible}
        reconfirm = frozenset(subject.identity for subject in before_elevations.subjects
            if not subject.catalogue_only
            and (key := review_design_key(settings, subject.role, subject.identity,
                                         self.world_result.source_elevation_bindings)) is not None
            and (subject.role, key) in eligible
            and (record := before_elevations.records.get(
                before_elevations.source_bindings.get(subject.identity, subject.identity))) is not None
            and record.status == "requires_review"
            and resolve_member_design(settings, subject.role, key).elevation_mm is not None)
        if state == self.support_design_state and not reconfirm:
            return ReviewMutation(False)
        before_confirmed = self._confirmed_snapshot()
        reset = reconfirm | frozenset(entry.key for entry in entries
            if entry.eligible and resolve_member_design(settings, entry.role, entry.key).elevation_mm !=
                resolve_member_design(self.support_design_state.settings, entry.role, entry.key).elevation_mm)
        staged = review_design_elevations(before_elevations, self.world_result, settings, reset_keys=reset)
        changed_subjects = tuple((subject.role, subject.member_id) for subject in staged.subjects if not subject.catalogue_only
            and staged.reading(subject.role, subject.member_id) != before_elevations.reading(subject.role, subject.member_id))
        prepared = copy.copy(self)
        prepared.support_design_state = state
        prepared.review_confirmations = dict(self.review_confirmations)
        prepared.candidate_point_store = copy.deepcopy(self.candidate_point_store)
        if changed_subjects:
            mutation = prepared._commit_elevations(staged, ElevationChange(True, changed_subjects))
        else:
            prepared.member_elevations = staged
            prepared._rebuild_derived_state()
            prepared.revision = expected_revision + 1
            mutation = prepared._mutation_result(before_confirmed)
        if self.revision != expected_revision:
            raise DXFImportError("DXF Review 已變更，完整設定未提交。")
        self.__dict__.update(prepared.__dict__)
        return mutation

    def _elevation_state(self) -> MemberElevations:
        state = copy.deepcopy(getattr(self, "member_elevations", MemberElevations()))
        current = getattr(self, "world_result", getattr(self, "result", None))
        if current is not None:
            state.reconcile(current)
            if self._uses_member_design():
                from .member_design_projection import review_design_elevations
                state = review_design_elevations(state, current, self.support_design_state.settings)
        return state

    def elevation(self, role: str, member_id: str) -> MemberElevation:
        """Read a typed elevation without mutating formal Review state."""
        return self._elevation_state().reading(role, member_id)

    def missing_elevations(self) -> tuple[tuple[str, str, str], ...]:
        # recover-elevation-blocked-block-struts: block Struts no longer vanish
        # because of elevation, so formal subjects are the whole list.
        return self._missing_member_elevations()

    def _missing_member_elevations(self) -> tuple[tuple[str, str, str], ...]:
        state = self._elevation_state()
        missing = state.missing()
        if not self._uses_member_design():
            return missing
        from .member_design_projection import review_design_key
        output = []
        for role, identifier, reason in missing:
            subject = next((s for s in state.subjects if (s.role, s.member_id) == (role, identifier)), None)
            if subject is None:
                # A preserved CornerBrace record without a current subject
                # (MemberElevations.unowned_corner_brace_records) keeps its reason.
                output.append((role, identifier, reason))
                continue
            record =state.records.get(state.source_bindings.get(subject.identity, subject.identity))
            if subject.identity and not subject.error and subject.identity not in state.collisions and record is None:
                key = review_design_key(self.support_design_state.settings, role, subject.identity,
                                        self.world_result.source_elevation_bindings)
                design = resolve_member_design(self.support_design_state.settings, role, key) if key else None
                if design is None:
                    output.append((role, identifier, "設計分區來源無法唯一對應，請先處理來源問題。"))
                    continue
                reason = ("托梁尚未獨立設定中心高程" if role == "beam" else
                          "尚未指定設計分區" if design.zone_id is None else f"分區 {design.zone_name} 尚未設定中心高程")
                reason += "；請至設計分區與型式設定。"
            output.append((role, identifier, reason))
        return tuple(output)

    def _guard_elevation_request(self, expected_revision: int | None, source_fingerprint: str | None) -> None:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if expected_revision is not None and expected_revision != self.revision:
            raise DXFImportError("高程草稿已失效，請重新開啟設定。")
        if source_fingerprint is not None and source_fingerprint != self._current_source_fingerprint():
            raise DXFImportError("高程來源已變更，請重新開啟設定。")

    def _commit_elevations(self, staged: MemberElevations, change: ElevationChange) -> ReviewMutation:
        if not change.changed:
            return ReviewMutation(False)
        if not change.changed_subjects:
            self.member_elevations = staged
            self.revision += 1
            return ReviewMutation(True)
        before_confirmed = self._confirmed_snapshot()
        if self.world_result.source_member_catalogue:
            before_confirmed = self._confirmed_snapshot()
            overrides = capture_manual_overrides(self.world_result)
            world, replay = self._recognize_staged(
                self.excluded_sources, overrides,
                layer_roles=self.layer_roles, elevation_state=staged,
            )
            world, replay, design_state, settled = self._settle_late_members(
                world, replay, excluded_sources=self.excluded_sources, manual_overrides=overrides,
                layer_roles=self.layer_roles, base_elevations=staged, seen=self._seen_formal_subjects(),
            )
            if settled is not None:
                staged = settled
            staged.reconcile(world, rebuilt=True)
            prepared = copy.copy(self)
            prepared.support_design_state = design_state
            prepared.world_result = world
            prepared.waler_splits = world.waler_splits
            prepared.member_elevations = staged
            prepared.last_manual_replay_report = replay
            prepared.review_confirmations = dict(self.review_confirmations)
            prepared.candidate_point_store = copy.deepcopy(self.candidate_point_store)
            prepared._rebuild_derived_state()
            prepared.revision += 1
            self.__dict__.update(prepared.__dict__)
            mutation = self._mutation_result(before_confirmed, manual_replay=replay)
            return replace(mutation, elevation_changes=change.changed_subjects)
        prepared = copy.copy(self)
        prepared.member_elevations = staged
        from .elevation_context import ElevationContext
        from .elevation_relations import revalidate_elevation_relations
        prepared.world_result = replace(self.world_result, elevation_context=ElevationContext(
            tuple(staged.records.values()), source_bindings=tuple(staged.source_bindings.items()),
            session_values=tuple(staged.session_values.items()),
        ))
        prepared.world_result = revalidate_elevation_relations(
            prepared.world_result, self.importer.tolerances, reconnect=True,
            column_decisions=tuple(self.column_association_decisions.values()),
            double_support_decisions=self.double_support_decisions,
        )
        prepared.review_confirmations = dict(self.review_confirmations)
        prepared.candidate_point_store = copy.deepcopy(self.candidate_point_store)
        prepared._rebuild_derived_state()
        prepared.revision += 1
        self.__dict__.update(prepared.__dict__)
        return replace(self._mutation_result(before_confirmed), elevation_changes=change.changed_subjects)

    def set_member_elevation(self, role: str, member_id: str, text: str, *,
                             expected_revision: int | None = None,
                             source_fingerprint: str | None = None) -> ReviewMutation:
        if self._uses_member_design():
            raise DXFImportError("中心高程請透過設計分區與型式設定。")
        self._guard_elevation_request(expected_revision, source_fingerprint)
        staged = self._elevation_state()
        subjects = [subject for subject in staged.subjects
                    if (subject.role, subject.member_id) == (role, member_id)]
        if len(subjects) != 1 or subjects[0].catalogue_only:
            raise DXFImportError("請重新選取目前唯一的適用構件，不能編輯整合前來源高程。")
        change = staged.set_individual(role, member_id, text)
        return self._commit_elevations(staged, change)

    def set_elevation_groups(self, inputs: Mapping[str, str], *,
                             expected_revision: int | None = None,
                             source_fingerprint: str | None = None) -> ReviewMutation:
        if self._uses_member_design():
            raise DXFImportError("中心高程請透過設計分區與型式設定。")
        self._guard_elevation_request(expected_revision, source_fingerprint)
        staged = self._elevation_state()
        change = staged.set_groups(inputs)
        return self._commit_elevations(staged, change)

    def all_members(
        self,
        result: DXFImportResult | None = None,
    ) -> tuple[Waler | Strut | Brace | AuxiliaryComponent, ...]:
        active = self.result if result is None else result
        if active is None:
            return ()
        return (
            *active.walers,
            *active.struts,
            *active.braces,
            *active.columns,
            *active.beams,
            *active.corner_braces,
        )

    def member_by_id(self, member_id: str) -> Any | None:
        return next(
            (member for member in self.all_members() if member.id == member_id),
            None,
        )

    def review_item_by_key(self, key: str) -> ReviewItem | None:
        return next((item for item in self.review_items if item.key == key), None)

    def review_item_for_member(self, member_id: str) -> ReviewItem | None:
        return next(
            (item for item in self.review_items if item.member_id == member_id),
            None,
        )

    def _current_coordinate_system(self) -> CoordinateSystem:
        if self.selected_origin_world is None:
            return CoordinateSystem()
        return CoordinateSystem(
            "local",
            self.selected_origin_world[0],
            self.selected_origin_world[1],
            "selected_candidate_point",
        )

    def _rebuild_derived_state(
        self,
        *,
        coordinate_mode: str | None = None,
        rebuild_associations: bool = True,
    ) -> None:
        if self.world_result is None:
            self.result = None
            self.problem_records = ()
            self.review_items = ()
            self.coordinate_valid = False
            self.candidate_point_store.rebuild(())
            return
        if self._uses_member_design():
            from .initial_design_settings import formal_subject_keys
            from .member_design_projection import review_design_materials
            self.world_result = review_design_materials(self.world_result, self.support_design_state.settings)
            self._formal_subjects_seen = self._formal_subjects_seen | formal_subject_keys(self.world_result)
        if self.waler_splits.operations:
            from .waler_split_operations import update_leaf_inputs
            self.waler_splits = update_leaf_inputs(self.waler_splits, self.world_result)
            self.world_result = replace(self.world_result, waler_splits=self.waler_splits,
                                        waler_split_tolerances=self.importer.tolerances)
        from .elevation_context import ElevationContext
        self.member_elevations = self._elevation_state()
        from .member_elevations import ROLE_COLLECTIONS
        formal_sources = frozenset(canonical_source_identity(role, member.source_handles)
                                   for role, collection in ROLE_COLLECTIONS.items()
                                   for member in getattr(self.world_result, collection) if member.source_handles)
        valid_sources = formal_sources | frozenset(record.source_identity for record in self.member_elevations.records.values())
        self._saved_elevation_independent_subjects = (
            self._saved_elevation_independent_subjects | formal_sources)
        if not self._uses_member_design():
            self._saved_elevation_independent_subjects &= valid_sources
        context = ElevationContext(
            tuple(self.member_elevations.records.values()),
            source_bindings=tuple(self.member_elevations.source_bindings.items()),
            session_values=tuple(self.member_elevations.session_values.items()),
        )
        if self.world_result.elevation_context != context:
            self.world_result = replace(self.world_result, elevation_context=context)
        auto_decisions = tuple(sorted(self.double_support_decisions.items()))
        if (
            self.world_result.manual_double_support_pairs != self.manual_double_support_data.definitions
            or self.world_result.manual_double_support_errors != self.manual_double_support_data.errors
            or self.world_result.double_support_auto_decisions != auto_decisions
            or self.world_result.waler_pair_settings != self.waler_pair_settings
        ):
            self.world_result = replace(
                self.world_result,
                manual_double_support_pairs=self.manual_double_support_data.definitions,
                manual_double_support_errors=self.manual_double_support_data.errors,
                double_support_auto_decisions=auto_decisions,
                waler_pair_settings=self.waler_pair_settings,
            )
        from .waler_pair_lifecycle import has_waler_settings, project_waler_lifecycle, needs_waler_relationship_projection
        managed = has_waler_settings(self) or needs_waler_relationship_projection(self.world_result)
        self.world_result = project_waler_lifecycle(self, self.world_result)
        if rebuild_associations:
            from .candidate_points import rebuild_component_associations_from_contacts
            associate = rebuild_component_associations_from_contacts if managed else rebuild_component_associations
            associated_result = associate(
                self.world_result,
                self.importer.tolerances,
                column_decisions=tuple(
                    self.column_association_decisions.values()
                ),
            )
            # Derived projections may allocate an equal result. Keep a valid
            # cached object's identity unless its actual contents changed.
            # Include cache metadata declared with compare=False as well.
            if any(
                getattr(associated_result, item.name) != getattr(self.world_result, item.name)
                for item in fields(self.world_result)
            ):
                self.world_result = associated_result
        from .waler_pair_lifecycle import waler_settings_diagnostics
        self.world_result = waler_settings_diagnostics(self, self.world_result)
        from .waler_split_validation import ACTIVE_CUT_INVALID, revalidate_active_cuts
        if self.waler_splits.operations or any(message.code == ACTIVE_CUT_INVALID for message in self.world_result.messages):
            self.world_result = revalidate_active_cuts(self.world_result, self.importer.tolerances)
        # The Waler lifecycle and association rebuilds above regenerate some
        # messages after relation revalidation; explain missing elevations
        # again (idempotent, text only). Keep the cached object when unchanged.
        from .elevation_missing_diagnostics import explain_missing_elevations
        explained = explain_missing_elevations(self.world_result, self.importer.tolerances)
        if explained.messages != self.world_result.messages:
            self.world_result = explained
        requested_mode = coordinate_mode or (
            "local" if self.selected_origin_world is not None else "world"
        )
        if requested_mode == "local" and self.selected_origin_world is None:
            self.coordinate_valid = False
            self.result = self.world_result
        else:
            self.coordinate_valid = True
            self.result = apply_coordinate_system(
                self.world_result,
                self._current_coordinate_system(),
            )
        self.problem_records = build_problem_records(
            self.result,
            self.importer.tolerances,
        )
        self.review_items = build_review_items(self.result, self.problem_records)
        self.review_confirmations = valid_review_confirmations(
            self.result,
            self.review_items,
            self.review_confirmations,
        )
        self.candidate_point_store.rebuild(self.all_members())
        self.member_elevations = self._elevation_state()

    def _confirmed_snapshot(self) -> dict[str, str]:
        if self.result is None:
            return {}
        return self._confirmed_projection(
            self.result,
            self.review_items,
            self.review_confirmations,
        )

    @staticmethod
    def _confirmed_projection(
        result: DXFImportResult,
        items: Sequence[ReviewItem],
        confirmations: Mapping[str, str],
    ) -> dict[str, str]:
        return {
            identity: item.display_id
            for item in items
            if (identity := review_confirmation_identity(item)) is not None
            and review_item_is_confirmed(
                result,
                item,
                confirmations,
            )
        }

    def confirmed_snapshot(self) -> dict[str, str]:
        return self._confirmed_snapshot()

    def prune_confirmations(self) -> None:
        self.require_no_pending_source_exclusions()
        if self.result is None:
            return
        self.review_confirmations = valid_review_confirmations(
            self.result,
            self.review_items,
            self.review_confirmations,
        )

    def _mutation_result(
        self,
        before_confirmed: Mapping[str, str],
        *,
        initiating_member_ids: Sequence[str] = (),
        changed: bool = True,
        manual_replay: ManualReplayReport | None = None,
        effects: ReviewMutationEffects | None = None,
        after_confirmed: Mapping[str, str] | None = None,
    ) -> ReviewMutation:
        current_confirmed = (
            self._confirmed_snapshot()
            if after_confirmed is None
            else after_confirmed
        )
        initiating = {str(value) for value in initiating_member_ids if str(value)}
        invalidated = tuple(
            display_id
            for identity, display_id in before_confirmed.items()
            if identity not in current_confirmed and display_id not in initiating
        )
        return ReviewMutation(
            changed=changed,
            invalidated_confirmations=tuple(dict.fromkeys(invalidated)),
            manual_replay=manual_replay,
            effects=effects,
        )

    def _block_line_source_protection(
        self, state: MemberElevations, excluded_sources: Sequence[ExcludedSource],
        manual_overrides: Sequence[Any] = (),
    ) -> SourceProtection:
        """Existing-source presence wins even when its saved decision is invalid."""
        from .member_elevations import ROLE_COLLECTIONS
        sources = [member.source_handles for collection in (*ROLE_COLLECTIONS.values(), "columns")
                   for member in (getattr(self.world_result, collection) if self.world_result is not None else ())
                   if member.source_handles]
        sources.extend(member.source_handles for _, member in (
            self.world_result.source_member_catalogue if self.world_result is not None else ())
                       if member.source_handles)
        sources.extend(source.source_handles for source in excluded_sources)
        sources.extend(override.source_handles for override in manual_overrides)
        return project_source_protection(
            identities=(*self._saved_elevation_independent_subjects,
                        *(root.root_source_key for root in self.waler_splits.roots),
                        *(record.source_identity for record in state.records.values()),
                        *(identity for binding in state.source_bindings.items() for identity in binding),
                        *self.review_confirmations),
            handle_sets=sources,
            saved_state=self.initial_state if self.initial_state_matches_source else None,
        )

    def _corner_brace_scope_context(
        self, layer_roles, context, excluded_sources, manual_overrides,
    ) -> tuple[_CornerBraceOperationScope, ...]:
        """Freeze existing facts only; this neither grants authority nor changes state."""
        document = self.importer.document
        modelspace_layers = {str(entity.dxf.handle).strip().upper(): str(entity.dxf.layer)
                             for entity in document.modelspace()}
        roots = tuple(sorted(handle for handle, layer in modelspace_layers.items()
                             if layer_roles.get(layer) == "corner_brace"))
        references: dict[str, set[tuple[str, str]]] = {handle: set() for handle in roots}
        # ``unknown``: the whole Review's authority is unproved (undecodable or
        # unlocatable saved/manual data). ``unknown_roots``: only these current
        # roots are touched by a reference that also names non-CornerBrace sources.
        unknown = False
        unknown_roots: set[str] = set()
        partition_nonunique: set[str] = set()

        def protect_identity(kind: str, identity: str) -> None:
            nonlocal unknown
            # Reuse the existing source-reference decoder, not its Waler eligibility policy.
            decoded = project_source_protection(identities=(identity,))
            unknown |= decoded.unresolved
            for source in decoded.source_identities:
                if not source.startswith("corner_brace:"):
                    continue
                handles = source.partition(":")[2].split("|")
                if not set(handles) <= modelspace_layers.keys():
                    # Cannot tell which current source it protects.
                    unknown = True
                    continue
                reached = set(handles).intersection(roots)
                # A reference whose existing sources are all off CornerBrace
                # layers protects no current root and changes none of them.
                if reached and len(reached) != len(handles):
                    unknown_roots.update(reached)
                if len(reached) > 1:
                    partition_nonunique.update(reached)
                for handle in reached:
                    references[handle].add((kind, identity))

        world = self.world_result
        overrides = (*manual_overrides,
                     *(world.pending_manual_overrides if world is not None else ()),
                     *getattr(self, "_cached_manual_overrides", ()),
                     *(source.manual_override for source in excluded_sources if source.manual_override is not None))
        for override in overrides:
            if override.role == "corner_brace":
                protect_identity("manual_or_pending", override.subject_identity)
            repair = override.corner_brace_repair
            if repair is not None:
                for reference in (*repair.automatic_primary_references, *repair.manual_secondary_references,
                                  *((repair.selected_template_reference,) if repair.selected_template_reference is not None else ())):
                    protect_identity("repair_reference", canonical_source_identity("corner_brace", reference.subject_key.source_handles))
        for source in excluded_sources:
            if source.role == "corner_brace":
                protect_identity("excluded", source.identity)
        for identity in self.review_confirmations:
            protect_identity("confirmation", identity)
        # Read the backing draft: its public property refreshes/mutates stale state.
        draft = getattr(self, "_pending_source_exclusion_draft", None)
        for identity in getattr(draft, "identities", ()):
            protect_identity("pending_exclusion", identity)
        for record in context.records:
            if record.role == "corner_brace":
                protect_identity("elevation_record", record.source_identity)
        for identity in context.preserved_subjects:
            protect_identity("preserved_subject", identity)
        for identity, owner in context.source_bindings:
            protect_identity("elevation_binding", identity)
            protect_identity("elevation_owner", owner)
        if self.initial_state_matches_source:
            decoded = project_source_protection(saved_state=self.initial_state)
            unknown |= decoded.unresolved
            for identity in decoded.source_identities:
                protect_identity("saved_reference", identity)
            # The source decoder deliberately does not inspect nested repair references.
            # Read only these existing payload fields; invalid partial records stay unknown.
            def protect_saved_repair(payload: Any) -> None:
                nonlocal unknown
                if payload is None:
                    return
                if not isinstance(payload, Mapping):
                    unknown = True
                    return
                subjects = [payload.get("subject_key")]
                for field_name in ("automatic_primary_references", "manual_secondary_references"):
                    rows = payload.get(field_name, ())
                    if not isinstance(rows, (list, tuple)):
                        unknown = True
                        continue
                    for row in rows:
                        subjects.append(row.get("subject_key") if isinstance(row, Mapping) else None)
                selected = payload.get("selected_template_reference")
                if selected is not None:
                    subjects.append(selected.get("subject_key") if isinstance(selected, Mapping) else None)
                for subject in subjects:
                    handles = subject.get("source_handles") if isinstance(subject, Mapping) else None
                    if (not isinstance(handles, (list, tuple)) or not handles
                            or any(not isinstance(h, str) or not h.strip() for h in handles)):
                        unknown = True
                        continue
                    protect_identity("saved_repair_reference", canonical_source_identity("corner_brace", handles))

            for row in self.initial_state.get("manual_overrides", ()):
                if isinstance(row, Mapping):
                    protect_saved_repair(row.get("corner_brace_repair"))
            for row in self.initial_state.get("excluded_sources", ()):
                if isinstance(row, Mapping) and isinstance(row.get("manual_override"), Mapping):
                    protect_saved_repair(row["manual_override"].get("corner_brace_repair"))
            converted = self.initial_state.get("converted", {})
            if isinstance(converted, Mapping):
                for row in converted.get("corner_braces", ()):
                    if isinstance(row, Mapping):
                        protect_saved_repair(row.get("repair_provenance"))
        elif self.initial_state:
            unknown = True

        output = []
        excluded = {source.identity for source in excluded_sources}
        for handle in roots:
            identity = canonical_source_identity("corner_brace", (handle,))
            bindings = {owner for source, owner in context.source_bindings if source == identity}
            owner = next(iter(bindings)) if len(bindings) == 1 else identity
            records = tuple(record for record in context.records if record.identity == owner)
            assembly_record = None
            source_records: tuple = ()
            source_owner = None  # full joined saved source owning source_records
            if not records and not bindings:
                assembly = context.assembly_owner('corner_brace', (handle,))
                assembled_records = tuple(record for record in context.records
                    if record.role == 'corner_brace' and record.source_identity == assembly)
                if len(assembled_records) == 1:
                    # A real saved full-source record owns this constituent.
                    # Multiple Body records are not one owner; never pick one.
                    assembly_record = assembled_records[0]
                    records = (assembly_record,)
                elif (assembled_records
                      and len({(record.status, record.value_mm) for record in assembled_records}) == 1
                      and (assembly == identity
                           or handle in assembly.partition(':')[2].split('|'))):
                    # Saved formal and catalogue Body records of one exact
                    # saved source (this handle, or the full joined source it
                    # belongs to) that state one and the same fact: no record
                    # is picked, the source itself owns them (as on a fresh
                    # pass). Records that disagree in value or status would
                    # need a choice and stay unproved.
                    source_records = assembled_records
                    if assembly != identity:
                        source_owner = assembly
            if len(records) == 1 and '|' in records[0].source_identity:
                # Existing explicit bindings can name the very same real
                # full-source owner; do not replace them with a joined key.
                if handle in records[0].source_identity.partition(':')[2].split('|'):
                    assembly_record = records[0]
            issues = set()
            elevation_owner = None
            status = "unknown"
            elevation_proof = ""
            initial_values = {value for source, value in context.initial_source_values if source == identity}
            if (len(bindings) > 1 or len(records) > 1 or len(initial_values) > 1
                    or any(type(value) is not int for value in initial_values)):
                issues.add("metadata_conflict")
            elif records:
                record = records[0]
                elevation_owner, status = record.identity, record.status
                elevation_proof = f"Workflow ElevationContext.record:{record.identity}:{record.status}"
            elif source_records:
                owner_source = source_owner or identity
                elevation_owner, status = owner_source, source_records[0].status
                elevation_proof = (f"Workflow ElevationContext.records exact source:{owner_source}:"
                                   f"{len(source_records)}:{status}")
            elif initial_values:
                value = next(iter(initial_values))  # Exactly one existing value, never first-match.
                elevation_owner, status = identity, "active"
                elevation_proof = f"Workflow initial_source_values:{identity}={value}"
            elif context.fresh:
                elevation_owner, status = identity, "active"
                elevation_proof = f"Workflow explicit ElevationContext.fresh default:{identity}"
            if identity in context.unavailable_subjects:
                status = "unknown"
            activity_owner = (records[0].source_identity if len(records) == 1
                              else source_owner or identity)
            root_unknown = unknown or handle in unknown_roots
            authority = "protected" if references[handle] else ("unknown" if root_unknown else "auto-only")
            if handle in partition_nonunique:
                issues.add("partition_nonunique")
            proofs = (
                ("context", f"Workflow._recognize_staged:{self.importer.source_fingerprint}"),
                ("elevation", elevation_proof),
                ("activity", f"Workflow normalized excluded_sources/bound owner:{activity_owner}"),
                ("authority", "Workflow complete manual/pending/excluded/saved/elevation/confirmation snapshot" if not root_unknown else ""),
                ("target", "Workflow existing target references/explicit absence" if not root_unknown else ""),
            ) + ((('assembly', f'Workflow ElevationContext.record full source:{assembly_record.identity}'),)
                 if assembly_record is not None else
                 (('assembly', f'Workflow ElevationContext.records full source:{source_owner}:'
                               f'{len(source_records)}:{status}'),)
                 if source_owner is not None else ())
            output.append(_CornerBraceOperationScope(
                root_key=identity, source_handles=(handle,), elevation_owner=elevation_owner,
                elevation_status=status, activity_owner=activity_owner,
                activity="excluded" if activity_owner in excluded else "active", authority=authority,
                target_owners=tuple(sorted({ref for _, ref in references[handle]})),
                proofs=proofs, protected_references=tuple(sorted(references[handle])),
                complete=not root_unknown, issues=tuple(sorted(issues)),
                assembly_basis=(('preserved_owner', assembly_record.identity),
                                ('source_boundary', assembly_record.source_identity))
                               if assembly_record is not None else
                               (('preserved_owner', source_owner), ('source_boundary', source_owner))
                               if source_owner is not None else (),
            ))
        return tuple(output)

    def _recognize_staged(
        self,
        excluded_sources: Sequence[ExcludedSource],
        manual_overrides: Sequence[Any] = (),
        *,
        layer_roles: Mapping[str, str],
        elevation_state: MemberElevations | None = None,
        progress: ProgressReporter | None = None,
    ) -> tuple[DXFImportResult, ManualReplayReport]:
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        from .corner_brace_activation import _CornerBraceRecognitionOperation, _CornerBraceTemplateRetry
        with _CornerBraceReplayOperation(source_fingerprint=self.importer.source_fingerprint) as operation:
            with _CornerBraceRecognitionOperation(operation, None) as routes:
                while True:
                    try:
                        return self._recognize_staged_with_trace(
                            excluded_sources, manual_overrides, layer_roles=layer_roles,
                            elevation_state=elevation_state, _corner_brace_trace_operation=operation,
                            _corner_brace_routes=routes,
                            **({"progress": progress} if progress is not None else {}),
                        )
                    except _CornerBraceTemplateRetry as failure:
                        routes.restart_after_template_failure(failure)
                        if progress is not None:
                            progress.retry()

    def _recognize_staged_with_trace(
        self,
        excluded_sources: Sequence[ExcludedSource],
        manual_overrides: Sequence[Any] = (),
        *,
        layer_roles: Mapping[str, str],
        elevation_state: MemberElevations | None = None,
        _corner_brace_trace_operation,
        _corner_brace_routes,
        progress: ProgressReporter | None = None,
    ) -> tuple[DXFImportResult, ManualReplayReport]:
        from .elevation_context import ElevationContext
        from .member_elevations import ROLE_COLLECTIONS
        from .source_exclusion import canonical_source_identity
        state = copy.deepcopy(elevation_state) if elevation_state is not None else self._elevation_state()
        if self.world_result is not None and elevation_state is None:
            state.reconcile(replace(self.world_result, layer_classification=layer_roles))
        state.prepare_source_restoration(excluded_sources, hidden_subjects=self.waler_splits.hidden_subjects)
        if self._uses_member_design():
            for key, record in tuple(state.records.items()):
                if (record.status == "active" and record.source_identity in
                        {source.identity for source in getattr(self, "excluded_sources", ())}
                        and resolve_member_design(self.support_design_state.settings, record.role, key).elevation_mm != record.value_mm):
                    state.records[key] = replace(record, status="requires_review", reason="排除期間分區或托梁高程已變更，請明確重設。")
        preserved = self._saved_elevation_independent_subjects | frozenset(
            canonical_source_identity(role, member.source_handles)
            for role, collection in ROLE_COLLECTIONS.items()
            for member in (getattr(self.world_result, collection) if self.world_result is not None else ())
        ) | (frozenset(record.source_identity for record in state.records.values() if record.status in {"active", "dormant"})
             if self.world_result is None and "elevation_independent_subjects" not in self.initial_state else frozenset())
        excluded_roots = {source.identity for source in excluded_sources}
        split_roots = {root.root_source_key for root in self.waler_splits.roots
                       if root.source_fingerprint == self.importer.source_fingerprint}
        recognition_records = tuple(replace(record, status="active", reason="")
            if record.identity in split_roots and record.status == "dormant"
            and record.source_identity not in excluded_roots else record for record in state.records.values())
        context = ElevationContext(recognition_records,
                                   fresh=self.world_result is None and not self.initial_state and not self._uses_member_design(),
                                   preserved_subjects=preserved,
                                   source_bindings=tuple(state.source_bindings.items()),
                                   prepare_unassigned_sources=self._uses_member_design(),
                                   initial_source_values=getattr(self, '_initial_design_values', ()))
        try:
            corner_scope_context = self._corner_brace_scope_context(
                layer_roles, context, excluded_sources, manual_overrides,
            )
        except Exception:
            # Optional proof collection cannot change the existing recognition verdict.
            corner_scope_context = None
        routes = _corner_brace_routes
        corner_scope_context = routes.bind_context(corner_scope_context)
        staged = self.importer.convert(
            layer_roles=layer_roles,
            coordinate_system=CoordinateSystem(),
            material_specs=self.material_specs,
            excluded_sources=excluded_sources,
            elevation_context=context,
            source_protection=self._block_line_source_protection(state, excluded_sources, manual_overrides),
            double_waler_state=(self.world_result.double_waler_state if self.world_result is not None
                                else self._saved_double_waler_state),
            _corner_brace_scope_context=corner_scope_context,
            _corner_brace_trace_sink=_corner_brace_trace_operation,
            _corner_brace_routes=routes,
            **({"progress": progress} if progress is not None else {}),
        )
        # Available only in this staged call. Handoff gate precedes replay
        # integration; never attach views or the owner to result/Workflow state.
        current_corner_traces = _corner_brace_trace_operation.snapshot()
        staged = replace(staged,
            manual_double_support_pairs=self.manual_double_support_data.definitions,
            manual_double_support_errors=self.manual_double_support_data.errors,
            double_support_auto_decisions=tuple(sorted(self.double_support_decisions.items())),
        )
        deferred_overrides = tuple(override for override in manual_overrides
            if override.corner_brace_repair is not None
            and override.corner_brace_repair.target_waler_identity.startswith("["))
        root_overrides = tuple(override for override in manual_overrides if override not in deferred_overrides)
        corner_replay_inputs = (dict(
            _saved_result=self.world_result, _saved_views=current_corner_traces,
            _current_views=current_corner_traces, _operation=_corner_brace_trace_operation,
        ) if any(override.corner_brace_repair is not None for override in manual_overrides) else {})
        staged, replay_report = replay_manual_overrides(
            staged,
            root_overrides,
            material_specs=self.material_specs,
            tolerances=self.importer.tolerances,
            review_confirmations=self.review_confirmations,
            confirmation_coordinate_system=self._current_coordinate_system(),
            **corner_replay_inputs,
        )
        if self.waler_splits.operations:
            from .waler_split_operations import update_leaf_inputs
            from .waler_split_replay import replay_waler_splits
            from .waler_identity import waler_subject_identity
            saved_splits = update_leaf_inputs(self.waler_splits, self.world_result) if self.world_result is not None else self.waler_splits
            remaining = list(deferred_overrides)
            def replay_dependencies(current):
                subjects = {waler_subject_identity(member) for member in current.walers}
                ready = tuple(override for override in remaining
                              if override.corner_brace_repair.target_waler_identity in subjects)
                if not ready:
                    return current
                rebuilt, _ = replay_manual_overrides(current, ready, material_specs=self.material_specs,
                    tolerances=self.importer.tolerances, review_confirmations={},
                    confirmation_coordinate_system=self._current_coordinate_system(), **corner_replay_inputs)
                for override in ready:
                    remaining.remove(override)
                return rebuilt
            staged = replay_waler_splits(staged, saved_splits, state, self.importer.tolerances,
                                         replay_dependencies=replay_dependencies)
            if remaining:
                staged, _ = replay_manual_overrides(staged, tuple(remaining), material_specs=self.material_specs,
                    tolerances=self.importer.tolerances, review_confirmations={},
                    confirmation_coordinate_system=self._current_coordinate_system(), **corner_replay_inputs)
        candidates = staged.double_support_candidates
        if self.world_result is not None:
            candidates = preserve_double_support_result_decisions(
                self.world_result,
                staged,
            )
        if self.double_support_decisions:
            candidates = apply_double_support_decisions(
                replace(staged, double_support_candidates=candidates),
                self.double_support_decisions,
            )
        from .corner_brace_elevation import _produce_corner_brace_elevation_bindings
        staged = _produce_corner_brace_elevation_bindings(
            staged, tuple(state.records.values()), _saved_result=self.world_result,
            _saved_state=self.initial_state if self.initial_state_matches_source else None,
            _saved_views=current_corner_traces, _current_views=current_corner_traces,
            _operation=_corner_brace_trace_operation,
        )
        from .elevation_relations import revalidate_elevation_relations
        staged = revalidate_elevation_relations(
            replace(staged, double_support_candidates=candidates),
            self.importer.tolerances,
            column_decisions=tuple(self.column_association_decisions.values()),
            double_support_decisions=self.double_support_decisions,
        )
        if self._uses_member_design() and getattr(self, '_initial_design_values', ()):
            # New sources hand their explicit 0/100 mm values to ordinary
            # settings before the first settings-dependent pair projection,
            # which clears those temporary values (D2).
            self._seed_initial_design_settings(staged)
        # Publish the one (non-idempotent) Body disposition decision before
        # the first pair assessment, so an unfinished winner/loser is never
        # read as a final blocker that revokes and later restores a partner
        # line (D3).  Pair preparation never rewrites what it read; enforce it.
        staged = routes.finalize_result_body_dispositions(staged)
        disposition_inputs = _body_disposition_inputs(staged)
        from .waler_pair_lifecycle import project_waler_lifecycle
        staged = project_waler_lifecycle(self, staged, elevations=state)
        if _body_disposition_inputs(staged) != disposition_inputs:
            raise DXFImportError('角撐本體處置後的正式關係已變更，辨識結果未提交。')
        if self._uses_member_design():
            # Every full recognition (first pass, exclusion/restore, elevation
            # rebuild) follows the current initialization policy (D4).
            from .initial_design_settings import INITIAL_DESIGN_POLICY
            staged = replace(staged, initial_design_geometry_policy=INITIAL_DESIGN_POLICY)
        staged = replace(staged, _corner_brace_review_guard=self._corner_brace_cache_guard(staged, _state=state))
        return staged, replay_report

    def _seen_formal_subjects(self) -> frozenset[tuple[str, str]]:
        """Remembered formal members plus the current result (repairs included)."""
        from .initial_design_settings import formal_subject_keys
        return self._formal_subjects_seen | formal_subject_keys(self.world_result)

    def _settle_late_members(
        self,
        world: DXFImportResult,
        replay: ManualReplayReport,
        *,
        excluded_sources: Sequence[ExcludedSource],
        manual_overrides: Sequence[Any],
        layer_roles: Mapping[str, str],
        base_elevations: MemberElevations,
        seen: frozenset[tuple[str, str]],
        restored_sources: frozenset[str] = frozenset(),
    ) -> tuple[DXFImportResult, ManualReplayReport, ReviewDesignState, MemberElevations | None]:
        """Join late recognized members to their kind's one zone, then re-recognize.

        A zone gives height and height decides connections, so every new
        assignment is recognized again exactly as a manual zone edit would be,
        until no member joins.  Works on a private copy; nothing is published.
        """
        state = self.support_design_state
        if not self._uses_member_design():
            return world, replay, state, None
        from .initial_design_settings import late_member_assignments
        from .member_design_projection import review_design_elevations
        settings = state.settings
        joined: frozenset[str] = frozenset()
        probe = copy.copy(self)
        elevations = None
        rounds = 0
        while True:
            grown = late_member_assignments(world, settings, seen, restored_sources)
            if grown is settings:
                return world, replay, state, elevations
            # Each round adds a new assignment; a re-recognition may reveal
            # more members, so the bound follows the current result.
            rounds += 1
            if rounds > sum(len(getattr(world, name)) for name in ('walers', 'struts', 'braces', 'corner_braces')) + 1:
                raise DXFImportError('後來辨識出的構件分區未收斂，未提交辨識結果。')
            joined |= frozenset(a.member_id for a in grown.assignments[len(settings.assignments):])
            settings = grown
            state = ReviewDesignState(settings)
            elevations = copy.deepcopy(base_elevations)
            elevations.reconcile(world, rebuilt=True)
            elevations = review_design_elevations(elevations, world, settings, reset_keys=joined)
            probe.support_design_state = state
            world, replay = probe._recognize_staged(
                excluded_sources, manual_overrides,
                layer_roles=layer_roles, elevation_state=elevations,
            )

    def _seed_initial_design_settings(self, world: DXFImportResult) -> bool:
        """Grow ordinary settings for this unpublished initialization only.

        The zone/form plan lives on the private prepared copy, is reused by
        later bounded growth of the same new source set and is never saved.
        """
        from .initial_design_settings import initialization_plan, initialize_design_settings
        eligible = frozenset(key for key, _ in self._initial_design_values)
        before = self.support_design_state.settings
        zones, forms = getattr(self, '_initial_design_plan', ({}, {}))
        settings = initialize_design_settings(world, before, eligible,
            reserved_form_ids=self.reserved_form_ids, reserved_zone_names=self.reserved_zone_names,
            initial_zones=zones, initial_forms=forms)
        if settings == before:
            return False
        grown_zones, grown_forms = initialization_plan(before, settings)
        self._initial_design_plan = ({**grown_zones, **zones}, {**grown_forms, **forms})
        self.support_design_state = ReviewDesignState(settings)
        return True

    def recognize_staged(
        self,
        excluded_sources: Sequence[ExcludedSource],
        manual_overrides: Sequence[Any] = (),
        *,
        layer_roles: Mapping[str, str],
    ) -> tuple[DXFImportResult, ManualReplayReport]:
        """Expose non-mutating recognition for staging and compatibility tests."""

        self.require_no_pending_source_exclusions()
        return self._recognize_staged(
            excluded_sources,
            manual_overrides,
            layer_roles=layer_roles,
        )

    def install_staged_recovery(
        self,
        world_result: DXFImportResult,
        *,
        layer_roles: Mapping[str, str],
        excluded_sources: Sequence[ExcludedSource],
        double_support_decisions: Mapping[
            DoubleSupportSourceIdentity,
            bool,
        ],
        review_confirmations: Mapping[str, str],
        manual_replay_report: ManualReplayReport,
    ) -> None:
        """Install one already-validated candidate stage into this workflow.

        Recovery matching and decision classification stay in the recovery
        planner. This method only uses the workflow's existing rebuild and
        confirmation-validation boundary to make the candidate stage live.
        """

        self.require_no_pending_source_exclusions()
        if (
            str(world_result.source_fingerprint).strip().upper()
            != str(self.importer.source_fingerprint).strip().upper()
        ):
            raise DXFImportError("候選辨識結果與目前 DXF 來源不一致。")
        decisions = dict(double_support_decisions)
        candidates = apply_double_support_decisions(world_result, decisions)
        if candidates != world_result.double_support_candidates:
            world_result = rebuild_component_associations(
                replace(world_result, double_support_candidates=candidates),
                self.importer.tolerances,
            )
        self.layer_roles = dict(layer_roles)
        self.world_result = world_result
        self.waler_splits = world_result.waler_splits
        self.excluded_sources = tuple(excluded_sources)
        self.double_support_decisions = decisions
        self.review_confirmations = dict(review_confirmations)
        self.last_manual_replay_report = manual_replay_report
        self._rebuild_derived_state()
        self.revision += 1

    def _new_source_values(self, layer_roles: Mapping[str, str]):
        from .initial_design_settings import initial_source_values
        document = getattr(self.importer, 'document', None)
        sources = tuple((str(e.dxf.handle), str(e.dxf.layer)) for e in document.modelspace()) if document is not None else ()
        known = self._saved_elevation_independent_subjects | self._initial_design_seen_sources
        # Protected records and exact existing identities also establish that
        # these are not new sources, even when the design value was cleared.
        if hasattr(self, 'member_elevations'):
            known |= frozenset(r.source_identity for r in self.member_elevations.records.values())
        if self.world_result is not None:
            from .member_elevations import ROLE_COLLECTIONS
            known |= frozenset(canonical_source_identity(role, m.source_handles)
                for role, collection in ROLE_COLLECTIONS.items() for m in getattr(self.world_result, collection))
            known |= frozenset(canonical_source_identity(role, m.source_handles)
                               for role, m in self.world_result.source_member_catalogue)
        return initial_source_values(sources, layer_roles, known)

    def recognize(self, layer_roles: Mapping[str, str], *,
                  progress_callback: ProgressCallback | None = None) -> ReviewMutation:
        progress = ProgressReporter(progress_callback) if progress_callback is not None else None
        progress_options = {"progress": progress} if progress is not None else {}
        if progress is not None:
            progress("prepare")
        if not self._uses_member_design():
            return self._recognize_current(layer_roles, **progress_options)
        self.require_no_pending_source_exclusions()
        revision = self.revision
        fingerprint = self.importer.source_fingerprint
        prepared = copy.copy(self)
        prepared.member_elevations = copy.deepcopy(self.member_elevations)
        prepared.review_confirmations = dict(self.review_confirmations)
        prepared.candidate_point_store = copy.deepcopy(self.candidate_point_store)
        prepared._initial_design_values = self._new_source_values(layer_roles)
        mutation = prepared._recognize_current(layer_roles, **progress_options)
        # A preserved CornerBrace record without any current subject stays for
        # review (missing()); only real identity collisions abort the commit.
        elevations = prepared.member_elevations
        if elevations.collisions - elevations.unowned_corner_brace_records():
            raise DXFImportError('DXF 來源身分碰撞，辨識與初始設定未提交。')
        prepared._initial_design_seen_sources |= frozenset(key for key, _ in prepared._initial_design_values)
        del prepared._initial_design_values
        prepared.__dict__.pop('_initial_design_plan', None)
        if self.revision != revision or self.importer.source_fingerprint != fingerprint:
            raise DXFImportError('DXF Review 已變更，初始化未提交。')
        self.__dict__.update(prepared.__dict__)
        return mutation

    def _recognize_current(self, layer_roles: Mapping[str, str], *,
                           progress: ProgressReporter | None = None) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        before_confirmed = self._confirmed_snapshot()
        had_world, seen_before = self.world_result is not None, self._seen_formal_subjects()
        if self.world_result is not None:
            overrides = capture_manual_overrides(self.world_result)
        elif self.initial_state_matches_source:
            overrides = manual_overrides_from_review_state(self.initial_state)
        else:
            overrides = self._cached_manual_overrides
        try:
            staged, replay_report = self._recognize_staged(
                self.excluded_sources,
                overrides,
                layer_roles=layer_roles,
                **({"progress": progress} if progress is not None else {}),
            )
        except Exception as exc:
            # Preserve the current observable dialog contract for a failed
            # normal recognition pass.  Exclusion staging uses a separate path
            # and never clears the active result.
            from .corner_brace_activation import _CornerBraceCanonicalFailure
            if isinstance(exc, _CornerBraceCanonicalFailure):
                raise
            if dict(layer_roles) == self.layer_roles:
                self.world_result = None
                self._rebuild_derived_state()
                self.revision += 1
            # A failed classification edit must not discard committed truth.
            raise
        if self._uses_member_design() and getattr(self, '_initial_design_values', ()):
            self._seed_initial_design_settings(staged)
        if had_world:
            # Only re-recognition of an existing result; never the first pass
            # or Resume, which have no live memory to compare with.
            staged, replay_report, self.support_design_state, _ = self._settle_late_members(
                staged, replay_report, excluded_sources=self.excluded_sources,
                manual_overrides=overrides, layer_roles=layer_roles,
                base_elevations=self._elevation_state(), seen=seen_before,
            )
        staged_elevations = self._elevation_state()
        staged_elevations.reconcile(staged, rebuilt=True)
        if self.world_result is None and not self.initial_state:
            if not self._uses_member_design():
                staged_elevations.initialize_fresh_subjects()
        self.layer_roles = dict(layer_roles)
        self.world_result = staged
        self.waler_splits = staged.waler_splits
        self.member_elevations = staged_elevations
        self.excluded_sources = staged.excluded_sources
        self.last_manual_replay_report = replay_report
        self._rebuild_derived_state()
        if self._uses_member_design() and getattr(self, '_initial_design_values', ()):
            # Derived recognition may expose additional auxiliary subjects.
            # Grow only ordinary settings, with a finite monotone bound; never
            # publish a bootstrap context or rerun membership on old subjects.
            eligible = frozenset(key for key, _ in self._initial_design_values)
            bound = len(eligible) + sum(len(getattr(self.world_result, collection))
                for collection in ('walers', 'struts', 'braces', 'corner_braces', 'beams')) + 1
            for _ in range(bound):
                seed_view = replace(self.world_result, elevation_context=replace(
                    self.world_result.elevation_context, initial_source_values=self._initial_design_values))
                if not self._seed_initial_design_settings(seed_view):
                    break
                self._rebuild_derived_state()
            else:
                raise DXFImportError('DXF 初始設定未收斂，未提交辨識結果。')
        self.revision += 1
        return self._mutation_result(
            before_confirmed,
            manual_replay=replay_report,
        )

    def reapply_coordinate_system(self, mode: str | None = None) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        before_confirmed = self._confirmed_snapshot()
        self._rebuild_derived_state(coordinate_mode=mode)
        return self._mutation_result(before_confirmed, changed=False)

    def set_coordinate_origin(self, point: Point | None) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        before_confirmed = self._confirmed_snapshot()
        normalized = None if point is None else (float(point[0]), float(point[1]))
        if normalized == self.selected_origin_world:
            return ReviewMutation(changed=False)
        self.selected_origin_world = normalized
        self._rebuild_derived_state()
        self.revision += 1
        return self._mutation_result(before_confirmed)

    def set_import_mode(self, mode: str) -> bool:
        self.require_no_pending_source_exclusions()
        normalized = str(mode or "replace").strip().lower()
        if normalized not in {"replace", "append"}:
            normalized = "replace"
        changed = normalized != self.import_mode
        self.import_mode = normalized
        return changed

    def double_support_settings_draft(self) -> DoubleSupportSettingsDraft:
        self.require_no_pending_source_exclusions()
        from uuid import uuid4
        from .pair_settings_transaction import settings_baseline
        return DoubleSupportSettingsDraft(self.revision, self.manual_double_support_data.definitions,
            source_fingerprint=str(self.importer.source_fingerprint).strip().upper(),
            double_waler_baseline=(self.world_result.double_waler_state if self.world_result is not None
                                   else self._saved_double_waler_state),
            settings_baseline=settings_baseline(self), waler_settings_baseline=self.waler_pair_settings,
            operation_token=str(uuid4()))

    def _double_support_draft_world(self, draft: DoubleSupportSettingsDraft) -> DXFImportResult:
        self.require_no_pending_source_exclusions()
        if draft.revision != self.revision:
            raise DXFImportError("雙路支撐草稿已失效，請關閉並重新開啟設定。")
        if self.world_result is None:
            raise DXFImportError("請先辨識 DXF 構件。")
        from .pair_settings_transaction import require_settings_baseline
        require_settings_baseline(self, draft)
        if self.world_result.double_waler_state != draft.double_waler_baseline:
            raise DXFImportError("雙圍令來源或解除狀態已變更，請重新開啟設定。")
        assemblies = {member.double_waler.assembly_key for member in self.world_result.walers
                      if member.double_waler is not None}
        if (len(set(draft.unpair_double_walers)) != len(draft.unpair_double_walers)
                or not set(draft.unpair_double_walers) <= assemblies):
            raise DXFImportError("只能解除目前唯一辨識的雙圍令來源。")
        if (str(self.world_result.source_fingerprint).strip().upper() != draft.source_fingerprint
                or str(self.importer.source_fingerprint).strip().upper() != draft.source_fingerprint):
            raise DXFImportError("DXF 來源已變更，請重新開啟雙路支撐設定。")
        baseline = set(self.manual_double_support_data.definitions)
        decisions = dict(self.double_support_decisions)
        for item in baseline - set(draft.manual_pairs):
            decisions[item.identity] = False
        for identity in draft.excluded_auto_pairs:
            decisions[identity] = False
        world = replace(
            copy.deepcopy(self.world_result), manual_double_support_pairs=draft.manual_pairs,
            double_support_auto_decisions=tuple(sorted(decisions.items())),
            double_waler_state=replace(self.world_result.double_waler_state, suppressed_assemblies=tuple(sorted(
                set(self.world_result.double_waler_state.suppressed_assemblies) | set(draft.unpair_double_walers)))),
        )
        from .pair_settings_transaction import has_waler_intentions, prepare_draft_walers
        if has_waler_intentions(self, draft):
            world = prepare_draft_walers(self, draft, world).result
        else:
            from .double_waler_contact_refresh import refresh_double_waler_contacts
            world = refresh_double_waler_contacts(world, self.importer.tolerances)
        return rebuild_double_support_projection(world, self.importer.tolerances)

    def waler_pair_draft_projection(self, draft: DoubleSupportSettingsDraft) -> WalerPairProjection:
        return self.waler_pair_draft_preparation(draft).projection

    def waler_pair_draft_preparation(self, draft: DoubleSupportSettingsDraft) -> WalerPairPreparation:
        """Expose one disposable assessment and its exact staged engineering facts."""
        from .pair_settings_transaction import prepare_draft_walers
        return prepare_draft_walers(self, draft, self._double_support_draft_world(draft))

    def assess_double_waler_addition(self, draft: DoubleSupportSettingsDraft,
                                     definition: WalerPairDefinition) -> WalerPairResolution:
        from .pair_settings_transaction import assess_draft_waler_addition
        return assess_draft_waler_addition(self, draft, definition)

    def add_double_waler_to_draft(self, draft: DoubleSupportSettingsDraft,
                                 definition: WalerPairDefinition) -> DoubleSupportSettingsDraft:
        from .pair_settings_transaction import add_waler_to_draft
        return add_waler_to_draft(self, draft, definition)

    def remove_double_waler_from_draft(self, draft: DoubleSupportSettingsDraft,
                                      definition: WalerPairDefinition, *, origin: str) -> DoubleSupportSettingsDraft:
        from .pair_settings_transaction import remove_waler_from_draft
        return remove_waler_from_draft(self, draft, definition, origin=origin)

    def rebuild_double_waler_in_draft(self, draft: DoubleSupportSettingsDraft,
                                      previous: WalerPairDefinition,
                                      current: WalerPairDefinition) -> DoubleSupportSettingsDraft:
        """Explicitly resolve one changed-content record and assess current sources."""
        from .pair_settings_transaction import rebuild_waler_in_draft
        return rebuild_waler_in_draft(self, draft, previous, current)

    def double_waler_draft_settings(self, draft: DoubleSupportSettingsDraft):
        from .double_waler_settings import double_waler_settings
        return double_waler_settings(self._double_support_draft_world(draft))

    def unpair_double_waler_in_draft(self, draft: DoubleSupportSettingsDraft, assembly_key: str) -> DoubleSupportSettingsDraft:
        from .waler_pair_lifecycle import has_waler_settings
        if has_waler_settings(self) and self.waler_pair_draft_projection(draft).quarantine.locked:
            raise DXFImportError("圍令設定資料已鎖定，不能部分修改。")
        settings = self.double_waler_draft_settings(draft)
        if not any(setting.assembly_key == assembly_key and not setting.suppressed for setting in settings):
            raise DXFImportError("此雙圍令來源已失效或已解除。")
        return replace(draft, unpair_double_walers=tuple(sorted((*draft.unpair_double_walers, assembly_key))))

    def double_support_draft_settings(self, draft: DoubleSupportSettingsDraft) -> tuple[DoubleSupportSetting, ...]:
        return self._double_support_draft_world(draft).double_support_settings

    def assess_double_support_addition(self, draft: DoubleSupportSettingsDraft,
                                      definition: ManualDoubleSupportPair) -> DoubleSupportAssessment:
        world = self._double_support_draft_world(draft)
        return assess_manual_double_support_pair(world, definition, self.importer.tolerances,
                                                occupied=double_support_occupation(world.double_support_settings))

    def double_support_addition_options(self, draft: DoubleSupportSettingsDraft) -> tuple[tuple[Strut, ...], Mapping[str, str]]:
        world = self._double_support_draft_world(draft)
        occupied = double_support_occupation(world.double_support_settings)
        choices = double_support_member_choices(world)
        available, unavailable = [], {}
        for member in choices:
            identity = tuple(sorted(set(handle.strip().upper() for handle in member.source_handles)))
            if identity in occupied:
                unavailable[member.id] = occupied[identity]
            else:
                available.append(member)
        return tuple(available), MappingProxyType(unavailable)

    def double_support_setting_detail(self, setting: DoubleSupportSetting) -> str:
        assessment = assess_manual_double_support_pair(self.world_result, setting.definition, self.importer.tolerances)
        return self.double_support_assessment_detail(assessment)

    def double_support_assessment_detail(self, assessment: DoubleSupportAssessment) -> str:
        world = self.world_result
        lines = ["來源：" + " / ".join("、".join(source) for source in assessment.definition.identity)]
        for identifier in (assessment.first_strut_id, assessment.second_strut_id):
            member = next((member for member in world.struts if member.id == identifier), None)
            if member is not None:
                value = world.elevation_context.reading("strut", member).value_mm if world.elevation_context else None
                lines.append(f"{identifier}：圍令 {member.from_waler or '未定'} → {member.to_waler or '未定'}；高程 {value if value is not None else '未定'} mm")
        measurement = assessment.measurement
        if measurement:
            lines.append(f"間距 {measurement.centerline_spacing:g} mm；角差 {measurement.angle_difference_deg:g}°；"
                         f"重疊 {measurement.overlap_ratio:.1%}；長差 {measurement.length_difference:g} mm")
        return "\n".join((*lines, *assessment.reasons, *assessment.reminders))

    def add_double_support_to_draft(self, draft: DoubleSupportSettingsDraft,
                                   definition: ManualDoubleSupportPair) -> DoubleSupportSettingsDraft:
        if self.manual_double_support_data.unknown_block is not None:
            raise DXFImportError("人工配對保存格式未知，請先檢查保存檔；原始資料已保留。")
        assessment = self.assess_double_support_addition(draft, definition)
        if not assessment.valid:
            raise DXFImportError("；".join(assessment.reasons))
        return replace(draft, manual_pairs=tuple(sorted((*draft.manual_pairs, definition))))

    def remove_double_support_from_draft(self, draft: DoubleSupportSettingsDraft,
                                        definition: ManualDoubleSupportPair, *, origin: str) -> DoubleSupportSettingsDraft:
        settings = self.double_support_draft_settings(draft)
        if not any(item.definition == definition and item.origin == origin for item in settings):
            raise DXFImportError("原配對已變更，請重新開啟設定。")
        if origin == "manual":
            return replace(draft, manual_pairs=tuple(item for item in draft.manual_pairs if item != definition))
        if origin != "auto":
            raise DXFImportError("未知的配對來源。")
        return replace(draft, excluded_auto_pairs=tuple(sorted(set((*draft.excluded_auto_pairs, definition.identity)))))

    def commit_double_support_settings(self, draft: DoubleSupportSettingsDraft) -> ReviewMutation:
        world = self._double_support_draft_world(draft)
        baseline = set(self.manual_double_support_data.definitions)
        current_auto = {item.identity for item in self.world_result.double_support_settings if item.origin == "auto"}
        if not set(draft.excluded_auto_pairs) <= current_auto:
            raise DXFImportError("只能排除目前正式自動配對，請重新開啟設定。")
        # Validate new definitions against the final retained settings, including
        # baseline auto occupation before the new definition could suppress it.
        retained_world = self._double_support_draft_world(replace(
            draft, manual_pairs=tuple(item for item in draft.manual_pairs if item in baseline)))
        occupied = double_support_occupation(retained_world.double_support_settings)
        for item in draft.manual_pairs:
            if item not in baseline:
                assessment = assess_manual_double_support_pair(world, item, self.importer.tolerances, occupied=occupied)
                if not assessment.valid:
                    raise DXFImportError("；".join(assessment.reasons))
                outcome = next(setting for setting in world.double_support_settings if setting.definition == item)
                if not outcome.valid:
                    raise DXFImportError("；".join(outcome.reasons))
                occupied.update(double_support_occupation((outcome,)))
        if self.manual_double_support_data.unknown_block is not None and draft.manual_pairs != self.manual_double_support_data.definitions:
            raise DXFImportError("人工配對保存格式未知，原資料已保留，不能覆寫。")
        from .pair_settings_transaction import commit_settings_world
        return commit_settings_world(self, draft, world)

    def cancel_legacy_double_support_decision(self, identity: DoubleSupportSourceIdentity,
                                            *, expected_revision: int) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if expected_revision != self.revision or self.double_support_decisions.get(identity) is not True:
            raise DXFImportError("原自動配對決策已變更，請重新整理問題資訊。")
        before = self._confirmed_snapshot()
        prepared = copy.copy(self)
        prepared.double_support_decisions = dict(self.double_support_decisions)
        prepared.double_support_decisions[identity] = False
        prepared.review_confirmations = dict(self.review_confirmations)
        prepared.candidate_point_store = copy.deepcopy(self.candidate_point_store)
        from .elevation_relations import revalidate_elevation_relations
        prepared.world_result = revalidate_elevation_relations(
            self.world_result, self.importer.tolerances,
            column_decisions=tuple(self.column_association_decisions.values()),
            double_support_decisions=prepared.double_support_decisions,
        )
        prepared._rebuild_derived_state()
        prepared.revision += 1
        mutation = prepared._mutation_result(before)
        self.__dict__.update(prepared.__dict__)
        return mutation

    def legacy_double_support_decisions_for_problem(self, record: ProblemRecord | None) -> tuple[DoubleSupportSourceIdentity, ...]:
        if record is None or record.code != "DOUBLE_SUPPORT_LEGACY_REQUIRES_REVIEW":
            return ()
        handles = {handle.strip().upper() for handle in record.source_handles}
        return tuple(identity for identity, accepted in self.double_support_decisions.items()
                     if accepted and {handle for source in identity for handle in source} == handles)

    def commit_double_support_candidates(
        self,
        updated: Sequence[Any],
        *,
        cancel_decisions: Sequence[str] = (),
        expected_revision: int | None = None,
    ) -> ReviewMutation:
        """Legacy candidate adapter; the settings UI uses the typed draft command."""
        self.require_no_pending_source_exclusions()
        if expected_revision is not None and expected_revision != self.revision:
            raise DXFImportError("雙路支撐草稿已失效，請重新開啟設定。")
        if self.world_result is None or self.result is None:
            return ReviewMutation(changed=False)
        decisions = dict(self.double_support_decisions)
        for identifier in cancel_decisions:
            candidate = next((candidate for candidate in self.world_result.double_support_candidates
                              if candidate.id == identifier), None)
            identity = double_support_candidate_identity(self.world_result, candidate) if candidate is not None else None
            if identity is None or decisions.get(identity) is not True:
                raise DXFImportError("原人工雙路決策已變更，請重新開啟設定。")
            decisions[identity] = False
        requested = {
            item.id: item
            for item in updated
            if item.qualification_status == "eligible"
        }
        updated = tuple(
            replace(item, accepted=requested[item.id].accepted)
            if item.qualification_status == "eligible" and item.id in requested
            else item
            for item in self.world_result.double_support_candidates
        )
        previous_by_id = {
            item.id: item for item in self.result.double_support_candidates
        }
        changed = tuple(
            item
            for item in updated
            if item.id in previous_by_id
            and item.qualification_status == "eligible"
            and previous_by_id[item.id].accepted != item.accepted
        )
        if not changed and decisions == self.double_support_decisions:
            return ReviewMutation(changed=False)
        before_confirmed = self._confirmed_snapshot()
        for item in changed:
            identity = double_support_candidate_identity(self.world_result, item)
            if identity is not None:
                decisions[identity] = item.accepted
        from .elevation_relations import revalidate_elevation_relations
        world = revalidate_elevation_relations(
            replace(self.world_result, double_support_candidates=updated),
            self.importer.tolerances,
            column_decisions=tuple(self.column_association_decisions.values()),
            double_support_decisions=decisions,
        )
        self.world_result = world
        self.double_support_decisions = decisions
        self._rebuild_derived_state(rebuild_associations=False)
        self.revision += 1
        return self._mutation_result(before_confirmed)

    def double_support_decision(self, candidate_id: str) -> bool | None:
        if self.world_result is None:
            return None
        candidate = next((candidate for candidate in self.world_result.double_support_candidates
                          if candidate.id == candidate_id), None)
        identity = double_support_candidate_identity(self.world_result, candidate) if candidate is not None else None
        return self.double_support_decisions.get(identity)

    def validate_candidate_change(
        self,
        member_id: str,
        start_point_id: str,
        end_point_id: str,
    ) -> tuple[Any, ...]:
        member = self.member_by_id(member_id)
        if member is None or self.result is None:
            raise DXFImportError("請先選取構件。")
        return validate_candidate_point_pair(
            member,
            start_point_id,
            end_point_id,
            self.importer.tolerances,
            self.result.walers,
            elevation_context=self.result.elevation_context,
        )

    def apply_candidate_change(
        self,
        member_id: str,
        start_point_id: str,
        end_point_id: str,
        selection_source: str,
    ) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        before_confirmed = self._confirmed_snapshot()
        state = SelectionState(
            selected_component_id=member_id,
            pending_start_point_id=start_point_id,
            pending_end_point_id=end_point_id,
            pending_selection_source=selection_source,
        )
        start = self.candidate_point_store.get(member_id, start_point_id)
        end = self.candidate_point_store.get(member_id, end_point_id)
        if start is None or end is None:
            raise DXFImportError("待套用候選點不在 CandidatePointStore 中。")
        target = next(
            (
                member
                for member in self.world_result.braces
                if member.id == member_id
            ),
            None,
        )
        replacement_baseline = None
        if isinstance(target, Brace):
            replacement_baseline = baseline_for_visible_brace_edit(
                self.world_result,
                member_id,
                start.world_point,
                end.world_point,
                self.importer.tolerances,
            )
        staged = apply_candidate_point_selection(
            self.world_result,
            state.selected_component_id,
            state.pending_start_point_id,
            state.pending_end_point_id,
            self.importer.tolerances,
            selection_source=state.pending_selection_source,
        )
        if replacement_baseline is not None:
            staged_brace = next(
                (item for item in staged.braces if item.id == member_id),
                None,
            )
            if (
                staged_brace is None
                or not staged_brace.has_formal_connection
                or staged_brace.from_waler
                != replacement_baseline.from_waler_id
                or staged_brace.to_waler != replacement_baseline.to_waler_id
                or tuple(staged_brace.source_handles)
                != replacement_baseline.source_handles
            ):
                raise DXFImportError(
                    f"{member_id} 人工端點未能維持原本兩端正式圍令連接，修改已取消。"
                )
            staged = replace(
                staged,
                brace_adjustment_baselines=tuple(
                    replacement_baseline
                    if item.brace_id == member_id
                    else item
                    for item in staged.brace_adjustment_baselines
                ),
            )
        self.world_result = staged
        self._rebuild_derived_state()
        self.revision += 1
        return self._mutation_result(
            before_confirmed,
            initiating_member_ids=(member_id,),
        )

    def waler_split_eligibility(self, member_id: str) -> ParentEligibilityAssessment:
        from .waler_split import ParentEligibilityAssessment, committed_split_facts

        if self.world_result is None:
            return ParentEligibilityAssessment("", ("請先完成 DXF 辨識。",))
        if self.pending_mutation_disabled_reason():
            return ParentEligibilityAssessment("", ("請先套用或取消待排除來源。",))
        try:
            return self.waler_split_baseline(member_id).assessment
        except ValueError as exc:
            return ParentEligibilityAssessment("", (str(exc),))

    def waler_split_baseline(self, member_id: str) -> PreSplitProtectionFacts:
        from .waler_split import committed_split_facts, evidence_signature
        from .waler_split_operations import update_leaf_inputs

        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        facts = committed_split_facts(self.world_result, member_id, self.importer.tolerances,
            revision=self.revision, state=update_leaf_inputs(self.waler_splits, self.world_result))
        if str(self.world_result.source_fingerprint).strip().upper() != str(self.importer.source_fingerprint).strip().upper():
            facts = replace(facts, assessment=replace(facts.assessment,
                reasons=(*facts.assessment.reasons, "DXF 來源已變更，請重新辨識後再切割。")))
        owner = self._elevation_state()
        record = owner.records.get(facts.parent_subject)
        reading = owner.reading("waler", member_id)
        if (record is None or record.status != "active" or not reading.is_set
                or record.source_identity != facts.root_source_key):
            facts = replace(facts, assessment=replace(facts.assessment,
                reasons=(*facts.assessment.reasons, "請先設定父段實際中心高程，不能使用組值歷史補值。")))
        elif self.world_result.elevation_context is not None and self.world_result.elevation_context.reading("waler", next(
                member for member in self.world_result.walers if member.id == member_id)).value_mm != reading.value_mm:
            facts = replace(facts, assessment=replace(facts.assessment,
                reasons=(*facts.assessment.reasons, "父段高程與目前工程投影不一致，請重新整理。")))
        return replace(facts, parent_input_signature=evidence_signature((facts.parent_input_signature, owner.to_data(),
                                                                         asdict(self.importer.tolerances))))

    def plan_waler_split(self, member_id: str, distance_mm: Any, *,
                         expected_baseline: PreSplitProtectionFacts | None = None) -> WalerSplitPlan:
        from .waler_split_transaction import plan_split

        try:
            return plan_split(self, member_id, distance_mm, expected_baseline=expected_baseline)
        except ValueError as exc:
            raise DXFImportError(str(exc)) from exc

    def commit_waler_split(self, plan: WalerSplitPlan) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if plan.token in self._committed_waler_split_tokens:
            return ReviewMutation(False)
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        current = self.waler_split_baseline(plan.member_id)
        if current != plan.pre or str(self.importer.source_fingerprint) != plan.pre.source_fingerprint:
            raise DXFImportError("圍令或必要連接已變更，請重新開啟切割視窗。")
        return self._commit_waler_split_projection(plan, tuple(
            member.id for member in plan.prepared.world_result.walers
            if getattr(member, "split_subject", None) is not None
            and member.split_subject.identity in plan.post.child_subjects))

    def plan_cancel_last_waler_split(self) -> WalerSplitCancelPlan | None:
        from .waler_split_transaction import plan_cancel

        try:
            return plan_cancel(self)
        except ValueError as exc:
            raise DXFImportError(str(exc)) from exc

    def commit_cancel_last_waler_split(self, plan: WalerSplitCancelPlan | None) -> ReviewMutation:
        from .waler_split_transaction import cancel_facts

        self.require_no_pending_source_exclusions()
        if plan is None or plan.token in self._committed_waler_split_tokens:
            return ReviewMutation(False)
        if (not self.waler_splits.operations or cancel_facts(self) != plan.pre
                or str(self.importer.source_fingerprint) != plan.pre.source_fingerprint):
            raise DXFImportError("切割紀錄或目前連接已變更，請重新取消切割。")
        return self._commit_waler_split_projection(plan, (plan.restored_parent_id,) if plan.restored_parent_id else ())

    def _commit_waler_split_projection(self, plan: WalerSplitPlan | WalerSplitCancelPlan,
                                      initiating_ids: tuple[str, ...]) -> ReviewMutation:
        from .waler_split_transaction import staged_projection_signature
        if staged_projection_signature(plan.prepared) != plan.staged_signature:
            raise DXFImportError("切割 staged 資料已變更，未提交；請重新操作。")
        before_confirmed = self._confirmed_snapshot()
        snapshot = self.__dict__.copy()
        try:
            self._adopt_waler_split_plan(plan)
            self.revision = snapshot["revision"] + 1
            self._committed_waler_split_tokens = self._committed_waler_split_tokens | {plan.token}
            return self._mutation_result(before_confirmed, initiating_member_ids=initiating_ids)
        except Exception:
            self.__dict__.clear()
            self.__dict__.update(snapshot)
            raise

    def _adopt_waler_split_plan(self, plan: WalerSplitPlan | WalerSplitCancelPlan) -> None:
        # All fallible projections are already built; keep adoption plain.
        for name in ("world_result", "result", "problem_records", "review_items", "review_confirmations",
                     "candidate_point_store", "member_elevations", "waler_splits", "coordinate_valid", "excluded_sources",
                     "support_design_state"):
            setattr(self, name, getattr(plan.prepared, name))

    @staticmethod
    def _source_engineering_line_projection_signature(
        target: SourceEngineeringLineRepairTarget,
        world_start: Point,
        world_end: Point,
        world_result: DXFImportResult,
        result: DXFImportResult,
        records: Sequence[ProblemRecord],
        items: Sequence[ReviewItem],
        confirmations: Mapping[str, str],
        store: CandidatePointStore,
    ) -> str:
        from .waler_split import evidence_signature

        return evidence_signature({
            "target": asdict(target),
            "line": (world_start, world_end),
            "world_result": asdict(world_result),
            "result": asdict(result),
            "problem_records": [asdict(item) for item in records],
            "review_items": [asdict(item) for item in items],
            "confirmations": dict(confirmations),
            "candidate_points": [asdict(item) for item in store.points()],
            "candidate_components": store.component_ids(),
        })

    def plan_source_engineering_line_repair(
        self,
        target: SourceEngineeringLineRepairTarget,
        world_start: Point,
        world_end: Point,
        *,
        request_adoption_id: str,
    ) -> SourceEngineeringLineRepairPlan:
        """Prepare one create/update repair without mutating live workflow state."""

        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if target.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新指定 CAD 工程線。")
        fingerprint = str(self.world_result.source_fingerprint).strip().upper()
        if fingerprint != target.source_fingerprint:
            raise DXFImportError("DXF 來源已變更，請重新指定 CAD 工程線。")
        adoption = str(request_adoption_id).strip()
        if not adoption:
            raise DXFImportError("缺少 CAD repair request adoption identity。")

        normalized_start = float(world_start[0]), float(world_start[1])
        normalized_end = float(world_end[0]), float(world_end[1])
        staged_world, member = rebuild_source_engineering_line_member(
            self.world_result,
            target,
            normalized_start,
            normalized_end,
            self.importer.tolerances,
        )
        staged_result = apply_coordinate_system(
            staged_world, self._current_coordinate_system(),
        )
        records = build_problem_records(staged_result, self.importer.tolerances)
        items = build_review_items(staged_result, records)
        confirmations = valid_review_confirmations(
            staged_result, items, self.review_confirmations,
        )
        before_confirmed = self._confirmed_snapshot()
        after_confirmed = {
            identity: item.display_id
            for item in items
            if (identity := review_confirmation_identity(item)) is not None
            and review_item_is_confirmed(staged_result, item, confirmations)
        }
        invalidated = tuple(
            display_id
            for identity, display_id in before_confirmed.items()
            if identity not in after_confirmed and display_id != member.id
        )
        store = CandidatePointStore(self.candidate_point_store.tolerance)
        store.rebuild((
            *staged_result.walers,
            *staged_result.struts,
            *staged_result.braces,
            *staged_result.columns,
            *staged_result.beams,
            *staged_result.corner_braces,
        ))
        signature = self._source_engineering_line_projection_signature(
            target,
            normalized_start,
            normalized_end,
            staged_world,
            staged_result,
            records,
            items,
            confirmations,
            store,
        )
        return SourceEngineeringLineRepairPlan(
            target=target,
            request_adoption_id=adoption,
            world_start=normalized_start,
            world_end=normalized_end,
            member_id=member.id,
            world_result=staged_world,
            result=staged_result,
            problem_records=records,
            review_items=items,
            review_confirmations=confirmations,
            invalidated_confirmations=tuple(dict.fromkeys(invalidated)),
            candidate_point_store=store,
            projection_signature=signature,
        )

    def commit_source_engineering_line_repair(
        self,
        plan: SourceEngineeringLineRepairPlan,
        *,
        request_adoption_id: str,
    ) -> ReviewMutation:
        """Rebuild guards, compare the prepared projection, then adopt atomically."""

        if str(request_adoption_id).strip() != plan.request_adoption_id:
            raise DXFImportError("CAD repair request 已失效，請重新指定。")
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if str(self.importer.source_fingerprint).strip().upper() != plan.target.source_fingerprint:
            raise DXFImportError("DXF 來源已變更，請重新指定 CAD 工程線。")
        prepared_signature = self._source_engineering_line_projection_signature(
            plan.target,
            plan.world_start,
            plan.world_end,
            plan.world_result,
            plan.result,
            plan.problem_records,
            plan.review_items,
            plan.review_confirmations,
            plan.candidate_point_store,
        )
        if prepared_signature != plan.projection_signature:
            raise DXFImportError("Source repair prepared state 已被修改，請重新預覽。")
        current = self.plan_source_engineering_line_repair(
            plan.target,
            plan.world_start,
            plan.world_end,
            request_adoption_id=plan.request_adoption_id,
        )
        if current.projection_signature != plan.projection_signature:
            raise DXFImportError("Source repair staged projection 已變更，請重新預覽。")

        before_confirmed = self._confirmed_snapshot()
        snapshot = self.__dict__.copy()
        try:
            self.world_result = plan.world_result
            self.result = plan.result
            self.problem_records = plan.problem_records
            self.review_items = plan.review_items
            self.review_confirmations = dict(plan.review_confirmations)
            self.candidate_point_store = plan.candidate_point_store
            self.coordinate_valid = True
            self.revision = snapshot["revision"] + 1
            return self._mutation_result(
                before_confirmed,
                initiating_member_ids=(plan.member_id,),
            )
        except Exception:
            self.__dict__.clear()
            self.__dict__.update(snapshot)
            raise

    def plan_waler_source_engineering_line_repair(
        self,
        target: WalerSourceTarget,
        world_start: Point,
        world_end: Point,
        *,
        request_adoption_id: str,
    ) -> WalerSourceEngineeringLineRepairPlan:
        """Stage a pristine unresolved-root repair without mutating live state."""

        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if not target.is_source_create or target.split_subject is not None:
            raise DXFImportError("此交易只接受 pristine root source target。")
        if target.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新指定 CAD 工程線。")
        fingerprint = str(self.world_result.source_fingerprint).strip().upper()
        if fingerprint != target.source_fingerprint:
            raise DXFImportError("DXF 來源已變更，請重新指定 CAD 工程線。")
        adoption = str(request_adoption_id).strip()
        if not adoption:
            raise DXFImportError("缺少 CAD repair request adoption identity。")

        occupancy = resolve_waler_source_occupancy(
            self.world_result, target.source_handles,
        )
        if occupancy.signature != target.occupancy_signature:
            raise DXFImportError("Waler source subject occupancy 已變更，請重新指定。")
        if not occupancy.eligible_for_source_create:
            raise DXFImportError(occupancy.reason or "Waler source 已被工程 subject 佔用。")
        baseline = resolve_waler_source_baseline(
            self.world_result, target.source_handles,
        ).require()
        staged_world = formalize_waler_source_engineering_line(
            self.world_result,
            baseline,
            world_start,
            world_end,
            input_kind="cad_manual",
            tolerances=self.importer.tolerances,
        )
        matches = tuple(
            member for member in staged_world.walers
            if normalize_source_handles(member.source_handles) == target.source_handles
            and member.split_subject is None
        )
        if len(matches) != 1 or matches[0].engineering_line_authority != "manual_repair":
            raise DXFImportError("Source-create 未產生唯一的人工正式圍令。")
        member_id = matches[0].id
        staged_result = apply_coordinate_system(staged_world, self._current_coordinate_system())
        records = build_problem_records(staged_result, self.importer.tolerances)
        items = build_review_items(staged_result, records)
        confirmations = valid_review_confirmations(
            staged_result, items, self.review_confirmations,
        )
        before_confirmed = self._confirmed_snapshot()
        after_confirmed = {
            identity: item.display_id
            for item in items
            if (identity := review_confirmation_identity(item)) is not None
            and review_item_is_confirmed(staged_result, item, confirmations)
        }
        invalidated = tuple(
            display_id for identity, display_id in before_confirmed.items()
            if identity not in after_confirmed and display_id != member_id
        )
        store = CandidatePointStore(self.candidate_point_store.tolerance)
        store.rebuild((
            *staged_result.walers, *staged_result.struts, *staged_result.braces,
            *staged_result.columns, *staged_result.beams, *staged_result.corner_braces,
        ))
        return WalerSourceEngineeringLineRepairPlan(
            target=target,
            request_adoption_id=adoption,
            world_start=(float(world_start[0]), float(world_start[1])),
            world_end=(float(world_end[0]), float(world_end[1])),
            baseline=baseline,
            member_id=member_id,
            world_result=staged_world,
            result=staged_result,
            problem_records=records,
            review_items=items,
            review_confirmations=confirmations,
            invalidated_confirmations=tuple(dict.fromkeys(invalidated)),
            candidate_point_store=store,
        )

    def commit_waler_source_engineering_line_repair(
        self,
        plan: WalerSourceEngineeringLineRepairPlan,
        *,
        request_adoption_id: str,
    ) -> ReviewMutation:
        """Revalidate and atomically adopt a staged source-created Waler."""

        if str(request_adoption_id).strip() != plan.request_adoption_id:
            raise DXFImportError("CAD repair request 已失效，請重新指定。")
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        importer_fingerprint = str(self.importer.source_fingerprint).strip().upper()
        if importer_fingerprint != plan.target.source_fingerprint:
            raise DXFImportError("DXF 來源已變更，請重新指定 CAD 工程線。")
        current = self.plan_waler_source_engineering_line_repair(
            plan.target,
            plan.world_start,
            plan.world_end,
            request_adoption_id=plan.request_adoption_id,
        )
        if (
            current.baseline != plan.baseline
            or current.member_id != plan.member_id
            or current.world_result != plan.world_result
            or current.result != plan.result
            or current.problem_records != plan.problem_records
            or current.review_items != plan.review_items
            or dict(current.review_confirmations) != dict(plan.review_confirmations)
        ):
            raise DXFImportError("Waler source repair staged result 已變更，請重新預覽。")

        before_confirmed = self._confirmed_snapshot()
        snapshot = self.__dict__.copy()
        try:
            # Every fallible projection was built and compared above.  The
            # ready candidate store is adopted with the remaining Review state.
            self.world_result = plan.world_result
            self.result = plan.result
            self.problem_records = plan.problem_records
            self.review_items = plan.review_items
            self.review_confirmations = dict(plan.review_confirmations)
            self.candidate_point_store = plan.candidate_point_store
            self.coordinate_valid = True
            self.revision = snapshot["revision"] + 1
            return self._mutation_result(
                before_confirmed,
                initiating_member_ids=(plan.member_id,),
            )
        except Exception:
            self.__dict__.clear()
            self.__dict__.update(snapshot)
            raise

    def plan_waler_engineering_line_repair(
        self,
        member_id: str,
        start_point_id: str,
        end_point_id: str,
        input_kind: str,
        *,
        selected_candidate_id: str = "",
        request_adoption_id: str = "",
    ) -> WalerEngineeringLineRepairPlan:
        """Stage an explicit Waler formalization without mutating live state."""

        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        matches = tuple(
            waler for waler in self.world_result.walers if waler.id == member_id
        )
        if len(matches) != 1 or not is_waler_engineering_line_repair_eligible(matches[0]):
            raise DXFImportError("此圍令不可採用人工正式工程線。")
        target = matches[0]
        source = normalize_source_handles(target.source_handles)
        if not source:
            raise DXFImportError("圍令來源 identity 不得為空。")
        start = self.candidate_point_store.get(member_id, start_point_id)
        end = self.candidate_point_store.get(member_id, end_point_id)
        if start is None or end is None:
            raise DXFImportError("待採用候選點不在 CandidatePointStore 中。")

        staged_world = formalize_waler_engineering_line(
            self.world_result,
            source,
            start.world_point,
            end.world_point,
            input_kind=input_kind,
            tolerances=self.importer.tolerances,
            selected_candidate_id=selected_candidate_id,
            subject_key=target.split_subject,
        )
        if self.waler_splits.operations:
            from .waler_split_operations import update_leaf_inputs
            from .waler_split_validation import revalidate_active_cuts
            split_state = update_leaf_inputs(self.waler_splits, staged_world)
            staged_world = revalidate_active_cuts(replace(staged_world, waler_splits=split_state), self.importer.tolerances)
        staged_result = apply_coordinate_system(
            staged_world,
            self._current_coordinate_system(),
        )
        records = build_problem_records(staged_result, self.importer.tolerances)
        items = build_review_items(staged_result, records)
        confirmations = valid_review_confirmations(
            staged_result,
            items,
            self.review_confirmations,
        )
        before_confirmed = self._confirmed_snapshot()
        after_confirmed = {
            identity: item.display_id
            for item in items
            if (identity := review_confirmation_identity(item)) is not None
            and review_item_is_confirmed(staged_result, item, confirmations)
        }
        invalidated = tuple(
            display_id
            for identity, display_id in before_confirmed.items()
            if identity not in after_confirmed and display_id != member_id
        )
        return WalerEngineeringLineRepairPlan(
            base_revision=self.revision,
            source_fingerprint=str(self.world_result.source_fingerprint),
            member_id=member_id,
            source_handles=source,
            start_point_id=start_point_id,
            end_point_id=end_point_id,
            world_start=start.world_point,
            world_end=end.world_point,
            input_kind=input_kind,
            selected_candidate_id=selected_candidate_id,
            world_result=staged_world,
            result=staged_result,
            problem_records=records,
            review_items=items,
            review_confirmations=confirmations,
            invalidated_confirmations=tuple(dict.fromkeys(invalidated)),
            request_adoption_id=str(request_adoption_id).strip(),
        )

    def commit_waler_engineering_line_repair(
        self,
        plan: WalerEngineeringLineRepairPlan,
        *,
        request_adoption_id: str = "",
    ) -> ReviewMutation:
        """Commit a still-current staged Waler decision atomically."""

        self.require_no_pending_source_exclusions()
        if plan.request_adoption_id and str(request_adoption_id).strip() != plan.request_adoption_id:
            raise DXFImportError("CAD repair request 已失效，請重新指定。")
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if plan.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新預覽圍令正式工程線。")
        current_fingerprint = str(self.world_result.source_fingerprint)
        importer_fingerprint = str(self.importer.source_fingerprint)
        if (
            current_fingerprint.strip().upper()
            != plan.source_fingerprint.strip().upper()
            or importer_fingerprint.strip().upper()
            != plan.source_fingerprint.strip().upper()
        ):
            raise DXFImportError("DXF 來源已變更，請重新預覽圍令正式工程線。")
        current = self.plan_waler_engineering_line_repair(
            plan.member_id,
            plan.start_point_id,
            plan.end_point_id,
            plan.input_kind,
            selected_candidate_id=plan.selected_candidate_id,
            request_adoption_id=plan.request_adoption_id,
        )
        if (
            current.source_handles != plan.source_handles
            or current.world_start != plan.world_start
            or current.world_end != plan.world_end
            or current.world_result != plan.world_result
        ):
            raise DXFImportError("圍令候選線或來源 identity 已變更，請重新預覽。")

        before_confirmed = self._confirmed_snapshot()
        self.world_result = plan.world_result
        self.waler_splits = plan.world_result.waler_splits
        self.result = plan.result
        self.problem_records = plan.problem_records
        self.review_items = plan.review_items
        self.review_confirmations = dict(plan.review_confirmations)
        self.coordinate_valid = True
        self.candidate_point_store.rebuild(self.all_members())
        self.revision += 1
        mutation = self._mutation_result(
            before_confirmed,
            initiating_member_ids=(plan.member_id,),
        )
        return mutation

    def add_cad_candidate_line(
        self,
        member_id: str,
        start: Point,
        end: Point,
    ) -> tuple[str, str, ReviewMutation]:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        before_confirmed = self._confirmed_snapshot()
        self.world_result, start_id, end_id = add_cad_candidate_points(
            self.world_result,
            member_id,
            start,
            end,
            self.importer.tolerances,
        )
        self._rebuild_derived_state()
        self.revision += 1
        mutation = self._mutation_result(
            before_confirmed,
            initiating_member_ids=(member_id,),
        )
        return start_id, end_id, mutation

    def set_material_spec(
        self,
        member_id: str,
        material_spec: str,
    ) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if self._uses_member_design():
            raise DXFImportError("材料規格請透過設計分區與型式設定。")
        if getattr(self, "support_design_state", None) is not None and any(
            member.id == member_id for member in self.world_result.struts
        ):
            raise DXFImportError("支撐材料請透過設計分區與型式設定。")
        before_confirmed = self._confirmed_snapshot()
        self.world_result = set_member_material_spec(
            self.world_result,
            member_id,
            material_spec,
        )
        self._rebuild_derived_state()
        self.revision += 1
        return self._mutation_result(
            before_confirmed,
            initiating_member_ids=(member_id,),
        )

    def plan_column_association_repair(
        self,
        column_id: str,
    ) -> ColumnAssociationRepairPlan:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        matches = [column for column in self.world_result.columns if column.id == column_id]
        if len(matches) != 1:
            raise DXFImportError("所選中間柱已不存在，請重新預覽。")
        column = matches[0]
        source = normalize_source_handles(column.source_handles)
        if not source or sum(normalize_source_handles(item.source_handles) == source for item in self.world_result.columns) != 1:
            raise DXFImportError("中間柱來源身分不唯一，無法安全修補。")
        saved = self.column_association_decisions.get(source)
        repair = ambiguous_column_repair_options(
            column, self.world_result.struts, self.importer.tolerances,
            double_support_candidates=self.world_result.double_support_candidates,
        )
        if repair.reason:
            if saved is None:
                raise DXFImportError(f"此中間柱目前不可修補：{repair.reason}。")
            ids_by_source = {
                normalize_source_handles(strut.source_handles): strut.id for strut in self.world_result.struts
                if strut.source_handles
            }
            candidate_sources = saved.candidate_strut_sources
            return ColumnAssociationRepairPlan(
                self.revision, source, column.id,
                tuple(ids_by_source.get(item, "") for item in candidate_sources),
                candidate_sources, (), self.world_result.source_fingerprint,
                "requires_review", (),
            )
        struts_by_id = {strut.id: strut for strut in self.world_result.struts}
        candidate_ids = tuple(option[1] for option in repair.options)
        candidate_sources = tuple(normalize_source_handles(struts_by_id[item].source_handles) for item in candidate_ids)
        if any(
            not handles
            or sum(normalize_source_handles(strut.source_handles) == handles for strut in self.world_result.struts) != 1
            for handles in candidate_sources
        ):
            raise DXFImportError("候選支撐來源身分不唯一，無法安全修補。")
        selected_ids = tuple(
            strut.id for strut in self.world_result.struts
            if saved is not None and normalize_source_handles(strut.source_handles) in saved.selected_strut_sources
        )
        status = "unresolved"
        if saved is not None:
            status = "requires_review" if any(
                item.code == "COLUMN_ASSOCIATION_REQUIRES_REVIEW"
                and normalize_source_handles(item.source_handles) == source
                for item in self.world_result.messages
            ) else "repaired"
        return ColumnAssociationRepairPlan(
            self.revision, source, column.id, candidate_ids,
            candidate_sources, repair.options,
            self.world_result.source_fingerprint, status, selected_ids,
        )

    def _stage_column_repair(
        self,
        decisions: Mapping[tuple[str, ...], ColumnAssociationDecision],
    ) -> tuple[DXFImportResult, DXFImportResult, tuple[ProblemRecord, ...], tuple[ReviewItem, ...], dict[str, str], CandidatePointStore]:
        assert self.world_result is not None and self.result is not None
        from .waler_pair_lifecycle import has_waler_settings, project_waler_lifecycle
        from .candidate_points import rebuild_component_associations_from_contacts
        associate = rebuild_component_associations_from_contacts if has_waler_settings(self) else rebuild_component_associations
        staged_world = associate(
            project_waler_lifecycle(self, self.world_result), self.importer.tolerances,
            column_decisions=tuple(decisions.values()),
        )
        staged_result = apply_coordinate_system(staged_world, self.result.coordinate_system)
        records = build_problem_records(staged_result, self.importer.tolerances)
        items = build_review_items(staged_result, records)
        confirmations = valid_review_confirmations(staged_result, items, self.review_confirmations)
        store = CandidatePointStore(self.candidate_point_store.tolerance)
        store.rebuild(self._result_members_for_store(staged_result))
        return staged_world, staged_result, records, items, confirmations, store

    def _install_column_repair_stage(
        self,
        decisions: dict[tuple[str, ...], ColumnAssociationDecision],
        stage: tuple[DXFImportResult, DXFImportResult, tuple[ProblemRecord, ...], tuple[ReviewItem, ...], dict[str, str], CandidatePointStore],
    ) -> None:
        self.column_association_decisions = decisions
        (
            self.world_result, self.result, self.problem_records,
            self.review_items, self.review_confirmations,
            self.candidate_point_store,
        ) = stage
        self.revision += 1

    def commit_column_association_repair(
        self,
        plan: ColumnAssociationRepairPlan,
        selected_strut_ids: Sequence[str],
    ) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if plan.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新預覽中間柱關聯。")
        current = self.plan_column_association_repair(plan.column_id)
        if current != plan or current.source_fingerprint != self.importer.source_fingerprint:
            raise DXFImportError("中間柱候選或來源已變更，請重新預覽。")
        selected = tuple(dict.fromkeys(selected_strut_ids))
        if not selected or len(selected) != len(selected_strut_ids) or not set(selected).issubset(current.candidate_strut_ids):
            raise DXFImportError("必須明確選擇列出的第一支、第二支或兩支支撐。")
        source_by_id = dict(zip(current.candidate_strut_ids, current.candidate_strut_sources))
        decision = ColumnAssociationDecision(
            current.column_source_handles, current.candidate_strut_sources,
            tuple(source_by_id[item] for item in selected),
            current.source_fingerprint, current.column_id,
        )
        decisions = dict(self.column_association_decisions)
        decisions[current.column_source_handles] = decision
        before_confirmed = self._confirmed_snapshot()
        stage = self._stage_column_repair(decisions)
        if not any(
            item.code == "COLUMN_ASSOCIATION_MANUALLY_RESOLVED"
            and normalize_source_handles(item.source_handles) == current.column_source_handles
            for item in stage[0].messages
        ):
            raise DXFImportError("人工關聯重新驗證失敗，未採用決策。")
        self._install_column_repair_stage(decisions, stage)
        return self._mutation_result(before_confirmed)

    def withdraw_column_association_repair(
        self,
        plan: ColumnAssociationRepairPlan,
    ) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None or plan.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新預覽中間柱關聯。")
        current = self.plan_column_association_repair(plan.column_id)
        if current != plan or current.column_source_handles not in self.column_association_decisions:
            raise DXFImportError("人工關聯已變更或不存在，請重新預覽。")
        decisions = dict(self.column_association_decisions)
        del decisions[current.column_source_handles]
        before_confirmed = self._confirmed_snapshot()
        stage = self._stage_column_repair(decisions)
        self._install_column_repair_stage(decisions, stage)
        return self._mutation_result(before_confirmed)

    def preview_waler_contact_adjustment(
        self,
        waler_id: str,
        **dimensions: Any,
    ) -> WalerContactAdjustmentPlan:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        return plan_waler_contact_adjustment(
            self.world_result,
            waler_id,
            tolerances=self.importer.tolerances,
            **dimensions,
        )

    def apply_waler_contact_adjustment(
        self,
        waler_id: str,
        **dimensions: Any,
    ) -> ReviewMutation:
        self.require_no_pending_source_exclusions()
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        before_confirmed = self._confirmed_snapshot()
        self.world_result = apply_waler_contact_adjustment(
            self.world_result,
            waler_id,
            tolerances=self.importer.tolerances,
            **dimensions,
        )
        self._rebuild_derived_state()
        self.revision += 1
        return self._mutation_result(
            before_confirmed,
            initiating_member_ids=(waler_id,),
        )

    def plan_corner_brace_repair(
        self,
        item_or_key: ReviewItem | str,
    ) -> CornerBraceRepairPlan:
        """Build a side-effect-free STEP4 CornerBrace repair preview."""

        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識，再修補角撐。")
        item = (
            item_or_key
            if isinstance(item_or_key, ReviewItem)
            else self.review_item_by_key(str(item_or_key))
        )
        if item is None:
            raise DXFImportError("所選角撐檢視項目已不存在。")
        return build_corner_brace_repair_plan(
            self.world_result,
            item,
            base_revision=self.revision,
            review_items=self.review_items,
            confirmations=self.review_confirmations,
            confirmation_result=self.result,
            tolerances=self.importer.tolerances,
        )

    def _corner_brace_repair_item(
        self,
        plan: CornerBraceRepairPlan,
    ) -> ReviewItem | None:
        if self.world_result is None:
            return None
        for item in self.review_items:
            if item.role != "corner_brace":
                continue
            if plan.target_kind == "recognized" and item.member_id != plan.target_member_id:
                continue
            if plan.target_kind == "unresolved" and item.status != "unresolved":
                continue
            try:
                current_key = repair_subject_key(
                    self.world_result,
                    item,
                    self.importer.tolerances,
                )
            except DXFImportError:
                continue
            if current_key == plan.subject_key:
                return item
        return None

    @staticmethod
    def _result_members_for_store(result: DXFImportResult) -> tuple[Any, ...]:
        return (
            *result.walers,
            *result.struts,
            *result.braces,
            *result.columns,
            *result.beams,
            *result.corner_braces,
        )

    def commit_corner_brace_repair(
        self,
        plan: CornerBraceRepairPlan,
        candidate_id: str,
        *,
        explicit_adoption: bool = True,
    ) -> ReviewMutation:
        """Atomically adopt one currently eligible CornerBrace repair."""

        self.require_no_pending_source_exclusions()
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識，再修補角撐。")
        if plan.base_revision != self.revision:
            raise DXFImportError("DXF 檢視狀態已變更，請重新預覽角撐修補。")
        item = self._corner_brace_repair_item(plan)
        if item is None:
            raise DXFImportError("角撐修補目標已變更，請重新預覽。")
        if repair_subject_signature(
            self.world_result,
            item,
            self.importer.tolerances,
        ) != plan.subject_signature:
            raise DXFImportError("角撐修補證據已變更，請重新預覽。")

        # Re-plan from current truth so a saved candidate cannot bypass a
        # changed reference, connection, confirmation or unresolved-create gate.
        current_plan = build_corner_brace_repair_plan(
            self.world_result,
            item,
            base_revision=self.revision,
            review_items=self.review_items,
            confirmations=self.review_confirmations,
            confirmation_result=self.result,
            tolerances=self.importer.tolerances,
        )
        planned_candidate = next(
            (candidate for candidate in plan.candidates if candidate.id == candidate_id),
            None,
        )
        current_candidate = next(
            (
                candidate
                for candidate in current_plan.candidates
                if candidate.id == candidate_id
            ),
            None,
        )
        if planned_candidate is None or current_candidate != planned_candidate:
            raise DXFImportError(
                "角撐修補候選已過期或不再符合資格，請重新預覽。"
            )

        before_confirmed = self._confirmed_snapshot()
        staged_world, repaired_member_id = apply_corner_brace_repair(
            self.world_result,
            item,
            current_plan,
            candidate_id,
            explicit_adoption=explicit_adoption,
            tolerances=self.importer.tolerances,
        )
        staged_elevations = self._elevation_state()
        staged_elevations.reconcile_corner_repair(staged_world, item.member_id, repaired_member_id)
        if plan.target_kind == "unresolved" and not self.initial_state:
            subject = next((subject for subject in staged_elevations.subjects
                            if subject.role == "corner_brace" and subject.member_id == repaired_member_id), None)
            if subject is not None and subject.identity is not None and not any(
                    record.source_identity == subject.source_identity for record in staged_elevations.records.values()):
                staged_elevations.initialize_fresh_subjects(identities=frozenset((subject.identity,)))
        from .elevation_context import ElevationContext
        staged_world = replace(staged_world, elevation_context=ElevationContext(
            tuple(staged_elevations.records.values()),
            source_bindings=tuple(staged_elevations.source_bindings.items()),
            session_values=tuple(staged_elevations.session_values.items()),
        ))
        from .elevation_relations import revalidate_elevation_relations
        staged_world = revalidate_elevation_relations(staged_world, self.importer.tolerances,
            column_decisions=tuple(self.column_association_decisions.values()),
            double_support_decisions=self.double_support_decisions)
        if self.waler_splits.operations:
            from .waler_split_validation import revalidate_active_cuts
            staged_world = revalidate_active_cuts(staged_world, self.importer.tolerances)
        staged_result = apply_coordinate_system(
            staged_world,
            self.result.coordinate_system,
        )
        staged_records = build_problem_records(
            staged_result,
            self.importer.tolerances,
        )
        staged_items = build_review_items(staged_result, staged_records)
        staged_confirmations = valid_review_confirmations(
            staged_result,
            staged_items,
            self.review_confirmations,
        )
        staged_store = CandidatePointStore(self.candidate_point_store.tolerance)
        staged_store.rebuild(self._result_members_for_store(staged_result))

        # The live workflow is changed only after every projection succeeds.
        self.world_result = staged_world
        self.result = staged_result
        self.problem_records = staged_records
        self.review_items = staged_items
        self.review_confirmations = staged_confirmations
        self.candidate_point_store = staged_store
        self.member_elevations = staged_elevations
        self.revision += 1
        return self._mutation_result(before_confirmed)

    def is_review_item_confirmed(self, item: ReviewItem | None) -> bool:
        return bool(
            item is not None
            and self.result is not None
            and review_item_is_confirmed(
                self.result,
                item,
                self.review_confirmations,
            )
        )

    def unconfirmed_formal_review_items(self) -> tuple[ReviewItem, ...]:
        if self.result is None:
            return ()
        return unconfirmed_formal_review_items(
            self.result,
            self.review_items,
            self.review_confirmations,
        )

    def confirm(self, item: ReviewItem) -> bool:
        self.require_no_pending_source_exclusions()
        if self.result is None:
            return False
        updated = confirm_review_item(
            self.result,
            item,
            self.review_confirmations,
        )
        if updated == self.review_confirmations:
            return False
        self.review_confirmations = updated
        self.revision += 1
        return True

    def _current_source_fingerprint(self) -> str:
        if self.world_result is not None:
            return str(self.world_result.source_fingerprint)
        return str(self.importer.source_fingerprint)

    def _refresh_pending_source_exclusion_state(self) -> None:
        draft = getattr(self, "_pending_source_exclusion_draft", None)
        if draft is None:
            world_result = getattr(self, "world_result", None)
            importer = getattr(self, "importer", None)
            fingerprint = str(
                getattr(world_result, "source_fingerprint", "")
                or getattr(importer, "source_fingerprint", "")
            )
            self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
                base_revision=int(getattr(self, "revision", 0)),
                source_fingerprint=fingerprint,
                generation=0,
            )
            return
        if draft.is_empty or draft.state == "STALE":
            return
        if (
            draft.base_revision != self.revision
            or draft.source_fingerprint != self._current_source_fingerprint()
        ):
            self._pending_source_exclusion_draft = replace(draft, state="STALE")

    @property
    def pending_source_exclusion_draft(self) -> PendingSourceExclusionDraft:
        self._refresh_pending_source_exclusion_state()
        return self._pending_source_exclusion_draft

    def pending_source_exclusion_contains(self, item: ReviewItem | str) -> bool:
        identity = (
            item
            if isinstance(item, str)
            else canonical_source_identity(item.role, item.source_handles)
        )
        return identity in self.pending_source_exclusion_draft.identities

    def mark_source_exclusion(
        self,
        item: ReviewItem,
    ) -> PendingSourceExclusionDraft:
        draft = self.pending_source_exclusion_draft
        if draft.state == "STALE":
            raise DXFImportError("待排除來源已失效，請先捨棄後重新選取。")
        current = self.review_item_by_key(item.key)
        if current is None or self.review_item_identity(current) != self.review_item_identity(item):
            raise DXFImportError("選取的來源已變更，請重新選取。")
        if current.status == "excluded":
            raise DXFImportError("此來源已正式排除，不能加入待排除清單。")
        reason = self.source_exclusion_disabled_reason(current)
        if reason:
            raise DXFImportError(reason)
        if self.world_result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        source = excluded_source_from_review_item(current, self.world_result)
        sources = normalize_excluded_sources((*draft.sources, source))
        if sources == draft.sources:
            return draft
        base_revision = draft.base_revision if draft.sources else self.revision
        source_fingerprint = (
            draft.source_fingerprint
            if draft.sources
            else self._current_source_fingerprint()
        )
        self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
            base_revision=base_revision,
            source_fingerprint=source_fingerprint,
            generation=draft.generation + 1,
            sources=sources,
            state="ACTIVE",
        )
        self._active_pending_source_exclusion_plan_token = None
        return self._pending_source_exclusion_draft

    def unmark_source_exclusion(
        self,
        item_or_identity: ReviewItem | str,
    ) -> PendingSourceExclusionDraft:
        draft = self.pending_source_exclusion_draft
        if draft.state == "STALE":
            raise DXFImportError("待排除來源已失效，只能捨棄後重新選取。")
        identity = (
            item_or_identity
            if isinstance(item_or_identity, str)
            else canonical_source_identity(item_or_identity.role, item_or_identity.source_handles)
        )
        sources = tuple(
            source for source in draft.sources if source.identity != identity
        )
        if sources == draft.sources:
            return draft
        self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
            base_revision=(draft.base_revision if sources else self.revision),
            source_fingerprint=(
                draft.source_fingerprint
                if sources
                else self._current_source_fingerprint()
            ),
            generation=draft.generation + 1,
            sources=sources,
            state="ACTIVE" if sources else "EMPTY",
        )
        self._active_pending_source_exclusion_plan_token = None
        return self._pending_source_exclusion_draft

    def discard_pending_source_exclusions(self) -> PendingSourceExclusionDraft:
        draft = self.pending_source_exclusion_draft
        if draft.is_empty and draft.state == "EMPTY":
            return draft
        self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
            base_revision=self.revision,
            source_fingerprint=self._current_source_fingerprint(),
            generation=draft.generation + 1,
        )
        self._active_pending_source_exclusion_plan_token = None
        return self._pending_source_exclusion_draft

    def pending_mutation_disabled_reason(self) -> str:
        if self.pending_source_exclusion_draft.sources:
            return "請先套用或捨棄待排除來源"
        return ""

    def require_no_pending_source_exclusions(self) -> None:
        reason = self.pending_mutation_disabled_reason()
        if reason:
            raise DXFImportError(reason)

    def source_exclusion_disabled_reason(self, item: ReviewItem | None) -> str:
        if item is None:
            return "請先選取 Formal、待修或已排除來源。"
        if not item.role or not normalize_source_handles(item.source_handles):
            return "此項目沒有可安全識別的 DXF 來源，無法使用來源排除。"
        draft = getattr(self, "_pending_source_exclusion_draft", None)
        if draft is None:
            draft = PendingSourceExclusionDraft(0, "", 0)
        else:
            draft = self.pending_source_exclusion_draft
        if draft.state == "STALE":
            return "待排除來源已失效，請先捨棄後重新選取。"
        if item.status == "excluded":
            if draft.sources:
                return "請先套用或捨棄待排除來源"
            return ""
        conflicts = shared_handle_conflicts(
            item,
            self.review_items,
            getattr(self, "world_result", None),
        )
        if not conflicts:
            return ""
        details = "；".join(
            f"Handle {conflict.handle} 同時由 {', '.join(conflict.owner_labels)} 使用"
            for conflict in conflicts
        )
        return f"此來源有共用 Handle，不能安全單獨排除：{details}。"

    @staticmethod
    def _source_geometry_signature(result: DXFImportResult) -> tuple[Any, ...]:
        return tuple(
            (
                geometry.role,
                geometry.source_handle,
                geometry.points,
                geometry.closed,
                geometry.source_layer,
                geometry.source_entity_type,
            )
            for geometry in result.source_geometry
        )

    @staticmethod
    def _source_review_projection(
        items: Sequence[ReviewItem],
    ) -> Mapping[str, tuple[tuple[str, str, str], ...]]:
        """Return the UI-visible review state associated with each source handle."""

        projected: dict[str, list[tuple[str, str, str]]] = {}
        for item in items:
            value = (item.status, item.highest_severity, item.key)
            for handle in normalize_source_handles(item.source_handles):
                projected.setdefault(handle, []).append(value)
        return {
            handle: tuple(sorted(values))
            for handle, values in projected.items()
        }

    def _source_exclusion_effects(
        self,
        *,
        excluded_sources: Sequence[ExcludedSource],
        staged_result: DXFImportResult,
        staged_records: Sequence[ProblemRecord],
        staged_items: Sequence[ReviewItem],
    ) -> ReviewMutationEffects:
        assert self.result is not None
        before_sources = {source.identity: source for source in self.excluded_sources}
        after_sources = {source.identity: source for source in excluded_sources}
        changed_identities = set(before_sources) ^ set(after_sources)

        before_projection = self._source_review_projection(self.review_items)
        after_projection = self._source_review_projection(staged_items)
        before_identity_projection = {
            canonical_source_identity(item.role, item.source_handles): (
                item.status,
                item.highest_severity,
                item.key,
            )
            for item in self.review_items
            if normalize_source_handles(item.source_handles)
        }
        after_identity_projection = {
            canonical_source_identity(item.role, item.source_handles): (
                item.status,
                item.highest_severity,
                item.key,
            )
            for item in staged_items
            if normalize_source_handles(item.source_handles)
        }
        changed_identities.update(
            identity
            for identity in (
                set(before_identity_projection) | set(after_identity_projection)
            )
            if before_identity_projection.get(identity)
            != after_identity_projection.get(identity)
        )
        changed_handles = {
            handle
            for handle in set(before_projection) | set(after_projection)
            if before_projection.get(handle) != after_projection.get(handle)
        }
        for identity in changed_identities:
            source = before_sources.get(identity) or after_sources.get(identity)
            if source is not None:
                changed_handles.update(normalize_source_handles(source.source_handles))

        source_geometry_changed = (
            self._source_geometry_signature(self.result)
            != self._source_geometry_signature(staged_result)
        )
        members_changed = (
            self._result_members_for_store(self.result)
            != self._result_members_for_store(staged_result)
        )
        review_items_changed = self.review_items != tuple(staged_items)
        return ReviewMutationEffects(
            committed_revision=self.revision + 1,
            source_geometry_changed=source_geometry_changed,
            source_bounds_changed=source_geometry_changed,
            changed_source_identities=tuple(sorted(changed_identities)),
            changed_source_handles=tuple(sorted(changed_handles)),
            excluded_source_identities=tuple(sorted(after_sources)),
            engineering_members_changed=members_changed,
            problems_changed=self.problem_records != tuple(staged_records),
            review_items_changed=review_items_changed,
            candidate_points_changed=members_changed,
            selection_targets_invalidated=review_items_changed or members_changed,
            hit_index_invalidated=bool(changed_handles) or review_items_changed,
        )

    def plan_source_exclusion_change(
        self,
        candidate_exclusions: Sequence[ExcludedSource],
    ) -> SourceExclusionPlan:
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        normalized = normalize_excluded_sources(candidate_exclusions)
        overrides = [*capture_manual_overrides(self.world_result)]
        overrides.extend(
            source.manual_override
            for source in self.excluded_sources
            if source.manual_override is not None
        )
        overrides.extend(
            source.manual_override
            for source in normalized
            if source.manual_override is not None
        )
        staged_world, replay_report = self._recognize_staged(
            normalized,
            overrides,
            layer_roles=self.world_result.layer_classification,
        )
        if staged_world.source_fingerprint != self.world_result.source_fingerprint:
            raise DXFImportError("暫存檢核的 DXF 來源指紋不一致。")
        if self._source_geometry_signature(staged_world) != self._source_geometry_signature(
            self.world_result
        ):
            raise DXFImportError("暫存檢核未完整保留原始 DXF 來源幾何。")
        restored = (frozenset(source.identity for source in self.excluded_sources)
                    - frozenset(source.identity for source in normalized))
        staged_world, replay_report, design_state, _ = self._settle_late_members(
            staged_world, replay_report,
            excluded_sources=normalized, manual_overrides=overrides,
            layer_roles=self.world_result.layer_classification,
            base_elevations=self._elevation_state(),
            seen=self._seen_formal_subjects(), restored_sources=restored,
        )
        prepared = self._prepared_exclusion_derived_state(normalized, staged_world, design_state)
        staged_world = prepared.world_result
        staged_result = prepared.result
        records = prepared.problem_records
        review_items = prepared.review_items
        confirmations = prepared.review_confirmations
        candidate_store = prepared.candidate_point_store
        effects = self._source_exclusion_effects(
            excluded_sources=normalized,
            staged_result=staged_result,
            staged_records=records,
            staged_items=review_items,
        )
        return SourceExclusionPlan(
            base_revision=self.revision,
            excluded_sources=normalized,
            world_result=staged_world,
            result=staged_result,
            problem_records=records,
            review_items=review_items,
            review_confirmations=MappingProxyType(dict(confirmations)),
            candidate_point_store=candidate_store,
            manual_replay=replay_report,
            effects=effects,
            source_fingerprint=self._current_source_fingerprint(),
            elevation_independent_subjects=prepared._saved_elevation_independent_subjects,
            support_design_state=(design_state if design_state is not self.support_design_state else None),
            formal_subjects_seen=prepared._formal_subjects_seen,
        )

    def _prepared_exclusion_derived_state(
        self,
        excluded_sources: tuple[ExcludedSource, ...],
        staged_world: DXFImportResult,
        design_state: ReviewDesignState | None = None,
    ) -> DXFReviewWorkflow:
        """Run the same derived rebuild a full recognition commit runs (D3).

        It works on a private copy, so the staged exclusion equals what
        re-recognizing the saved state produces and a failure leaves the
        live Workflow untouched.
        """
        prepared = copy.copy(self)
        if design_state is not None:
            prepared.support_design_state = design_state
        staged_elevations = prepared._elevation_state()
        staged_elevations.reconcile(staged_world, rebuilt=True)
        prepared.excluded_sources = excluded_sources
        prepared.world_result = staged_world
        prepared.waler_splits = staged_world.waler_splits
        prepared.member_elevations = staged_elevations
        prepared.review_confirmations = dict(self.review_confirmations)
        prepared.candidate_point_store = CandidatePointStore(self.candidate_point_store.tolerance)
        prepared._rebuild_derived_state()
        if (prepared.result is None
                or prepared.result.coordinate_system != self.result.coordinate_system):
            raise DXFImportError("暫存檢核的座標系統不一致，請重新預覽。")
        return prepared

    def plan_pending_source_exclusions(self) -> SourceExclusionPlan:
        draft = self.pending_source_exclusion_draft
        if draft.state == "STALE":
            raise DXFImportError("待排除來源已失效，請先捨棄後重新選取。")
        if draft.is_empty:
            raise DXFImportError("目前沒有待排除來源。")
        candidate_exclusions = normalize_excluded_sources(
            (*self.excluded_sources, *draft.sources)
        )
        plan = self.plan_source_exclusion_change(candidate_exclusions)
        self._pending_source_exclusion_plan_sequence += 1
        token = self._pending_source_exclusion_plan_sequence
        self._active_pending_source_exclusion_plan_token = token
        return replace(
            plan,
            pending_generation=draft.generation,
            pending_source_identities=draft.identities,
            pending_plan_token=token,
        )

    def cancel_pending_source_exclusion_plan(
        self,
        plan: SourceExclusionPlan,
    ) -> None:
        if (
            plan.pending_plan_token is not None
            and plan.pending_plan_token
            == self._active_pending_source_exclusion_plan_token
        ):
            self._active_pending_source_exclusion_plan_token = None

    def plan_source_exclusion_for_item(
        self,
        item: ReviewItem,
    ) -> tuple[SourceExclusionPlan, bool, str]:
        identity = canonical_source_identity(item.role, item.source_handles)
        restoring = item.status == "excluded"
        if restoring:
            self.require_no_pending_source_exclusions()
            candidate_exclusions = tuple(
                source
                for source in self.excluded_sources
                if source.identity != identity
            )
        else:
            if self.world_result is None:
                raise DXFImportError("請先完成 DXF 辨識。")
            candidate_exclusions = (
                *self.excluded_sources,
                excluded_source_from_review_item(item, self.world_result),
            )
        return (
            self.plan_source_exclusion_change(candidate_exclusions),
            restoring,
            identity,
        )

    def commit_source_exclusion_plan(
        self,
        plan: SourceExclusionPlan,
        *,
        initiating_member_ids: Sequence[str] = (),
    ) -> ReviewMutation:
        if plan.pending_generation is None:
            self.require_no_pending_source_exclusions()
        if plan.base_revision != self.revision:
            raise DXFImportError("DXF Review 已變更，請重新預覽來源排除影響。")
        if self.world_result is None or self.result is None:
            raise DXFImportError("請先完成 DXF 辨識。")
        if normalize_excluded_sources(plan.excluded_sources) != plan.excluded_sources:
            raise DXFImportError("來源排除計畫內容無效，請重新預覽。")
        if plan.source_fingerprint != self._current_source_fingerprint():
            raise DXFImportError("DXF 來源已變更，請重新預覽來源排除影響。")
        if plan.pending_generation is not None:
            draft = self.pending_source_exclusion_draft
            expected_exclusions = normalize_excluded_sources(
                (*self.excluded_sources, *draft.sources)
            )
            if (
                draft.state != "ACTIVE"
                or plan.pending_plan_token is None
                or plan.pending_plan_token
                != self._active_pending_source_exclusion_plan_token
                or draft.generation != plan.pending_generation
                or draft.identities != plan.pending_source_identities
                or expected_exclusions != plan.excluded_sources
            ):
                raise DXFImportError("待排除來源已變更，請重新預覽合併影響。")
        if (
            plan.world_result.source_fingerprint
            != self.world_result.source_fingerprint
            or plan.result.source_fingerprint != self.result.source_fingerprint
            or self._source_geometry_signature(plan.world_result)
            != self._source_geometry_signature(self.world_result)
            or plan.result.coordinate_system != self.result.coordinate_system
            or plan.effects.committed_revision != self.revision + 1
        ):
            raise DXFImportError("來源排除計畫已失效或內容不完整，請重新預覽。")
        before_confirmed = self._confirmed_snapshot()
        after_confirmed = self._confirmed_projection(
            plan.result,
            plan.review_items,
            plan.review_confirmations,
        )
        mutation = self._mutation_result(
            before_confirmed,
            initiating_member_ids=initiating_member_ids,
            manual_replay=plan.manual_replay,
            effects=plan.effects,
            after_confirmed=after_confirmed,
        )
        previous = (
            self.excluded_sources,
            self.world_result,
            self.result,
            self.problem_records,
            self.review_items,
            self.last_manual_replay_report,
            self.review_confirmations,
            self.candidate_point_store,
            self.revision,
            self._pending_source_exclusion_draft,
            self.member_elevations,
            self.waler_splits,
            self._saved_elevation_independent_subjects,
            self.support_design_state,
            self._formal_subjects_seen,
        )
        try:
            self._adopt_source_exclusion_plan(plan)
            if plan.pending_generation is not None:
                self._pending_source_exclusion_draft = PendingSourceExclusionDraft(
                    base_revision=self.revision,
                    source_fingerprint=self._current_source_fingerprint(),
                    generation=plan.pending_generation + 1,
                )
                self._active_pending_source_exclusion_plan_token = None
        except Exception:
            (
                self.excluded_sources,
                self.world_result,
                self.result,
                self.problem_records,
                self.review_items,
                self.last_manual_replay_report,
                self.review_confirmations,
                self.candidate_point_store,
                self.revision,
                self._pending_source_exclusion_draft,
                self.member_elevations,
                self.waler_splits,
                self._saved_elevation_independent_subjects,
                self.support_design_state,
                self._formal_subjects_seen,
            ) = previous
            raise
        return mutation

    def _adopt_source_exclusion_plan(self, plan: SourceExclusionPlan) -> None:
        """Adopt a fully built plan using assignment only.

        This small boundary also gives tests a deterministic failure-injection
        point for the rollback safety net around otherwise infallible swaps.
        """

        if plan.support_design_state is not None:
            self.support_design_state = plan.support_design_state
        staged_elevations = self._elevation_state()
        staged_elevations.reconcile(plan.world_result, rebuilt=True)
        self.excluded_sources = plan.excluded_sources
        self.world_result = plan.world_result
        self.waler_splits = plan.world_result.waler_splits
        self.result = plan.result
        self.problem_records = plan.problem_records
        self.review_items = plan.review_items
        self.last_manual_replay_report = plan.manual_replay
        self.review_confirmations = dict(plan.review_confirmations)
        self.candidate_point_store = plan.candidate_point_store
        self.revision = plan.effects.committed_revision
        self.member_elevations = staged_elevations
        if plan.elevation_independent_subjects is not None:
            self._saved_elevation_independent_subjects = plan.elevation_independent_subjects
        if plan.formal_subjects_seen is not None:
            self._formal_subjects_seen = plan.formal_subjects_seen

    @staticmethod
    def review_item_identity(item: ReviewItem) -> str:
        from .waler_identity import review_subject_identity

        return review_subject_identity(item)

    @classmethod
    def review_item_for_identity(
        cls,
        items: Sequence[ReviewItem],
        identity: str,
        *,
        excluded: bool,
    ) -> ReviewItem | None:
        return next(
            (
                item
                for item in items
                if cls.review_item_identity(item) == identity
                and (item.status == "excluded") == excluded
            ),
            None,
        )

    def completion_status(self) -> ReviewCompletionStatus:
        if self.result is None:
            return ReviewCompletionStatus(False, False, 0, 0, 0)
        counts = Counter(message.severity for message in self.result.messages)
        blocking = counts["error"] + counts["critical"]
        return ReviewCompletionStatus(
            coordinate_valid=self.coordinate_valid,
            can_import=self.result.can_import and self.coordinate_valid and not self.missing_elevations(),
            warning_count=counts["warning"],
            blocking_error_count=blocking,
            unconfirmed_count=len(self.unconfirmed_formal_review_items()),
            missing_elevations=self.missing_elevations(),
        )

    def serialize_review_state(
        self,
        *,
        layer_roles: Mapping[str, str] | None = None,
        import_mode: str | None = None,
    ) -> dict[str, Any]:
        if layer_roles is not None:
            from .layer_roles import engineering_role
            try:
                for usage in layer_roles.values():
                    engineering_role(usage)
            except ValueError as exc:
                raise DXFImportError(str(exc)) from exc
            if self.world_result is not None:
                current = self.world_result.layer_classification
                layers = set(current) | set(layer_roles)
                if any(current.get(layer, "ignore") != layer_roles.get(layer, "ignore") for layer in layers):
                    raise DXFImportError("圖層用途尚未成功重新辨識，不能覆寫已提交的來源分類。")
            self.layer_roles = dict(layer_roles)
        if import_mode is not None:
            self.set_import_mode(import_mode)
        self.review_confirmations = (
            valid_review_confirmations(
                self.result,
                self.review_items,
                self.review_confirmations,
            )
            if self.result is not None
            else self.review_confirmations
        )
        if self.result is not None:
            state = self.result.to_debug_dict()
        elif self.initial_state_matches_source:
            state = copy.deepcopy(self.initial_state)
        else:
            state = {}
        replay_source = self.world_result or self.result
        manual_overrides = (
            capture_manual_overrides(replay_source)
            if replay_source is not None
            else manual_overrides_from_review_state(self.initial_state)
        )
        state.update(
            {
                "review_state_version": 2,
                "source_path": str(self.file_path.resolve()),
                "source_fingerprint": self.importer.source_fingerprint,
                "layer_names": list(self.importer.layer_names),
                "layer_classification": dict(self.layer_roles),
                "layer_assignments": [
                    {"layer_name": name, "layer_type": role}
                    for name, role in self.layer_roles.items()
                ],
                "coordinate_system": asdict(self._current_coordinate_system()),
                "import_mode": self.import_mode,
                "excluded_sources": [
                    excluded_source_to_mapping(source) for source in self.excluded_sources
                ],
                "manual_overrides": [
                    manual_override_to_mapping(override) for override in manual_overrides
                ],
                "double_support_decisions": serialize_double_support_decisions(
                    self.double_support_decisions
                ),
                "column_association_decisions": [
                    asdict(decision)
                    for decision in self.column_association_decisions.values()
                ],
                "review_confirmations": serialize_review_confirmations(
                    self.review_confirmations
                ),
            }
        )
        data = self.manual_double_support_data
        from .double_waler_persistence import write_waler_settings
        write_waler_settings(state, self.waler_pair_settings, self.waler_pending_settings)
        if self.manual_double_support_requires_review is not None:
            state["manual_double_support_pairs_requires_review"] = copy.deepcopy(self.manual_double_support_requires_review)
        if data.definitions or data.rejected_entries or data.unknown_block is not None:
            state["manual_double_support_pairs"] = serialize_manual_double_support(data)
        else:
            state.pop("manual_double_support_pairs", None)
        elevations = self._elevation_state()
        if elevations.has_data():
            state["center_elevations"] = elevations.to_data()
        else:
            state.pop("center_elevations", None)
        if self.world_result is not None:
            from .member_elevations import ROLE_COLLECTIONS
            formal_sources = {canonical_source_identity(role, member.source_handles)
                               for role, collection in ROLE_COLLECTIONS.items()
                               for member in getattr(self.world_result, collection) if member.source_handles}
            protected_sources = self._block_line_source_protection(
                elevations, self.excluded_sources, manual_overrides,
            ).source_identities
            if self._uses_member_design():
                # Drawing aliases are protected by their formal owner's full
                # handle set. Saving them as independent members would split
                # an unassigned owner on resume: there is no elevation record
                # to carry its aliases until the user actually sets a value.
                aliases = {source for source, owner in elevations.source_bindings.items()
                           if owner in formal_sources and source not in formal_sources}
                protected_sources = protected_sources - aliases
            subjects = sorted(self._saved_elevation_independent_subjects | formal_sources | protected_sources)
            state["elevation_independent_subjects"] = {"format_version": 1, "subjects": subjects}
        design_state = getattr(self, "support_design_state", None)
        from .waler_split_operations import update_leaf_inputs
        split_state = update_leaf_inputs(self.waler_splits, replay_source) if replay_source is not None else self.waler_splits
        double_state = replay_source.double_waler_state if replay_source is not None else self._saved_double_waler_state
        if double_state.members:
            state["double_waler_state"] = double_state.to_dict()
        else:
            state.pop("double_waler_state", None)
        if split_state.operations:
            state["waler_splits"] = split_state.to_dict()
        else:
            state.pop("waler_splits", None)
        if design_state is not None:
            state["support_design_settings"] = design_state.to_data()
        else:
            state.pop("support_design_settings", None)
        if self.world_result is not None and self.world_result._corner_brace_review_guard:
            # Pause hands this result to Resume, which validates it against
            # this saved state; record the token from the same saved view.
            # The token is a private compare=False cache field: refresh it in
            # place so serialization never replaces the live result object.
            object.__setattr__(self.world_result, '_corner_brace_review_guard',
                               self._corner_brace_cache_guard(self.world_result, _saved_view=state))
        return state
