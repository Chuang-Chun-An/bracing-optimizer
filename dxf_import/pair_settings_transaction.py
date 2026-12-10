"""Private staging for the shared support/Waler settings transaction.

Workflow remains the sole live intention owner. No persistence or UI wiring is
performed here; source-backed Waler proofs live only for this operation.
"""
from __future__ import annotations

from copy import deepcopy
from dataclasses import dataclass, is_dataclass, replace
from uuid import uuid4
from typing import TYPE_CHECKING, Any

from .models import DXFImportError, DXFImportResult, DoubleSupportSettingsDraft, GeometryTolerances
from .waler_pair_models import WalerPairSettings, WalerPairDefinition, WalerPairState, WalerPairResolution
from .waler_pair_permission_context import WalerPairReviewContext, evidence_signature
from .waler_pair_projection import (
    WalerPairPreparation, prepare_waler_pair_settings, assess_waler_pair_addition,
)
from .waler_pair_lifecycle import pending_pairs, has_waler_settings

if TYPE_CHECKING:
    from .review_workflow import DXFReviewWorkflow, ReviewMutation


@dataclass(frozen=True)
class _SettingsSourceFacts:
    source_fingerprint: str
    layer_names: tuple[str, ...]
    tolerances: GeometryTolerances


def _owned_payload(session: DXFReviewWorkflow) -> dict[str, Any]:
    return {key: value for key, value in session.__dict__.items()
            if key not in {'importer', 'file_path'}}


def settings_baseline(session: DXFReviewWorkflow) -> str:
    """Include every Workflow owner/cache, not only its revision or pair list."""
    values = {key: (value.__dict__ if hasattr(value, '__dict__') and not is_dataclass(value) else value)
              for key, value in _owned_payload(session).items()}
    return evidence_signature((values, str(session.file_path), session.importer.source_fingerprint,
                               session.importer.layer_names, session.importer.tolerances))


def require_settings_baseline(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft) -> None:
    if (not isinstance(draft, DoubleSupportSettingsDraft) or not draft.operation_token
            or draft.settings_baseline != settings_baseline(session)
            or draft.waler_settings_baseline != session.waler_pair_settings):
        raise DXFImportError('雙頁設定或來源基準已變更，請關閉並重新開啟設定。')


def settings_review_inputs(session: DXFReviewWorkflow) -> dict[str, Any]:
    state = {'center_elevations': session._elevation_state().to_data()}
    if session.support_design_state is not None:
        state['support_design_settings'] = session.support_design_state.to_data()
    return state


def has_waler_intentions(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft) -> bool:
    return (has_waler_settings(session)
            or bool(draft.waler_changes.added or draft.waler_changes.removed or draft.waler_changes.excluded
                    or draft.waler_review_resolved))


def prepare_draft_walers(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                         world: DXFImportResult) -> WalerPairPreparation:
    try:
        settings = session.waler_pair_settings
        pending_locked = session.waler_pending_settings.quarantine.locked
        if pending_locked:
            if draft.waler_review_resolved:
                raise DXFImportError('待確認圍令原資料已鎖定，不能部分修改。')
            settings = replace(settings, quarantine=session.waler_pending_settings.quarantine)
        context = WalerPairReviewContext(draft.revision, draft.source_fingerprint, draft.settings_baseline,
                                         draft.operation_token + ':' + str(uuid4()))
        prepared = prepare_waler_pair_settings(world, settings, context,
            tolerances=session.importer.tolerances, review_state=settings_review_inputs(session),
            draft=draft.waler_changes, requires_review=pending_pairs(session, draft))
        return replace(prepared, effective_settings=session.waler_pair_settings) if pending_locked else prepared
    except ValueError as exc:
        raise DXFImportError(str(exc)) from exc


def assess_draft_waler_addition(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                                definition: WalerPairDefinition) -> WalerPairResolution:
    if session.waler_pending_settings.quarantine.locked:
        raise DXFImportError('待確認圍令原資料已鎖定，不能部分修改。')
    if not isinstance(definition, WalerPairDefinition):
        raise DXFImportError('請從目前既有圍令建立兩支來源配對，不能以任意文字建立設定。')
    world = session._double_support_draft_world(draft)
    settings = session.waler_pair_settings
    if draft.waler_review_resolved:
        settings = settings.with_intents(
            manual_pairs=tuple(pair for pair in settings.manual_pairs if pair not in draft.waler_review_resolved),
            excluded_auto_pairs=tuple(set(settings.excluded_auto_pairs) | set(draft.waler_review_resolved)))
    try:
        context = WalerPairReviewContext(draft.revision, draft.source_fingerprint,
                                         draft.settings_baseline, str(uuid4()))
        return assess_waler_pair_addition(world, settings, definition, context,
            tolerances=session.importer.tolerances, review_state=settings_review_inputs(session), draft=draft.waler_changes,
            requires_review=pending_pairs(session, draft))
    except ValueError as exc:
        raise DXFImportError(str(exc)) from exc


