"""Read-only Waler intentions, qualification and operation-local permission staging."""
from __future__ import annotations

from collections import Counter, defaultdict
from copy import deepcopy
from dataclasses import dataclass, replace
import math
from typing import Any, Mapping

from bracing_optimizer.application.waler_group_contract import build_waler_group_contract
from .double_waler_contact_refresh import (
    ConfiguredWalerContacts, derive_configured_double_waler_contacts, derive_source_double_waler_contacts,
)
from .double_waler_recognition import double_waler_policy_signature
from .models import DXFImportResult, GeometryTolerances, Waler
from .waler_identity import waler_subject_identity, waler_reference_identity
from .waler_pair_engineering import pair_engineering_data, project_pair_design
from .waler_pair_models import (
    WalerPairDefinition, WalerPairSettings, WalerPairDraftChanges, WalerPairIssue,
    WalerPairState, WalerPairResolution, WalerPairProjection, WalerPairOccupancy,
    WalerPairQuarantine, WalerSourceReference, waler_source_reference,
)
from .waler_pair_permission_context import (
    WalerPairOperation, WalerPairReviewContext, WalerPairPermissionScope,
    WalerPairPermissionProof, evidence_signature,
)
from .waler_pair_relationships import (
    WalerPairRelationshipAssessment, assess_pair_relationships, assessment_connection_facts, current_connection_facts,
)


_GROUP_LAYERS = {
    'WALER_GROUP_MEMBERS': 'A', 'WALER_GROUP_GEOMETRY': 'B',
    'WALER_GROUP_AXIS': 'C', 'WALER_GROUP_DIRECTION': 'C', 'WALER_GROUP_LENGTH': 'C',
    'WALER_GROUP_ELEVATION': 'C', 'WALER_GROUP_MATERIAL': 'C',
    'WALER_GROUP_PENDING_CONNECTION': 'C', 'WALER_GROUP_BOTH_CONNECTED': 'B',
}


def classify_waler_group_issue(code: str, message: str) -> WalerPairIssue:
    return WalerPairIssue(code, _GROUP_LAYERS.get(code, 'B'), message)


def _resolve(result: DXFImportResult, ref: WalerSourceReference) -> Waler | None:
    root = waler_reference_identity(ref.source_handles, None)
    if any(source.identity == root for source in result.excluded_sources):
        return None
    matches = []
    for member in result.walers:
        try:
            current = waler_source_reference(member, result.layer_classification)
        except ValueError:
            continue
        if current == ref and waler_subject_identity(member) not in result.waler_splits.hidden_subjects:
            matches.append(member)
    if len(matches) != 1 or sum(member.id == matches[0].id for member in result.walers) != 1:
        return None
    member = matches[0]
    for other in result.walers:
        if other is member or not set(other.source_handles).intersection(ref.source_handles):
            continue
        if (tuple(sorted(other.source_handles)) != ref.source_handles
                or member.split_subject is None or other.split_subject is None):
            return None  # An overlapping root is not proof of two source children.
    return member


def _auto_pairs(result: DXFImportResult) -> tuple[WalerPairDefinition, ...]:
    groups = defaultdict(list)
    for member in result.walers:
        if member.double_waler is not None:
            groups[member.double_waler.assembly_key].append(member)
    pairs = []
    for members in groups.values():
        if len(members) != 2 or {member.double_waler.slot for member in members} != {0, 1}:
            continue
        try:
            pairs.append(WalerPairDefinition(*(waler_source_reference(member, result.layer_classification)
                                               for member in members)))
        except ValueError:
            continue
    return tuple(sorted(pairs, key=lambda pair: pair.identity))


def resolve_waler_source(result: DXFImportResult, reference: WalerSourceReference) -> Waler | None:
    """Expose the exact binder for read-only options and source diagnostics."""
    return _resolve(result, reference)


