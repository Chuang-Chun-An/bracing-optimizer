"""Private operation-owned activation adapter, not a scope or geometry policy.

No record in this module is retained by a result, serializer or Workflow cache.
The unchanged scope/bundle producers authorize each whole root independently.
"""
from contextlib import contextmanager
from dataclasses import dataclass, replace

_CORNER_BRACE_RECOGNITION_POLICY = (
    'proved-root-finite-support', 'selected-body-view-v1', 'direct-finite-support-1e-10-v1',
    'source-unit-visible-completeness-v1')


class _CornerBraceCanonicalFailure(RuntimeError):
    """Abort staged adoption without invoking the legacy failed-pass cleanup."""


@dataclass(frozen=True)
class _CornerBraceRootRoute:
    root: str
    proof: object
    context: object
    operation: object
    caller: str
    route: str
    reasons: tuple[str, ...]
    canonical_calls: int = 0
    bundle: object = None
    computation: object = None
    views: tuple = ()
    deferred: object = None
    admissions: tuple = ()
    stopped_candidates: tuple = ()
    legacy_bodies: tuple = ()
    unit_plan: object = None
    body_ranking: object = None
    pending_stop_messages: tuple = ()
    ownership_blocked: bool = False


@dataclass(frozen=True)
class _CornerBraceDeferredRootBundle:
    """Geometry-first root state before relationship admission and Ownership."""

    root: str
    proof: object
    context: object
    operation: object
    group: object
    input_bundle: object
    geometry: object
    external_occluding_lines: tuple = ()
    sources: tuple = ()
    bodies: tuple = ()


@dataclass(frozen=True)
class _CornerBraceLegacyAdmissionComputation:
    sources: tuple
    bodies: tuple
    assessment: object