def add_waler_to_draft(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                        definition: WalerPairDefinition) -> DoubleSupportSettingsDraft:
    if definition in pending_pairs(session, draft):
        raise DXFImportError('來源內容已變更；請明確選取待確認紀錄並重新建立。')
    assessed = assess_draft_waler_addition(session, draft, definition)
    if not assessed.can_add:
        raise DXFImportError('；'.join(issue.message for issue in assessed.issues) or '圍令配對無法安全建立。')
    changes = draft.waler_changes
    # Re-adding a removed committed pair undoes that removal. It does not
    # create a second origin or a synthetic automatic assembly.
    added = set(changes.added)
    if definition not in draft.waler_settings_baseline.manual_pairs or definition in draft.waler_review_resolved:
        added.add(definition)
    return replace(draft, waler_changes=replace(changes,
        added=tuple(sorted(added, key=lambda pair: pair.identity)),
        removed=tuple(pair for pair in changes.removed if pair != definition)))


def rebuild_waler_in_draft(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                            previous: WalerPairDefinition, current: WalerPairDefinition) -> DoubleSupportSettingsDraft:
    session._double_support_draft_world(draft)  # complete baseline/quarantine validation
    if previous not in pending_pairs(session, draft):
        raise DXFImportError('只能重新建立目前待確認的人工圍令紀錄。')
    draft = replace(draft, waler_review_resolved=(*draft.waler_review_resolved, previous))
    if previous != current:
        draft = remove_waler_from_draft(session, draft, previous, origin='manual')
    return add_waler_to_draft(session, draft, current)


def remove_waler_from_draft(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                            definition: WalerPairDefinition, *, origin: str) -> DoubleSupportSettingsDraft:
    projection = session.waler_pair_draft_projection(draft)
    if projection.quarantine.locked:
        raise DXFImportError('圍令設定資料已鎖定，不能部分修改。')
    if not any(item.pair == definition and item.origin == origin
               and item.state not in {WalerPairState.EXCLUDED, WalerPairState.DRAFT_REMOVED}
               for item in projection.resolutions):
        raise DXFImportError('原圍令配對已變更，請重新開啟設定。')
    changes = draft.waler_changes
    if origin == 'manual':
        removed = set(changes.removed)
        if definition in draft.waler_settings_baseline.manual_pairs:
            removed.add(definition)
        return replace(draft, waler_changes=replace(changes,
            added=tuple(pair for pair in changes.added if pair != definition),
            removed=tuple(sorted(removed, key=lambda pair: pair.identity))))
    if origin != 'auto':
        raise DXFImportError('未知的配對來源。')
    return replace(draft, waler_changes=replace(changes,
        excluded=tuple(sorted(set((*changes.excluded, definition)), key=lambda pair: pair.identity))))


def validate_waler_changes(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                           world: DXFImportResult, effective: WalerPairSettings) -> None:
    """Recheck every addition against final retained occupancy before publish."""
    changes = draft.waler_changes
    baseline = session.waler_pair_settings
    if (len(set(draft.waler_review_resolved)) != len(draft.waler_review_resolved)
            or not set(draft.waler_review_resolved) <= set(session.waler_pending_settings.manual_pairs)):
        raise DXFImportError('待確認圍令紀錄已變更。')
    for values in (changes.added, changes.removed, changes.excluded):
        if len(set(values)) != len(values):
            raise DXFImportError('圍令草稿含重複配對，請重新開啟設定。')
    if not set(changes.removed) <= set(baseline.manual_pairs) | set(changes.added):
        raise DXFImportError('只能移除目前人工設定或草稿新增的配對。')
    if not (changes.added or changes.removed or changes.excluded or draft.unpair_double_walers or draft.waler_review_resolved):
        return
    # Inspect the original current automatic settings, not the final graph in
    # which a forged manual pair could already have suppressed automatic rows.
    original = prepare_draft_walers(session, replace(draft, waler_changes=type(changes)()), session.world_result)
    if original.projection.quarantine.locked:
        raise DXFImportError('圍令設定資料已鎖定，不能部分修改。')
    automatic = {item.pair for item in original.projection.resolutions
                 if item.origin == 'auto' and item.state not in {WalerPairState.EXCLUDED, WalerPairState.QUARANTINED}}
    if not set(changes.excluded) <= automatic:
        raise DXFImportError('只能排除目前存在且尚未排除的自動圍令配對。')
    new_pairs = (set(effective.manual_pairs) - set(baseline.manual_pairs)) | set(draft.waler_review_resolved).intersection(effective.manual_pairs)
    retained = effective.with_intents(
        manual_pairs=tuple(pair for pair in effective.manual_pairs if pair not in new_pairs),
        excluded_auto_pairs=effective.excluded_auto_pairs)
    for pair in effective.manual_pairs:
        if pair not in new_pairs:
            continue  # Existing invalid intentions are retained without new authority.
        context = WalerPairReviewContext(draft.revision, draft.source_fingerprint, draft.settings_baseline, str(uuid4()))
        assessed = assess_waler_pair_addition(world, retained, pair, context,
            tolerances=session.importer.tolerances, review_state=settings_review_inputs(session),
            requires_review=pending_pairs(session, draft))
        if not assessed.can_add:
            raise DXFImportError('；'.join(issue.message for issue in assessed.issues) or '圍令配對無法安全建立。')
        retained = retained.with_intents(manual_pairs=(*retained.manual_pairs, pair),
                                         excluded_auto_pairs=retained.excluded_auto_pairs)