def _bind(result: DXFImportResult, settings: WalerPairSettings,
          requires_review: tuple[WalerPairDefinition, ...], draft: WalerPairDraftChanges | None
          ) -> tuple[tuple[WalerPairResolution, ...], WalerPairQuarantine]:
    excluded = set(settings.excluded_auto_pairs)
    auto = _auto_pairs(result)
    for pair in auto:
        members = tuple(_resolve(result, ref) for ref in pair.references)
        if all(members) and members[0].double_waler.assembly_key in result.double_waler_state.suppressed_assemblies:
            excluded.add(pair)
    intentions = [(pair, 'manual') for pair in settings.manual_pairs if pair not in requires_review]
    intentions += [(pair, 'auto') for pair in auto
                   if pair not in excluded and pair not in settings.manual_pairs and pair not in requires_review]
    resolutions = []
    for pair, origin in intentions:
        members = tuple(_resolve(result, ref) for ref in pair.references)
        bound = all(members)
        resolutions.append(WalerPairResolution(pair, origin,
            WalerPairState.ACTIVE if bound else WalerPairState.UNRESOLVED,
            tuple(member.id if member is not None else None for member in members),
            () if bound else (WalerPairIssue('WALER_PAIR_SOURCE', 'A', '兩支來源尚未完整唯一對應。'),)))
    resolutions += [WalerPairResolution(pair, 'auto', WalerPairState.EXCLUDED) for pair in sorted(excluded, key=lambda p:p.identity)]
    resolutions += [WalerPairResolution(pair, 'manual', WalerPairState.REQUIRES_REVIEW) for pair in requires_review]
    if draft:
        resolutions += [WalerPairResolution(pair, 'manual', WalerPairState.DRAFT_REMOVED)
                        for pair in draft.removed if pair not in settings.manual_pairs]
    counts = Counter(ref for outcome in resolutions if outcome.occupies for ref in outcome.pair.references)
    quarantine = settings.quarantine
    if any(count > 1 for count in counts.values()):
        quarantine = WalerPairQuarantine(('WALER_PAIR_OCCUPANCY_CONFLICT',))
    if quarantine.locked:
        resolutions = [replace(outcome, state=WalerPairState.QUARANTINED,
                        issues=(*outcome.issues, WalerPairIssue(quarantine.codes[0], 'B', '設定資料需要處理，不能部分套用。')))
                       for outcome in resolutions]
    return tuple(resolutions), quarantine


def bind_waler_pair_sources(
    result: DXFImportResult, settings: WalerPairSettings, *,
    requires_review: tuple[WalerPairDefinition, ...] = (),
    draft: WalerPairDraftChanges | None = None,
) -> WalerPairProjection:
    """Bind current sources and occupancy only; this is not a validity assessment."""
    outcomes, quarantine = _bind(result, settings, requires_review, draft)
    occupancy = WalerPairOccupancy(tuple((ref, item.pair) for item in outcomes if item.occupies
                                         for ref in item.pair.references))
    return WalerPairProjection(outcomes, occupancy, quarantine)


def _scope(result: DXFImportResult, pairs: frozenset[WalerPairDefinition], operation: WalerPairOperation,
           tolerances: GeometryTolerances,
           relationships: tuple[WalerPairRelationshipAssessment, ...] = ()) -> WalerPairPermissionScope:
    available = set()
    policy_current = (result.double_waler_geometry_policy == double_waler_policy_signature()
                      and result.double_waler_geometry_tolerances == tolerances)
    if policy_current and result.elevation_context is not None:
        for pair in pairs:
            members = tuple(_resolve(result, ref) for ref in pair.references)
            if all(members) and result.elevation_context.compatible('waler', members[0], 'waler', members[1]):
                available.add(pair.identity)
    return WalerPairPermissionScope(operation, evidence_signature(result), evidence_signature(tolerances),
        frozenset(pairs), result.double_waler_state.members, frozenset(available), relationships)


def _relationships(result: DXFImportResult, outcomes: tuple[WalerPairResolution, ...],
                   scope: WalerPairPermissionScope, topology=None) -> tuple[WalerPairRelationshipAssessment, ...]:
    assessments = []
    facts = current_connection_facts(result)
    for outcome in outcomes:
        if not outcome.occupies:
            continue
        members = tuple(_resolve(result, ref) for ref in outcome.pair.references)
        if not all(members):
            continue
        assessments.append(assess_pair_relationships(result, outcome.pair, members, facts,
            identity_proven=scope.allows(members), topology=topology))
    return tuple(assessments)


