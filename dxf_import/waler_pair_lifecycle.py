"""Current-source Waler intention replay; serialization never invokes this port."""
from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING
from uuid import uuid4

from .models import DXFImportResult, ValidationMessage
from .waler_pair_models import WalerPairSettings, WalerPairDefinition
from .waler_pair_permission_context import WalerPairReviewContext, evidence_signature
from .waler_pair_projection import prepare_waler_pair_settings, bind_waler_pair_sources, current_waler_pair_relationships
from .waler_pair_engineering import project_pair_design

if TYPE_CHECKING:
    from .review_workflow import DXFReviewWorkflow
    from .models import DoubleSupportSettingsDraft
    from .member_elevations import MemberElevations


QUARANTINE_CODE = 'WALER_PAIR_SETTINGS_QUARANTINED'


def pending_pairs(session: DXFReviewWorkflow, draft: DoubleSupportSettingsDraft | None = None
                  ) -> tuple[WalerPairDefinition, ...]:
    resolved = set(draft.waler_review_resolved) | set(draft.waler_changes.removed) if draft else set()
    return tuple(pair for pair in session.waler_pending_settings.manual_pairs if pair not in resolved)


def has_waler_settings(session: DXFReviewWorkflow) -> bool:
    return session.waler_pair_settings != WalerPairSettings() or session.waler_pending_settings != WalerPairSettings()


def needs_waler_relationship_projection(world: DXFImportResult) -> bool:
    """Automatic pairs also need the scoped path when evidence is blocked.

    A withdrawn child is revalidated on repair, even without manual settings.
    Normal automatic recognition keeps its existing fast association path.
    """
    return (any(a.completion_blocked for a in current_waler_pair_relationships(world))
            or any(m.double_waler is not None and not m.has_available_layout_line for m in world.walers))


def waler_settings_diagnostics(session: DXFReviewWorkflow, world: DXFImportResult) -> DXFImportResult:
    """Completion uses the same source binder; Save never calls this function."""
    settings = session.waler_pair_settings
    if session.waler_pending_settings.quarantine.locked:
        settings = replace(settings, quarantine=session.waler_pending_settings.quarantine)
    messages = tuple(m for m in world.messages if m.code != QUARANTINE_CODE)
    projection = bind_waler_pair_sources(world, settings, requires_review=pending_pairs(session))
    if projection.quarantine.locked:
        messages += (ValidationMessage('error', QUARANTINE_CODE,
            '圍令設定資料需要處理；原資料保留，可暫停保存，不能完成匯入。'),)
    pending = pending_pairs(session)
    if (world.waler_pair_settings == settings and world.waler_pairs_requires_review == pending
            and world.messages == messages):
        return world
    return replace(world, waler_pair_settings=settings, waler_pairs_requires_review=pending, messages=messages)


def project_waler_lifecycle(session: DXFReviewWorkflow, world: DXFImportResult, *,
                            elevations: MemberElevations | None = None) -> DXFImportResult:
    """Revoke old grants, bind both sources and rederive from current facts."""
    from .pair_settings_transaction import settings_review_inputs
    review = settings_review_inputs(session)
    if elevations is not None:
        review['center_elevations'] = elevations.to_data()
    # Recognition calls this before final Review elevation publication. Assess
    # with that operation's design/elevation inputs, not the previous session.
    current = project_pair_design(world, review)
    if not has_waler_settings(session) and not needs_waler_relationship_projection(current):
        return world
    settings = session.waler_pair_settings
    if session.waler_pending_settings.quarantine.locked:
        settings = replace(settings, quarantine=session.waler_pending_settings.quarantine)
    world = replace(world, messages=tuple(m for m in world.messages if m.code != QUARANTINE_CODE))
    context = WalerPairReviewContext(session.revision, session.importer.source_fingerprint,
                                     evidence_signature((world, settings, pending_pairs(session))), str(uuid4()))
    staged = prepare_waler_pair_settings(world, settings, context, tolerances=session.importer.tolerances,
                                         review_state=review, requires_review=pending_pairs(session))
    return waler_settings_diagnostics(session, staged.result)