def _isolated_session(session: DXFReviewWorkflow) -> DXFReviewWorkflow:
    # Copy the complete owner graph together to preserve internal aliases while
    # eliminating aliases to live state. Settings rebuilding has no DXF reader
    # capability: only immutable source facts are supplied to the private copy.
    prepared = object.__new__(type(session))
    prepared.__dict__.update(deepcopy(_owned_payload(session)))
    prepared.file_path = session.file_path
    prepared.importer = _SettingsSourceFacts(session.importer.source_fingerprint,
        tuple(session.importer.layer_names), session.importer.tolerances)
    return prepared


def commit_settings_world(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft,
                           world: DXFImportResult) -> ReviewMutation:
    from .review_workflow import ReviewMutation
    managed = has_waler_intentions(session, draft)
    staged_walers = prepare_draft_walers(session, draft, world) if managed else None
    effective = staged_walers.effective_settings if staged_walers else session.waler_pair_settings
    validate_waler_changes(session, draft, world, effective)
    pending = session.waler_pending_settings
    removed_pending = set(draft.waler_review_resolved) | set(draft.waler_changes.removed)
    if removed_pending:
        pending = pending.with_intents(manual_pairs=tuple(p for p in pending.manual_pairs if p not in removed_pending),
                                       excluded_auto_pairs=pending.excluded_auto_pairs)
        if not pending.manual_pairs:
            pending = WalerPairSettings()
    if (tuple(sorted(draft.manual_pairs)) == tuple(sorted(session.manual_double_support_data.definitions))
            and dict(world.double_support_auto_decisions) == session.double_support_decisions
            and effective == session.waler_pair_settings
            and pending == session.waler_pending_settings
            and world.double_waler_state == session.world_result.double_waler_state):
        require_settings_baseline(session, draft)
        return ReviewMutation(changed=False)
    before_confirmed = session._confirmed_snapshot()
    prepared = _isolated_session(session)
    prepared.waler_pending_settings = pending
    prepared.manual_double_support_data = replace(prepared.manual_double_support_data,
                                                   definitions=tuple(sorted(draft.manual_pairs)))
    prepared.double_support_decisions = dict(world.double_support_auto_decisions)
    prepared.waler_pair_settings = effective
    prepared.world_result = deepcopy(staged_walers.result if staged_walers else world)
    prepared._saved_double_waler_state = prepared.world_result.double_waler_state
    if managed:
        # Do not let the legacy association wrapper refresh contacts without
        # the configured-pair context and accidentally resurrect an old grant.
        from .candidate_points import rebuild_component_associations_from_contacts
        prepared.world_result = rebuild_component_associations_from_contacts(prepared.world_result,
            prepared.importer.tolerances, column_decisions=tuple(prepared.column_association_decisions.values()))
    prepared._rebuild_derived_state(rebuild_associations=not managed)
    if managed:
        # Review design/elevation/cut projections have now completed. Reassess
        # against these final facts; a late B failure must reject both pages.
        final_draft = replace(draft, waler_settings_baseline=effective, waler_changes=type(draft.waler_changes)())
        checked = prepare_draft_walers(prepared, final_draft, prepared.world_result)
        new_pairs = (set(effective.manual_pairs) - set(session.waler_pair_settings.manual_pairs)) | set(draft.waler_review_resolved).intersection(effective.manual_pairs)
        for item in checked.projection.resolutions:
            if item.origin == 'manual' and item.pair in new_pairs and not item.can_add:
                raise DXFImportError('；'.join(issue.message for issue in item.issues) or '圍令配對最終重驗失敗。')
        if any(evidence_signature(getattr(checked.result, field)) != evidence_signature(getattr(prepared.world_result, field))
               for field in ('walers', 'struts', 'braces')):
            raise DXFImportError('圍令工程線或連接在最終重驗已改變，完整設定未提交。')
    prepared.revision = draft.revision + 1
    mutation = prepared._mutation_result(before_confirmed)
    # Last check follows every callback/rebuild. Publishing invokes no callbacks.
    require_settings_baseline(session, draft)
    session.__dict__.update({key: value for key, value in prepared.__dict__.items() if key != 'importer'})
    return mutation