def current_waler_pair_relationships(result: DXFImportResult) -> tuple[WalerPairRelationshipAssessment, ...]:
    """Fresh read-only evidence for completion/Review; no saved impact cache."""
    outcomes, quarantine = _bind(result, result.waler_pair_settings, result.waler_pairs_requires_review, None)
    if quarantine.locked or not any(o.occupies for o in outcomes):
        return ()
    tolerance = result.double_waler_geometry_tolerances or GeometryTolerances()
    # This port cannot grant anything. Its context binds only the current
    # immutable read; actual permission staging still requires caller context.
    fingerprint = result.source_fingerprint
    if (not fingerprint or len(fingerprint) != 64
            or any(c not in '0123456789ABCDEF' for c in fingerprint.upper())):
        return ()
    context = WalerPairReviewContext(0, fingerprint, 'current-read', 'current-read')
    operation = WalerPairOperation(context, '', '', '', '')
    configured = frozenset(o.pair for o in outcomes if o.occupies)
    # This is a read, not a reusable permission scope. Avoid hashing the entire
    # recognition investigation graph just to format the current Review.
    available = frozenset(pair.identity for pair in configured
        if result.double_waler_geometry_policy == double_waler_policy_signature()
        and result.double_waler_geometry_tolerances == tolerance
        and result.elevation_context is not None
        and all(_resolve(result, ref) is not None for ref in pair.references)
        and result.elevation_context.compatible('waler', _resolve(result, pair.first),
                                                'waler', _resolve(result, pair.second)))
    scope = WalerPairPermissionScope(operation, '', '', configured, result.double_waler_state.members, available)
    source = derive_source_double_waler_contacts(result, tolerance)
    return _relationships(source.result, outcomes, scope, source.topology)


def _finite_line(member: Waler) -> bool:
    points = member.world_start, member.world_end
    return (all(type(v) in (int, float) and math.isfinite(v) for point in points for v in point)
            and math.dist(*points) > 0)


def _qualification(result: DXFImportResult, outcome: WalerPairResolution,
                   review_state: Mapping[str, Any] | None, derived: ConfiguredWalerContacts,
                   assessments: tuple[WalerPairRelationshipAssessment, ...] = ()) -> WalerPairResolution:
    if not outcome.occupies:
        return outcome
    members = tuple(_resolve(result, ref) for ref in outcome.pair.references)
    issues = []
    assessment = next((a for a in assessments if a.pair == outcome.pair), None)
    if any(member is None or not _finite_line(member) or not member.has_available_layout_line for member in members):
        issues.append(WalerPairIssue('WALER_PAIR_ENGINEERING_LINE', 'B', '沒有獨立合法或原組證明允許的工程線。'))
    try:
        data = pair_engineering_data(result, outcome.member_ids, review_state)
        issues += [classify_waler_group_issue(issue.code, issue.message)
                   for issue in build_waler_group_contract(data, target_ids=frozenset(outcome.member_ids),
                       connection_facts=assessment_connection_facts(assessment) if assessment else None).issues]
    except (ValueError, TypeError, KeyError) as exc:
        issues.append(WalerPairIssue('WALER_PAIR_RELATION_EVIDENCE', 'B', str(exc)))
    roots = {member.source_handles for member in members if member is not None}
    if derived.topology is not None and any(roots.intersection(issue.competing_waler_source_handles)
                                            for issue in derived.topology.issues):
        issues.append(WalerPairIssue('WALER_GROUP_PENDING_CONNECTION', 'C', '目前連接尚待確認。'))
    return replace(outcome, state=WalerPairState.INVALID if issues else WalerPairState.ACTIVE,
                   issues=tuple(issues))