class _CornerBraceRecognitionOperation:
    """Borrow the existing active owner and discard all computation on exit."""
    def __init__(self, owner, contexts):
        self.owner = owner
        self.contexts = contexts
        self._roots = {}
        self._context_bound = contexts is not None

    def bind_context(self, contexts):
        if not self.active or self._context_bound or self._roots:
            raise RuntimeError('Recognition context may only be bound once in its current operation')
        self.contexts = contexts
        self._context_bound = True

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        had_canonical = bool(self.canonical)
        self._roots.clear()
        self.owner = self.contexts = None
        if exc is not None and had_canonical and not isinstance(exc, _CornerBraceCanonicalFailure):
            raise _CornerBraceCanonicalFailure(str(exc)) from exc

    @property
    def active(self):
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        return isinstance(self.owner, _CornerBraceReplayOperation) and self.owner.active

    @property
    def canonical(self):
        return tuple(r for r in self._roots.values() if r.route == 'canonical')

    @property
    def admission_routes(self):
        return tuple(
            r for r in self._roots.values()
            if r.route in {'canonical', 'legacy-admission'}
            or (r.route == 'legacy' and r.deferred is not None)
        )

    def record(self, route):
        self._roots[route.root] = route

    def excluded(self, group):
        from .corner_brace_scope import _assess_corner_brace_scope
        contexts = tuple(c for c in self.contexts or () if c.root_key == group.key)
        proof = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
            tuple(p.scope_evidence for p in group.primitives), self.contexts)
        self.record(_CornerBraceRootRoute(group.key, proof,
            contexts[0] if len(contexts) == 1 else None, self.owner.token if self.active else None,
            'Importer source exclusion', 'legacy', tuple(sorted(set((*proof.reasons, 'excluded_source_owner'))))))

    def candidates(self, group, tolerances, *, external_occluding_lines=(), _legacy=None,
                   _roles=None):
        from . import recognition as rec
        from .corner_brace_tolerant_support import (
            _TolerantSupportBundle, _tolerant_support_bundle_from_group,
        )
        from .corner_brace_recognition import _build_canonical_geometry, _canonical_finite_ownership
        contexts = tuple(c for c in self.contexts or () if c.root_key == group.key)
        context = contexts[0] if len(contexts) == 1 else None
        try:
            bundle, reasons = (rec._corner_brace_visible_support_from_group(group, self.contexts)
                if self.active else (None, ('missing_operation_context',)))
            if self.active and (bundle is not None or
                    set(reasons) <= {'style_unresolved', 'distinct_scope_partitions'}):
                tolerant, tolerant_reasons = _tolerant_support_bundle_from_group(
                    group, self.contexts, owner=self.owner)
                if tolerant is not None:
                    # Keep exact-only roots on their established typed bundle
                    # when normalization makes no computational change.
                    if bundle is None or tolerant.supports != bundle.supports:
                        bundle = tolerant
                elif bundle is None:
                    reasons = tuple(sorted(set((*reasons, *tolerant_reasons))))
        except Exception as exc:
            # Unsupported inputs return explicit reasons. An unexpected union
            # or trace error must also preserve the live staged transaction,
            # including when it occurs before the first core call is recorded.
            raise _CornerBraceCanonicalFailure(str(exc)) from exc
        if bundle is None:
            protected_replay_reasons = {
                'protected_authority',
                'elevation_owner_unproved',
                'elevation_status_unproved',
            }
            deferred_legacy = (
                self.active
                and context is not None
                and (
                    _roles is not None
                    or (
                        'protected_authority' in reasons
                        and set(reasons) <= protected_replay_reasons
                    )
                )
            )
            if deferred_legacy:
                sources = tuple(row[0] for row in rec._corner_brace_source_rows(group))
                bodies = rec.build_corner_brace_body_hypotheses(
                    group.key,
                    tuple(sorted(group.handles)),
                    sources,
                    tolerances,
                )
                deferred = _CornerBraceDeferredRootBundle(
                    root=group.key,
                    proof=group.scope_evidence,
                    context=context,
                    operation=self.owner.token,
                    group=group,
                    input_bundle=None,
                    geometry=None,
                    external_occluding_lines=tuple(external_occluding_lines),
                    sources=sources,
                    bodies=bodies,
                )
                if _roles is None:
                    candidates, messages = (
                        _legacy or rec._corner_brace_candidates_from_group
                    )(
                        group,
                        tolerances,
                        external_occluding_lines=external_occluding_lines,
                    )
                    self.record(_CornerBraceRootRoute(
                        group.key,
                        group.scope_evidence,
                        context,
                        self.owner.token,
                        'Importer.convert',
                        'legacy',
                        tuple(reasons),
                        deferred=deferred,
                        legacy_bodies=bodies,
                    ))
                    return candidates, messages
                admissions = (
                    self._measure_admissions(bodies, _roles, tolerances)
                    if _roles is not None
                    else ()
                )
                by_signature = {item.body_signature: item for item in admissions}
                admitted = (
                    tuple(
                        body for body in bodies
                        if by_signature[body.signature].admitted
                    )
                    if admissions
                    else bodies
                )
                ownership = rec.classify_corner_brace_end_plates(
                    group.key,
                    tuple(sorted(group.handles)),
                    sources,
                    admitted,
                )
                candidates, messages = rec._corner_brace_candidates_from_evidence(
                    group,
                    sources,
                    ownership,
                    external_occluding_lines=external_occluding_lines,
                )
                for candidate in candidates:
                    body = candidate.corner_brace_body_evidence
                    if body is not None:
                        candidate.corner_brace_admission_evidence = by_signature.get(body.signature)
                stopped_candidates, stop_messages = self._stopped_evidence(
                    group,
                    sources,
                    ownership,
                    bodies,
                    admissions,
                    external_occluding_lines,
                )
                messages.extend(stop_messages)
                self.record(_CornerBraceRootRoute(
                    group.key,
                    group.scope_evidence,
                    context,
                    self.owner.token,
                    'Importer.convert',
                    'legacy-admission',
                    tuple(reasons),
                    deferred=deferred,
                    admissions=admissions,
                    stopped_candidates=stopped_candidates,
                    legacy_bodies=bodies,
                ))
                return candidates, messages
            self.record(_CornerBraceRootRoute(group.key, group.scope_evidence, context,
                self.owner.token if self.active else None, 'Importer.convert', 'legacy', tuple(reasons)))
            return (_legacy or rec._corner_brace_candidates_from_group)(group, tolerances,
                external_occluding_lines=external_occluding_lines)
        original = (bundle.proof.original if type(bundle) is _TolerantSupportBundle else bundle.proof)
        if original != group.scope_evidence or context is None:
            raise AssertionError('Canonical input proof differs from the current root decision')
        if type(bundle) is _TolerantSupportBundle and not bundle.proof.valid_for(self.owner):
            raise AssertionError('Tolerant input belongs to another source operation')
        self.record(_CornerBraceRootRoute(group.key, bundle.proof, context, self.owner.token,
            'Importer.convert', 'canonical', (), 1, bundle))
        # Outside every metadata/unsupported catch: computation failures abort
        # the enclosing staged transaction, never retry the legacy recognizer.
        geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles,
            bundle.supports, tolerances)
        deferred = _CornerBraceDeferredRootBundle(
            group.key,
            bundle.proof,
            context,
            self.owner.token,
            group,
            bundle,
            geometry,
            tuple(external_occluding_lines),
        )
        admissions = (
            self._measure_admissions(geometry.bodies, _roles, tolerances)
            if _roles is not None
            else ()
        )
        ownership_geometry = (
            replace(
                geometry,
                bodies=tuple(
                    body
                    for body in geometry.bodies
                    if any(
                        evidence.body_signature == body.signature
                        and evidence.admitted
                        for evidence in admissions
                    )
                ),
            )
            if _roles is not None
            else geometry
        )
        self.record(replace(
            self._roots[group.key],
            deferred=deferred,
            admissions=admissions,
        ))
        if _roles is None:
            # Waler/Strut current facts are incomplete during role traversal.
            # Publish no provisional Ownership; the late activation owns the
            # single admitted-only computation for this canonical root.
            return [], []
        computation = _canonical_finite_ownership(
            ownership_geometry,
            deferred.input_bundle.supports,
            tolerances,
            bundle=deferred.input_bundle,
        )
        if not computation.bodies and not rec._corner_brace_root_provenance_valid(bundle, computation, context):
            raise AssertionError('Zero-body canonical root lost its original source evidence')
        with rec._corner_brace_root_provenance_checks(operation=self.owner.token) as root_check:
            views = tuple(rec._corner_brace_body_provenance_view(bundle, computation, context, body, (),
                operation=self.owner.token, source_fingerprint=self.owner.source_fingerprint,
                _root_check=root_check) for body in computation.bodies)
        if any(view is None for view in views):
            raise AssertionError('Canonical body lost its exact raw finite provenance')
        self.record(replace(self._roots[group.key], computation=computation, views=views))
        candidates, messages = rec._corner_brace_candidates_from_evidence(group,
            computation.sources, computation.assessment, external_occluding_lines=external_occluding_lines)
        by_signature = {item.body_signature: item for item in admissions}
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            if body is not None:
                candidate.corner_brace_admission_evidence = by_signature.get(body.signature)
        stopped_candidates, stop_messages = self._stopped_evidence(
            group,
            computation.sources,
            computation.assessment,
            geometry.bodies,
            admissions,
            external_occluding_lines,
        )
        messages.extend(stop_messages)
        if admissions:
            self.record(replace(
                self._roots[group.key],
                stopped_candidates=stopped_candidates,
            ))
        from .corner_brace_recognition import _canonical_body_measurement_projection
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            projected = _canonical_body_measurement_projection(body, tolerances)
            candidate.selected_rail_lines = tuple(t.supporting_line for t in projected.rail_tracks)
            candidate.boundary_lines = tuple(dict.fromkeys((*candidate.selected_rail_lines,
                *body.terminal_plate_evidence, *candidate.corner_brace_occluding_lines)))
        return candidates, messages

    @staticmethod
    def _stopped_evidence(
        group, sources, ownership, bodies, admissions, external_occluding_lines,
    ):
        from . import recognition as rec
        by_signature = {item.body_signature: item for item in admissions}
        stopped_candidates = []
        messages = []
        for body in bodies:
            admission = by_signature.get(body.signature)
            if admission is None or admission.admitted:
                continue
            evidence_only_ownership = replace(
                ownership,
                retained_bodies=(body,),
                suppressed_body_signatures=(),
            )
            evidence_candidates, _ = rec._corner_brace_candidates_from_evidence(
                group,
                sources,
                evidence_only_ownership,
                external_occluding_lines=external_occluding_lines,
            )
            if len(evidence_candidates) != 1:
                raise AssertionError('Stopped Body did not produce one evidence-only view')
            evidence_candidate = evidence_candidates[0]
            evidence_candidate.corner_brace_admission_evidence = admission
            evidence_candidate.corner_brace_body_resolution = 'stopped'
            stopped_candidates.append(evidence_candidate)
            messages.append(rec._corner_brace_admission_stop_message(admission, body))
        return tuple(stopped_candidates), messages

    @staticmethod
    def _measure_admissions(bodies, roles, tolerances):
        from .corner_brace_recognition import (
            _admit_corner_brace_body,
            _canonical_body_measurement_projection,
            _finite_member_from_candidate,
        )

        def members(role):
            return tuple(
                _finite_member_from_candidate(role, candidate)
                for candidate in roles.get(role, ())
            )

        walers = members('waler')
        struts = members('strut')
        return tuple(
            _admit_corner_brace_body(
                _canonical_body_measurement_projection(body, tolerances),
                walers,
                struts,
                tolerances,
            )
            for body in bodies
        )

    def shadow_admissions(self, roles, tolerances):
        """Measure pre-Ownership admission without changing the formal route."""
        result = []
        for route in self.canonical:
            if (route.deferred is None
                    or route.deferred.operation is not self.owner.token
                    or route.deferred.context is not route.context
                    or route.deferred.input_bundle is not route.bundle):
                raise AssertionError('Deferred CornerBrace root belongs to another operation')
            admissions = self._measure_admissions(
                route.deferred.geometry.bodies,
                roles,
                tolerances,
            )
            self.record(replace(route, admissions=admissions))
            result.extend(admissions)
        return tuple(result)

    @staticmethod
    def _body_selection(deferred, admissions, tolerances):
        from .corner_brace_body_selection import _prove_corner_brace_body_units
        from .corner_brace_body_ranking import _rank_corner_brace_body_units
        plan = _prove_corner_brace_body_units(
            deferred.geometry, deferred.input_bundle, deferred.context,
            admissions, tolerances,
        )
        ranking = _rank_corner_brace_body_units(deferred.geometry, plan, admissions)
        if plan.root_key != deferred.root or ranking.root_key != deferred.root:
            raise AssertionError('Body selection belongs to another root')
        return plan, ranking

    @staticmethod
    def _attach_body_dispositions(candidates, plan, ranking):
        from .corner_brace_body_disposition import _CornerBraceBodyDisposition
        from .recognition import _corner_brace_admission_stop_message
        scores = {item.body_signature: item for item in ranking.scores}
        outcomes = {item.unit_key: item for item in ranking.unit_outcomes}
        units = {unit.key: unit for unit in plan.units}
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            admission = candidate.corner_brace_admission_evidence
            if body is None or admission is None:
                continue
            score = scores[body.signature]
            unit_keys = score.unit_keys
            proposed = (outcomes[unit_keys[0]].proposed_signature
                        if len(unit_keys) == 1 else None)
            candidate.corner_brace_body_disposition = _CornerBraceBodyDisposition(
                root_key=plan.root_key, body_signature=body.signature,
                admission=admission, unit_keys=unit_keys,
                proposed_signature=proposed,
                status='pending' if ranking.usable else 'original_path', blocking=True,
                reasons=tuple(dict.fromkeys((*plan.reasons, *ranking.reasons, *score.reasons))),
                scores=((score.total_visible_mm, score.common_visible_mm)
                        if score.total_visible_mm is not None else None),
                original_diagnostic=(_corner_brace_admission_stop_message(admission, body)
                                     if not admission.admitted else None),
                selection_proof_kinds=tuple(units[key].proof_kind for key in unit_keys),
            )

    def finalize_body_dispositions(self, roles):
        """Keep finite success provisional until result connections are validated."""
        formal = tuple(roles.get('corner_brace', ()))
        for route in self.admission_routes:
            ranking = route.body_ranking
            if ranking is None or not ranking.usable:
                continue
            if (not self.active or route.operation is not self.owner.token
                    or route.context is not route.deferred.context
                    or route.bundle is not route.deferred.input_bundle):
                raise AssertionError('Body disposition outlived its source operation')
            successful = set()
            for outcome in ranking.unit_outcomes:
                if not outcome.unique or route.ownership_blocked:
                    continue
                matches = tuple(candidate for candidate in formal
                    if candidate.corner_brace_group_key == route.root
                    and candidate.corner_brace_body_evidence is not None
                    and candidate.corner_brace_body_evidence.signature == outcome.proposed_signature
                    and candidate.corner_brace_body_resolution == 'unique'
                    and candidate.corner_brace_admission_evidence is not None
                    and candidate.corner_brace_admission_evidence.admitted
                    and len(candidate.corner_brace_relationship_assessments) == 1
                    and candidate.corner_brace_relationship_assessments[0].hard_valid)
                if len(matches) == 1:
                    successful.add(outcome.unit_key)
            all_candidates = (*formal, *roles.get('corner_brace_evidence', ()),
                              *route.stopped_candidates)
            seen = set()
            for candidate in all_candidates:
                if id(candidate) in seen or candidate.corner_brace_group_key != route.root:
                    continue
                seen.add(id(candidate))
                disposition = candidate.corner_brace_body_disposition
                if disposition is None:
                    continue
                unique_unit = len(disposition.unit_keys) == 1
                success = unique_unit and disposition.unit_keys[0] in successful
                winner = disposition.body_signature == disposition.proposed_signature
                candidate.corner_brace_body_disposition = replace(
                    disposition,
                    status=(('finite_unit_winner' if winner else 'finite_unit_loser')
                            if success else 'unresolved'),
                    blocking=True,
                )
        return []

    def finalize_result_body_dispositions(self, result):
        """Publish the same decision after formal connections and elevation replay.

        Stopped messages have not been emitted for the proposed unit view. This
        producer emits original payloads for unsuccessful units; it never
        removes messages by code, handles, or a formatted-text lookup.
        """
        if not self.active:
            raise AssertionError('Result disposition requires its live source operation')
        corners = tuple(result.corner_braces)
        walers = {member.id: member for member in result.walers}
        struts = {member.id: member for member in result.struts}
        successful = set()
        for disposition in result._corner_brace_body_dispositions:
            if disposition.status != 'finite_unit_winner' or len(disposition.unit_keys) != 1:
                continue
            route = self._roots[disposition.root_key]
            if (route.operation is not self.owner.token or route.ownership_blocked
                    or route.context is not route.deferred.context
                    or route.bundle is not route.deferred.input_bundle):
                continue
            matches = tuple(corner for corner in corners
                if corner.body_geometry_evidence is not None
                and corner.body_geometry_evidence.signature == disposition.body_signature
                and corner.body_geometry_evidence.group_key == disposition.root_key
                and corner.relationship_assessment is not None
                and corner.relationship_assessment.hard_valid)
            if len(matches) != 1 or len(disposition.admission.relationships) != 1:
                continue
            connections = tuple(connection for connection in result.corner_brace_connections
                                if connection.corner_brace_id == matches[0].id)
            if len(connections) != 1:
                continue
            connection, = connections
            waler, strut = walers.get(connection.waler_id), struts.get(connection.strut_id)
            relationship, = disposition.admission.relationships
            if (waler is None or strut is None
                    or relationship.waler_contact_position is None
                    or tuple(sorted(strut.source_handles)) != relationship.strut_source_handles
                    or not any(tuple(sorted(waler.source_handles)) == contributor.source_handles
                        and waler.split_subject == contributor.subject
                        for contributor in relationship.waler_contact_position.contributors)):
                continue
            successful.add(disposition.unit_keys[0])
        dispositions = []
        for disposition in result._corner_brace_body_dispositions:
            if disposition.status == 'original_path':
                dispositions.append(disposition)
                continue
            unique = len(disposition.unit_keys) == 1
            success = unique and disposition.unit_keys[0] in successful
            cross_pair = (len(disposition.unit_keys) > 1 and disposition.admission.admitted
                          and all(key in successful for key in disposition.unit_keys))
            winner = disposition.status == 'finite_unit_winner'
            dispositions.append(replace(disposition,
                status=(('successful_unit_winner' if winner else 'successful_unit_loser')
                    if success else ('cross_unit_pair' if cross_pair else 'unresolved')),
                blocking=not (success or cross_pair),
            ))
        from .corner_brace_body_disposition import corner_brace_blocking_admissions
        updated = replace(result, _corner_brace_body_dispositions=tuple(dispositions))
        blocking_admissions = set(corner_brace_blocking_admissions(updated))
        messages = []
        for route in self.admission_routes:
            for candidate, message in route.pending_stop_messages:
                if candidate.corner_brace_admission_evidence in blocking_admissions:
                    messages.append(message)
        return replace(updated, messages=(*result.messages, *messages))

    def activate_deferred_roots(self, roles, tolerances, *, elevation_context=None):
        """Publish each canonical root from one complete current-facts snapshot."""
        from . import recognition as rec
        from .corner_brace_recognition import (
            _canonical_body_measurement_projection,
            _canonical_finite_ownership,
        )

        admission_routes = {route.root: route for route in self.admission_routes}
        if not admission_routes:
            return []

        existing_by_root = {}
        for candidate in roles.get('corner_brace', ()):
            existing_by_root.setdefault(candidate.corner_brace_group_key, []).append(candidate)

        activated = {}
        result_messages = []
        for root, route in admission_routes.items():
            deferred = route.deferred
            if (deferred is None
                    or deferred.operation is not self.owner.token
                    or deferred.context is not route.context
                    or deferred.input_bundle is not route.bundle):
                raise AssertionError('Deferred CornerBrace root belongs to another operation')

            provisional_bodies = (
                deferred.geometry.bodies
                if route.route == 'canonical'
                else deferred.bodies
            )
            admissions = self._measure_admissions(
                provisional_bodies,
                roles,
                tolerances,
            )
            admitted_signatures = {
                evidence.body_signature
                for evidence in admissions
                if evidence.admitted
            }
            admitted_bodies = tuple(
                body
                for body in provisional_bodies
                if body.signature in admitted_signatures
            )
            unit_plan = body_ranking = None
            if route.route == 'canonical':
                unit_plan, body_ranking = self._body_selection(deferred, admissions, tolerances)
                ownership_geometry = replace(
                    deferred.geometry,
                    bodies=admitted_bodies,
                )
                computation = _canonical_finite_ownership(
                    ownership_geometry,
                    deferred.input_bundle.supports,
                    tolerances,
                    bundle=deferred.input_bundle,
                    active_signatures=(body_ranking.active_signatures
                                       if body_ranking.usable else None),
                )
                if (not computation.bodies
                        and not rec._corner_brace_root_provenance_valid(
                            deferred.input_bundle,
                            computation,
                            route.context,
                        )):
                    raise AssertionError('Zero-body canonical root lost its original source evidence')

                with rec._corner_brace_root_provenance_checks(
                    operation=self.owner.token,
                ) as root_check:
                    views = tuple(
                        rec._corner_brace_body_provenance_view(
                            deferred.input_bundle,
                            computation,
                            route.context,
                            body,
                            (),
                            operation=self.owner.token,
                            source_fingerprint=self.owner.source_fingerprint,
                            _root_check=root_check,
                        )
                        for body in computation.bodies
                    )
                if any(view is None for view in views):
                    raise AssertionError('Canonical body lost its exact raw finite provenance')
            else:
                ownership = rec.classify_corner_brace_end_plates(
                    deferred.group.key,
                    tuple(sorted(deferred.group.handles)),
                    deferred.sources,
                    admitted_bodies,
                )
                computation = _CornerBraceLegacyAdmissionComputation(
                    deferred.sources,
                    admitted_bodies,
                    ownership,
                )
                views = ()

            candidates, candidate_messages = rec._corner_brace_candidates_from_evidence(
                deferred.group,
                computation.sources,
                computation.assessment,
                external_occluding_lines=deferred.external_occluding_lines,
                selected_view=body_ranking is not None and body_ranking.usable,
            )
            if body_ranking is not None and body_ranking.usable:
                unresolved = {signature
                    for outcome in body_ranking.unit_outcomes if not outcome.unique
                    for signature in outcome.admitted_signatures}
                for candidate in candidates:
                    if candidate.corner_brace_body_evidence.signature in unresolved:
                        candidate.corner_brace_body_resolution = 'multiple'
                if any(not outcome.unique for outcome in body_ranking.unit_outcomes):
                    candidate_messages.append(rec.ValidationMessage(
                        'error', 'CORNER_BRACE_BODY_UNRESOLVED',
                        'CornerBrace source unit has no unique complete Body; '
                        'reason=non_unique_source_unit_body.',
                        'corner_brace', tuple(sorted(deferred.group.handles)),
                    ))
            ownership_unresolved = any(
                component.status != 'proved'
                and len(component.body_signatures) > 1
                and component.reasons != ('no_terminal_anchored_contour',)
                for component in computation.assessment.components
            )
            if ownership_unresolved:
                for candidate in candidates:
                    candidate.corner_brace_body_resolution = 'multiple'
            if (
                ownership_unresolved
                and not any(
                    message.code == 'CORNER_BRACE_BODY_UNRESOLVED'
                    for message in candidate_messages
                )
            ):
                candidate_messages.append(rec.ValidationMessage(
                    'error',
                    'CORNER_BRACE_BODY_UNRESOLVED',
                    (
                        '角撐本體無法唯一辨識；'
                        f'body_hypothesis_count={len(candidates)}；'
                        'reason=multiple_body_hypotheses。'
                    ),
                    'corner_brace',
                    tuple(sorted(deferred.group.handles)),
                ))
            root_unresolved = any(
                message.code == 'CORNER_BRACE_BODY_UNRESOLVED'
                for message in candidate_messages
            )
            if root_unresolved:
                candidate_messages = [
                    replace(
                        message,
                        message=(
                            'CornerBrace root has no unique Body solution; '
                            f'body_hypothesis_count={len(computation.bodies)}; '
                            'reason=multiple_body_hypotheses.'
                        ),
                    )
                    if message.code == 'CORNER_BRACE_BODY_UNRESOLVED'
                    else message
                    for message in candidate_messages
                ]
            result_messages.extend(candidate_messages)
            by_signature = {item.body_signature: item for item in admissions}
            prior_by_signature = {
                candidate.corner_brace_body_evidence.signature: candidate
                for candidate in existing_by_root.get(root, ())
                if candidate.corner_brace_body_evidence is not None
            }
            for candidate in candidates:
                body = candidate.corner_brace_body_evidence
                if body is None:
                    continue
                candidate.corner_brace_admission_evidence = by_signature.get(body.signature)
                prior = prior_by_signature.get(body.signature)
                if prior is not None:
                    candidate.elevation_sources = prior.elevation_sources
                elif elevation_context is not None:
                    identity = elevation_context.identity('corner_brace', candidate)
                    candidate.elevation_sources = (identity,) if identity else ()
                projected = _canonical_body_measurement_projection(body, tolerances)
                candidate.selected_rail_lines = tuple(
                    track.supporting_line for track in projected.rail_tracks
                )
                candidate.boundary_lines = tuple(dict.fromkeys((
                    *candidate.selected_rail_lines,
                    *body.terminal_plate_evidence,
                    *candidate.corner_brace_occluding_lines,
                )))

            stopped_candidates, stop_messages = self._stopped_evidence(
                deferred.group,
                computation.sources,
                computation.assessment,
                provisional_bodies,
                admissions,
                deferred.external_occluding_lines,
            )
            represented_signatures = {
                candidate.corner_brace_body_evidence.signature
                for candidate in (*candidates, *stopped_candidates)
                if candidate.corner_brace_body_evidence is not None
            }
            admitted_by_signature = {
                body.signature: body for body in computation.bodies
            }
            unselected_candidates = []
            for body in provisional_bodies:
                if body.signature in represented_signatures:
                    continue
                evidence_body = admitted_by_signature.get(body.signature, body)
                evidence_only_ownership = replace(
                    computation.assessment,
                    retained_bodies=(evidence_body,),
                    suppressed_body_signatures=(),
                )
                evidence_candidates, _ = rec._corner_brace_candidates_from_evidence(
                    deferred.group,
                    computation.sources,
                    evidence_only_ownership,
                    external_occluding_lines=deferred.external_occluding_lines,
                )
                if len(evidence_candidates) != 1:
                    raise AssertionError('Unselected Body did not produce one evidence-only view')
                evidence_candidate = evidence_candidates[0]
                evidence_candidate.corner_brace_admission_evidence = by_signature[body.signature]
                evidence_candidate.corner_brace_body_resolution = (
                    'suppressed'
                    if body.signature in computation.assessment.suppressed_body_signatures
                    else 'multiple'
                )
                unselected_candidates.append(evidence_candidate)
            stopped_candidates = (*stopped_candidates, *unselected_candidates)
            selected_unit_view = body_ranking is not None and body_ranking.usable
            if body_ranking is not None:
                self._attach_body_dispositions(
                    (*candidates, *stopped_candidates), unit_plan, body_ranking,
                )
            # The root-level ambiguity remains the single completion blocker;
            # each stopped Body is still retained below as structured evidence.
            if not root_unresolved and not selected_unit_view:
                result_messages.extend(stop_messages)
            self.record(replace(
                route,
                computation=computation,
                views=views,
                admissions=admissions,
                stopped_candidates=stopped_candidates,
                unit_plan=unit_plan,
                body_ranking=body_ranking,
                pending_stop_messages=(tuple(zip(stopped_candidates, stop_messages))
                    if selected_unit_view and not root_unresolved else ()),
                ownership_blocked=ownership_unresolved,
            ))
            activated[root] = list(candidates)

        root_order = tuple(dict.fromkeys((
            *(candidate.corner_brace_group_key for candidate in roles.get('corner_brace', ())),
            *admission_routes,
        )))
        untouched = {}
        for candidate in roles.get('corner_brace', ()):
            if candidate.corner_brace_group_key not in admission_routes:
                untouched.setdefault(candidate.corner_brace_group_key, []).append(candidate)
        combined = [
            candidate
            for root in root_order
            for candidate in (
                activated.get(root, ())
                if root in admission_routes
                else untouched.get(root, ())
            )
        ]
        roles['corner_brace'], dedup_messages = self.deduplicate(
            combined,
            tolerances,
            elevation_context=elevation_context,
        )
        result_messages.extend(dedup_messages)
        return result_messages

    def deduplicate(self, candidates, tolerances, *, elevation_context=None, _events=None):
        from .recognition import _deduplicate_candidates
        from .corner_brace_diagnostics import _isolate_canonical_corner_candidates
        canonical = {r.root: r for r in self.canonical}
        if not canonical:
            return _deduplicate_candidates(candidates, 'corner_brace', tolerances,
                elevation_context=elevation_context, _corner_events=_events)
        legacy = tuple(c for c in candidates if c.corner_brace_group_key not in canonical)
        kept, messages = _deduplicate_candidates(legacy, 'corner_brace', tolerances,
            elevation_context=elevation_context, _corner_events=_events)
        byroot = {}
        for candidate in kept:
            byroot.setdefault(candidate.corner_brace_group_key, []).append(candidate)
        for key, route in canonical.items():
            values = tuple(c for c in candidates if c.corner_brace_group_key == key)
            if values:
                isolated, extra = _isolate_canonical_corner_candidates(values, tolerances,
                    scope_identity=route.views[0].scope_identity, provenance_views=route.views,
                    _operation=self.owner.token, elevation_context=elevation_context, _events=_events)
                byroot[key] = isolated
                messages.extend(extra)
        # Root encounter order is unchanged. Only canonical bodies use physical
        # ordering; each legacy root keeps its original survivor/mutation order.
        roots = tuple(dict.fromkeys(c.corner_brace_group_key for c in candidates))
        return [c for key in roots for c in byroot.get(key, ())], messages

    @contextmanager
    def measurement_views(self, candidates, tolerances):
        from .corner_brace_recognition import _canonical_body_measurement_projection
        originals = []
        try:
            for candidate in candidates:
                route = self._roots.get(candidate.corner_brace_group_key)
                if route is None or route.route != 'canonical':
                    continue
                body = candidate.corner_brace_body_evidence
                matches = tuple(b for b in route.computation.bodies if b == body)
                if len(matches) != 1:
                    raise AssertionError('Staged canonical body has no unique registered finite proof')
                originals.append((candidate, body))
                if route.admissions:
                    admissions = tuple(
                        evidence
                        for evidence in route.admissions
                        if evidence.body_signature == body.signature
                    )
                    if len(admissions) != 1:
                        raise AssertionError(
                            'Staged canonical body has no unique current admission evidence'
                        )
                    # The route owns the freshly measured current-member facts.
                    # Keep this private evidence on the staged candidate after
                    # the temporary measurement projection is restored so
                    # result-side diagnostics can inspect the exact decision.
                    candidate.corner_brace_admission_evidence = admissions[0]
                candidate.corner_brace_body_evidence = _canonical_body_measurement_projection(body, tolerances)
            yield
        finally:
            for candidate, body in originals:
                candidate.corner_brace_body_evidence = body

    def project_candidates(self, roles, messages):
        """Consumer signature namespace only; raw core and selection stay frozen."""
        from .recognition import _corner_brace_physical_target
        from .corner_brace_projection_reuse import _root_support_projection
        evidence = list(roles.get('corner_brace_evidence', ()))
        evidence.extend(
            candidate
            for route in self.admission_routes
            for candidate in route.stopped_candidates
            if not any(
                existing.corner_brace_body_evidence is not None
                and candidate.corner_brace_body_evidence is not None
                and existing.corner_brace_body_evidence.signature
                    == candidate.corner_brace_body_evidence.signature
                for existing in evidence
            )
        )
        roles['corner_brace_evidence'] = evidence
        bindings = {}
        for route in self.canonical:
            from .corner_brace_tolerant_support import _TolerantSupportBundle
            scope = (
                route.bundle.scope_key
                if type(route.bundle) is _TolerantSupportBundle
                else route.bundle.proof.partitions[0][0]
            )
            bodies = route.deferred.geometry.bodies
            scope_identity = (
                self.owner.source_fingerprint,
                scope,
                dict(route.context.proofs)['authority'],
            )
            with _root_support_projection() as project:
                for body in bodies:
                    bindings[body.signature] = _corner_brace_physical_target(
                        body,
                        scope_identity=scope_identity,
                        _support_projection=project,
                    ).signature
        seen = set()
        for role in ('corner_brace', 'corner_brace_evidence'):
            for candidate in roles.get(role, ()):
                if id(candidate) in seen:
                    continue
                seen.add(id(candidate))
                route = self._roots.get(candidate.corner_brace_group_key)
                if route is None or route.route != 'canonical':
                    continue
                body = candidate.corner_brace_body_evidence
                signature = bindings[body.signature]
                candidate.corner_brace_body_evidence = replace(body, signature=signature)
                candidate.corner_brace_relationship_assessments = tuple(
                    replace(a, body_signature=bindings[a.body_signature])
                    for a in candidate.corner_brace_relationship_assessments)
                admission = candidate.corner_brace_admission_evidence
                if admission is not None:
                    candidate.corner_brace_admission_evidence = replace(
                        admission,
                        body_signature=signature,
                    )
                disposition = candidate.corner_brace_body_disposition
                if disposition is not None:
                    candidate.corner_brace_body_disposition = replace(
                        disposition,
                        body_signature=signature,
                        admission=candidate.corner_brace_admission_evidence,
                        proposed_signature=(bindings[disposition.proposed_signature]
                            if disposition.proposed_signature is not None else None),
                    )
        roles['corner_brace_evidence'] = sorted(
            roles.get('corner_brace_evidence', ()),
            key=lambda candidate: (
                candidate.corner_brace_group_key,
                candidate.corner_brace_body_evidence.midline,
                candidate.corner_brace_body_evidence.rail_separation_mm,
                tuple(
                    track.supporting_line
                    for track in candidate.corner_brace_body_evidence.rail_tracks
                ),
            ),
        )
        projected = []
        for message in messages:
            text = message.message
            if message.role == 'corner_brace':
                for old, new in bindings.items():
                    text = text.replace(old, new)
            projected.append(replace(message, message=text) if text != message.message else message)
        return projected