def _permission_proofs(result: DXFImportResult, resolutions: tuple[WalerPairResolution, ...],
                       derived: ConfiguredWalerContacts, operation: WalerPairOperation,
                       assessments: tuple[WalerPairRelationshipAssessment, ...] = (),
                       ) -> tuple[WalerPairPermissionProof, ...]:
    if derived.contact is None or derived.topology is None:
        return ()
    proofs = []
    for outcome in resolutions:
        if not outcome.occupies:
            continue
        members = tuple(_resolve(result, ref) for ref in outcome.pair.references)
        if not all(members) or any(member.double_waler is None for member in members):
            continue
        metadata = tuple(member.double_waler for member in members)
        if len({item.assembly_key for item in metadata}) != 1:
            continue
        keys = {item.subject.identity for item in metadata}
        related = tuple(e for e in derived.topology.evidence
                        if waler_reference_identity(e.waler_source_handles, e.waler_subject) in keys)
        pending = any(members[0].source_handles in issue.competing_waler_source_handles for issue in derived.topology.issues)
        assessment = next((a for a in assessments if a.pair == outcome.pair), None)
        pending = pending or bool(assessment and assessment.completion_blocked)
        for resolution in derived.contact.resolutions:
            if (resolution.engineering_line_authority not in {'paired_face', 'paired_axis'}
                    or waler_reference_identity(resolution.source_handles, resolution.waler_subject) not in keys):
                continue
            proofs.append(WalerPairPermissionProof(outcome.pair, outcome.origin, metadata[0].assembly_key,
                metadata[0].parent_handles, metadata[0].usage, tuple(item.subject for item in metadata),
                resolution.engineering_line_authority, resolution.waler_subject,
                tuple(item.source_axis for item in metadata), tuple(item.outer_faces for item in metadata),
                resolution.selected_face, related, resolution.side_sign, not pending,
                evidence_signature((derived.topology, result.elevation_context, result.corner_brace_connections,
                    result._corner_brace_body_dispositions, result._corner_brace_admission_evidence, assessment)), operation,
                bool(assessment and assessment.proves_no_relationships(waler_reference_identity(
                    resolution.source_handles, resolution.waler_subject))), bool(assessment and assessment.completion_blocked)))
    return tuple(proofs)


@dataclass(frozen=True)
class WalerPairPreparation:
    operation: WalerPairOperation
    effective_settings: WalerPairSettings
    result: DXFImportResult
    projection: WalerPairProjection
    permissions: tuple[WalerPairPermissionProof, ...]
    prepared_signature: str
    relationships: tuple[WalerPairRelationshipAssessment, ...] = ()

    def require_current(self, live_result: DXFImportResult, baseline_settings: WalerPairSettings,
                        tolerances: GeometryTolerances, context: WalerPairReviewContext,
                        *, review_inputs: object = (None, None, ())) -> None:
        self.operation.require_current(live_result, baseline_settings, tolerances, context, review_inputs=review_inputs)
        if self.prepared_signature != evidence_signature((self.result, self.projection, self.permissions, self.relationships)):
            raise ValueError('Prepared Waler permission evidence has changed')


def prepare_waler_pair_settings(
    result: DXFImportResult, settings: WalerPairSettings, context: WalerPairReviewContext,
    *, tolerances: GeometryTolerances = GeometryTolerances(), operation: WalerPairOperation | None = None,
    review_state: Mapping[str, Any] | None = None, draft: WalerPairDraftChanges | None = None,
    requires_review: tuple[WalerPairDefinition, ...] = (),
) -> WalerPairPreparation:
    """Stage source facts and permissions only. There is deliberately no commit."""
    inputs = review_state, draft, requires_review
    operation = operation or WalerPairOperation.capture(result, settings, tolerances, context, review_inputs=inputs)
    operation.require_current(result, settings, tolerances, context, review_inputs=inputs)
    has_changes = draft is not None and bool(draft.added or draft.removed or draft.excluded)
    if has_changes and _bind(result, settings, requires_review, None)[1].locked:
        raise ValueError('Quarantined Waler settings cannot be edited through a draft')
    effective = draft.apply(settings) if has_changes else settings
    private = replace(project_pair_design(deepcopy(result), deepcopy(review_state)),
                      waler_pair_settings=effective, waler_pairs_requires_review=requires_review)
    outcomes, quarantine = _bind(private, effective, requires_review, draft)
    configured = frozenset(outcome.pair for outcome in outcomes if outcome.occupies) if not quarantine.locked else frozenset()
    source_projection = private
    bound_outcomes = outcomes
    # Phase 1: revoke grants, retaining source axes/faces and current exact
    # candidates. Never derive exclusion from a previously paired line.
    source_contacts = derive_source_double_waler_contacts(private, tolerances)
    relationships = _relationships(source_contacts.result, outcomes,
        _scope(source_contacts.result, configured, operation, tolerances), source_contacts.topology)
    derived = derive_configured_double_waler_contacts(source_projection, tolerances,
        _scope(source_projection, configured, operation, tolerances, relationships))
    private = derived.result
    outcomes = tuple(_qualification(private, outcome, review_state, derived, relationships) for outcome in outcomes)
    # A known pending relation cannot manufacture the zero-link permission.
    # Unknown safety issues also fail closed. Re-derive from the source snapshot,
    # never from a result which still carries a previous partner's grant.
    preserves = {a.pair for a in relationships if a.permission_effect == 'preserve'}
    denied = {outcome.pair for outcome in outcomes if any(issue.layer in {'A', 'B'}
               or issue.code == 'WALER_GROUP_PENDING_CONNECTION' and outcome.pair not in preserves for issue in outcome.issues)}
    if configured.intersection(denied):
        derived = derive_configured_double_waler_contacts(source_projection, tolerances,
            _scope(source_projection, configured - denied, operation, tolerances, relationships))
        private = derived.result
        outcomes = tuple(_qualification(private, outcome, review_state, derived, relationships) for outcome in bound_outcomes)
    permissions = _permission_proofs(private, outcomes, derived, operation, relationships)
    permission_pairs = {proof.pair for proof in permissions}
    outcomes = tuple(replace(outcome, allows_pair_permission=outcome.occupies and outcome.pair in permission_pairs,
        state=WalerPairState.DRAFT_ADDED if draft and outcome.pair in draft.added and outcome.occupies else outcome.state)
        for outcome in outcomes)
    occupancy = WalerPairOccupancy(tuple((ref, outcome.pair) for outcome in outcomes if outcome.occupies
                                         for ref in outcome.pair.references))
    projection = WalerPairProjection(outcomes, occupancy, quarantine)
    operation.require_current(result, settings, tolerances, context, review_inputs=inputs)
    return WalerPairPreparation(operation, effective, private, projection, permissions,
                                evidence_signature((private, projection, permissions, relationships)), relationships)


def assess_waler_pair_addition(
    result: DXFImportResult, settings: WalerPairSettings, pair: WalerPairDefinition,
    context: WalerPairReviewContext, *, tolerances: GeometryTolerances = GeometryTolerances(),
    review_state: Mapping[str, Any] | None = None, draft: WalerPairDraftChanges | None = None,
    requires_review: tuple[WalerPairDefinition, ...] = (),
) -> WalerPairResolution:
    """Check a proposed intention without changing either baseline or draft."""
    baseline = prepare_waler_pair_settings(result, settings, context, tolerances=tolerances,
                                           review_state=review_state, draft=draft, requires_review=requires_review)
    members = tuple(_resolve(result, ref) for ref in pair.references)
    if not all(members):
        return WalerPairResolution(pair, 'manual', WalerPairState.UNRESOLVED,
            tuple(member.id if member else None for member in members),
            (WalerPairIssue('WALER_PAIR_SOURCE', 'A', '請選擇兩支來源唯一的既有圍令。'),))
    if baseline.projection.quarantine.locked:
        return WalerPairResolution(pair, 'manual', WalerPairState.QUARANTINED,
            issues=(WalerPairIssue('WALER_SETTINGS_LOCKED', 'B', '設定原資料需要處理。'),))
    if any(baseline.projection.occupancy.owner(ref) is not None for ref in pair.references):
        return WalerPairResolution(pair, 'manual', WalerPairState.INVALID,
            tuple(member.id for member in members),
            (WalerPairIssue('WALER_PAIR_OCCUPIED', 'B', '圍令已有伙伴，請先移除或排除原設定。'),))
    effective = baseline.effective_settings
    proposed = effective.with_intents(manual_pairs=(*effective.manual_pairs, pair),
                                      excluded_auto_pairs=effective.excluded_auto_pairs)
    prepared = prepare_waler_pair_settings(result, proposed, context, tolerances=tolerances,
                                           review_state=review_state, requires_review=requires_review)
    return next(outcome for outcome in prepared.projection.resolutions
                if outcome.pair == pair and outcome.origin == 'manual' and outcome.state != WalerPairState.DRAFT_REMOVED)
