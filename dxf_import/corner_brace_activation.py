"""Private operation-owned activation adapter, not a scope or geometry policy.

No record in this module is retained by a result, serializer or Workflow cache.
The unchanged scope/bundle producers authorize each whole root independently.
"""
from contextlib import contextmanager
from dataclasses import dataclass, replace

_CORNER_BRACE_RECOGNITION_POLICY = (
    'proved-root-finite-support', 'selected-body-view-v1', 'direct-finite-support-1e-10-v1',
    'source-unit-visible-completeness-v1', 'operation-block-body-template-v2-independent-cuts',
    'canonical-source-unit-models-v1', 'proved-design-owner-lookup-v1',
    'complete-resolved-style-source-v1', 'stable-source-physical-scope-v2',
    'source-only-unknown-adoption-v1', 'template-physical-elevation-read-v1',
    'source-boundary-endpoint-uses-v1')


def _block_stops_await_disposition(bundle, stopped_candidates):
    """D1a: only single-INSERT roots with a zero-relationship stop defer."""
    from .corner_brace_body_disposition import (
        is_connector_line_stop, single_insert_source_handle)
    if single_insert_source_handle(
            (raw.source_handle, raw.leaf.instance_path if raw.leaf is not None else ())
            for raw in bundle.raw) is None:
        return False
    return any(candidate.corner_brace_admission_evidence is not None
               and is_connector_line_stop(candidate.corner_brace_admission_evidence)
               for candidate in stopped_candidates)


def _formally_connected(disposition, corners, connections, walers, struts):
    """One formal hard-valid CornerBrace with one connection matching its relationship."""
    matches = tuple(corner for corner in corners
        if corner.body_geometry_evidence is not None
        and corner.body_geometry_evidence.signature == disposition.body_signature
        and corner.body_geometry_evidence.group_key == disposition.root_key
        and corner.relationship_assessment is not None
        and corner.relationship_assessment.hard_valid)
    if len(matches) != 1 or len(disposition.admission.relationships) != 1:
        return False
    found = tuple(connection for connection in connections
                  if connection.corner_brace_id == matches[0].id)
    if len(found) != 1:
        return False
    connection, = found
    waler, strut = walers.get(connection.waler_id), struts.get(connection.strut_id)
    relationship, = disposition.admission.relationships
    return not (waler is None or strut is None
        or relationship.waler_contact_position is None
        or tuple(sorted(strut.source_handles)) != relationship.strut_source_handles
        or not any(tuple(sorted(waler.source_handles)) == contributor.source_handles
            and waler.split_subject == contributor.subject
            for contributor in relationship.waler_contact_position.contributors))


class _CornerBraceCanonicalFailure(RuntimeError):
    """Abort staged adoption without invoking the legacy failed-pass cleanup."""


class _CornerBraceTemplateRetry(RuntimeError):
    """Discard an uncommitted pass and run affected original roots once."""
    def __init__(self, roots, *, disabled_keys=()):
        super().__init__('Current template finalization requires complete root fallback')
        self.roots = frozenset(roots)
        self.disabled_keys = tuple(disabled_keys)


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
    unit_plan: object = None
    body_ranking: object = None
    pending_stop_messages: tuple = ()
    ownership_blocked: bool = False
    block_source: object = None
    template_mode: str = ''
    template_reason: str = ''

    def pending_block(self, deferred: object, source: object) -> '_CornerBraceRootRoute':
        """Wait for complete member facts before resolving this block's geometry."""
        return replace(self, canonical_calls=0, deferred=deferred,
            block_source=source, template_mode='pending')

    def complete_geometry(self, deferred: object, *, mode: str = '',
                          reason: str = '') -> '_CornerBraceRootRoute':
        """Adopt complete geometry and discard the previous attempt's results."""
        return replace(self, canonical_calls=1, deferred=deferred,
            computation=None, views=(), admissions=(), stopped_candidates=(),
            unit_plan=None, body_ranking=None, pending_stop_messages=(),
            ownership_blocked=False, template_mode=mode, template_reason=reason)

    def bound_template(self, geometry: object) -> '_CornerBraceRootRoute':
        """Keep this root's source and adopt its already validated binding."""
        return replace(self, deferred=replace(self.deferred, geometry=geometry),
            template_mode='template')

    def with_computation(self, computation: object, admissions: tuple, *,
                         unit_plan: object, body_ranking: object,
                         ownership_blocked: bool) -> '_CornerBraceRootRoute':
        """Prepare computed evidence; callers retain the publication order."""
        return replace(self, computation=computation, admissions=admissions,
            unit_plan=unit_plan, body_ranking=body_ranking,
            ownership_blocked=ownership_blocked)

    def with_candidate_views(self, views: tuple, stopped_candidates: tuple,
                             pending_stop_messages: tuple) -> '_CornerBraceRootRoute':
        """Attach the actual provenance views and retained stop evidence."""
        return replace(self, views=views, stopped_candidates=stopped_candidates,
            pending_stop_messages=pending_stop_messages)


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


class _CornerBraceRecognitionOperation:
    """Borrow the existing active owner and discard all computation on exit."""
    def __init__(self, owner, contexts):
        self.owner = owner
        self.contexts = contexts
        self._roots = {}
        self._support_evidence = {}
        self._body_templates = {}
        self._template_generation = 0
        self._template_disabled = set()
        self._full_geometry = {}
        self._forced_full_roots = set()
        # Top-level sources whose CornerBrace models failed the one-model-per-
        # source check in this attempt (typed, recorded by the producer).
        self._source_model_conflicts = set()
        self._retry_inputs = {}
        self._retry_pending = False
        self._context_bound = contexts is not None

    def bind_context(self, contexts):
        if self._retry_pending:
            if not self.active or contexts != self.contexts or self._roots:
                raise AssertionError('Template retry changed the current operation scope')
            self._retry_pending = False
            return self.contexts
        if not self.active or self._context_bound or self._roots:
            raise RuntimeError('Recognition context may only be bound once in its current operation')
        self.contexts = contexts
        self._context_bound = True
        return self.contexts

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        had_canonical = bool(self.canonical)
        for evidence in self._support_evidence.values():
            evidence.close()
        self._support_evidence.clear()
        self._body_templates.clear()
        self._full_geometry.clear()
        self._template_disabled.clear()
        self._forced_full_roots.clear()
        self._retry_inputs.clear()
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
        return tuple(r for r in self._roots.values() if r.route == 'canonical')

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

    def _prepare_support_input(self, group, source_builder, contexts):
        """One audited source adapter shared by the staged migration entries."""
        from .corner_brace_tolerant_support import (
            _TolerantSupportBundle, _tolerant_support_bundle_from_group,
        )
        matching = tuple(c for c in contexts or () if c.root_key == group.key)
        context = matching[0] if len(matching) == 1 else None
        try:
            previous = self._retry_inputs.pop(group.key, None)
            reused = previous is not None and previous.bundle is not None
            if reused:
                bundle, reasons = self._repeat_support_input(group, previous, context), ()
            else:
                bundle, reasons = (source_builder(group, contexts)
                    if self.active else (None, ('missing_operation_context',)))
            if not reused and self.active and (bundle is not None or
                    set(reasons) <= {'style_unresolved', 'distinct_scope_partitions'}):
                from .corner_brace_support_audit import _CornerBraceSupportEvidence
                support_evidence = _CornerBraceSupportEvidence(self.owner, group.key)
                try:
                    tolerant, tolerant_reasons = _tolerant_support_bundle_from_group(
                        group, contexts, owner=self.owner, _support_evidence=support_evidence,
                        _canonical_bundle=bundle)
                except Exception:
                    support_evidence.close()
                    raise
                if tolerant is not None:
                    # Keep exact-only roots on their established typed bundle
                    # when normalization makes no computational change.
                    if bundle is None or tolerant.supports != bundle.supports:
                        bundle = tolerant
                    previous = self._support_evidence.pop(group.key, None)
                    if previous is not None:
                        previous.close()
                    self._support_evidence[group.key] = support_evidence
                elif bundle is None:
                    support_evidence.close()
                    reasons = tuple(sorted(set((*reasons, *tolerant_reasons))))
                else:
                    support_evidence.close()
        except Exception as exc:
            # Unsupported inputs return explicit reasons. An unexpected union
            # or trace error must also preserve the live staged transaction,
            # including when it occurs before the first core call is recorded.
            raise _CornerBraceCanonicalFailure(str(exc)) from exc
        return bundle, reasons

    def candidates(self, group, tolerances, *, external_occluding_lines=(),
                   _block_source=None, _source_scope=None):
        """The single formal CornerBrace dispatch: the unified source-only core.

        No old recognizer, protected rescue or legacy route remains reachable;
        unprovable sources return named unresolved diagnostics (F 6.1).
        """
        return self._stage_source_candidates(group, tolerances,
            external_occluding_lines=external_occluding_lines,
            _block_source=_block_source, _source_scope=_source_scope)

    def _stage_source_candidates(self, group, tolerances, *, external_occluding_lines=(),
                                 _block_source=None, _source_scope=None):
        """Private gated source-only entry: never invokes the old recognizer.

        Tests exercise this with the actual Importer operation before final
        dispatch retirement. No public new/old switch is introduced.
        """
        from . import recognition as rec
        from .corner_brace_scope import _assess_corner_brace_scope, _corner_brace_hidden_causes
        base_proof = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
                                          tuple(p.scope_evidence for p in group.primitives), self.contexts)
        if group.scope_evidence != base_proof:
            raise _CornerBraceCanonicalFailure('Current source decision differs from its Importer assessment')
        contexts = self.contexts
        if _source_scope is not None:
            members = tuple(group.constituent_groups)
            if (not members or _source_scope.root_key != group.key
                    or {member.key for member in members} != {c.root_key for c in _source_scope.constituents}
                    or any(sum(c == child for c in self.contexts or ()) != 1
                           for child in _source_scope.constituents)):
                raise _CornerBraceCanonicalFailure('Assembly evidence belongs to another current source scope')
            contexts = (_source_scope,)
        matching = tuple(c for c in contexts or () if c.root_key == group.key)
        context = matching[0] if len(matching) == 1 else None
        proof = _assess_corner_brace_scope(group.key, tuple(sorted(group.handles)),
                                          tuple(p.scope_evidence for p in group.primitives), contexts)
        if _source_scope is not None:
            group.scope_evidence = proof
            self.owner.collect(group, contexts)
        bundle, reasons = self._prepare_support_input(group,
            rec._corner_brace_geometry_support_from_group, contexts)
        if bundle is None:
            self.record(_CornerBraceRootRoute(group.key, proof, context,
                self.owner.token if self.active else None, 'Importer staged source', 'unresolved', tuple(reasons)))
            hidden = (_corner_brace_hidden_causes(tuple(p.scope_evidence for p in group.primitives))
                      if 'visibility_unresolved' in reasons else ())
            return [], [rec.ValidationMessage('error', 'CORNER_BRACE_SOURCE_SCOPE_UNRESOLVED',
                'CornerBrace source geometry could not be proved; reason=' + ','.join(reasons)
                + ('; hidden=' + ','.join(hidden) if hidden else ''),
                'corner_brace', tuple(sorted(group.handles)))]
        candidates, messages = self._defer_source_geometry(group, tolerances, bundle, context,
            external_occluding_lines=external_occluding_lines, block_source=_block_source)
        from .corner_brace_scope import _scope_mapping_authority_known
        if not _scope_mapping_authority_known(context):
            messages.append(rec.ValidationMessage('error', 'CORNER_BRACE_SOURCE_AUTHORITY_UNRESOLVED',
                '角撐本體來源已保留，但目前來源／採用權限證據不完整，請檢查保存的人工資料。',
                'corner_brace', tuple(sorted(group.handles))))
        return candidates, messages

    def _defer_source_geometry(self, group, tolerances, bundle, context, *,
                               external_occluding_lines=(), block_source=None):
        """The single finite Body/template producer; no adoption permission."""
        from .corner_brace_recognition import _build_canonical_geometry
        from .corner_brace_tolerant_support import _TolerantSupportBundle
        original = (bundle.proof.original if type(bundle) is _TolerantSupportBundle else bundle.proof)
        if original != group.scope_evidence or context is None:
            raise AssertionError('Canonical input proof differs from the current root decision')
        if type(bundle) is _TolerantSupportBundle and not bundle.proof.valid_for(self.owner):
            raise AssertionError('Tolerant input belongs to another source operation')
        self.record(_CornerBraceRootRoute(group.key, bundle.proof, context, self.owner.token,
            'Importer.convert', 'canonical', (), 1, bundle))
        if block_source is not None:
            from .corner_brace_block_body_templates import _block_body_source, _CornerBraceTemplateMiss
            try:
                source = _block_body_source(block_source, group, bundle, context, self.owner,
                    self._support_evidence.get(group.key))
            except _CornerBraceTemplateMiss:
                source = None
            if source is not None:
                deferred = _CornerBraceDeferredRootBundle(group.key, bundle.proof, context,
                    self.owner.token, group, bundle, None, tuple(external_occluding_lines))
                self.record(self._roots[group.key].pending_block(deferred, source))
                return [], []
        # Outside every metadata/unsupported catch: computation failures abort
        # the enclosing staged transaction, never retry the legacy recognizer.
        cached = self._full_geometry.get(group.key)
        if cached is not None and (cached[0] is not bundle or cached[1] != tolerances):
            raise AssertionError('Complete geometry belongs to another current root input/policy')
        geometry = cached[2] if cached is not None else None
        if cached is None:
            geometry = _build_canonical_geometry(bundle.root_key, bundle.source_handles,
                bundle.supports, tolerances)
            self._full_geometry[group.key] = (bundle,tolerances,geometry)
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
        self.record(self._roots[group.key].complete_geometry(deferred))
        # Waler/Strut facts are incomplete during role traversal. The late
        # activation owns admission and its single admitted-only Ownership.
        return [], []

    @staticmethod
    def _source_input_matches(group, bundle):
        """Match actual source rows/bits, not an ID or a prior safe flag."""
        from .recognition import _corner_brace_source_rows
        from .corner_brace_support_audit import _binary64_line
        from .corner_brace_tolerant_support import _TolerantSupportBundle
        def leaf_bits(leaf):
            return None if leaf is None else _binary64_line((leaf.transform, leaf.world_z))
        rows = _corner_brace_source_rows(group)
        actual = tuple((s.id,s.source_handle,p.entity_type,(pi,si),p.scope_evidence,
                        _binary64_line(tuple(tuple(point) for point in line)), leaf_bits(p.scope_evidence))
                       for s,pi,si,p,line in rows)
        expected = tuple((r.id,r.source_handle,r.entity_type,r.order,r.leaf,
                          _binary64_line(r.line), leaf_bits(r.leaf)) for r in bundle.raw)
        original = bundle.proof.original if type(bundle) is _TolerantSupportBundle else bundle.proof
        return (actual == expected and group.scope_evidence == original
                and group.role == 'corner_brace' and tuple(sorted(group.handles)) == bundle.source_handles)

    def _repeat_support_input(self, group, previous, context):
        """A staged retry may borrow only this root's actual audited input."""
        bundle = previous.bundle
        evidence = self._support_evidence.get(group.key)
        if (evidence is None or not evidence.valid_for(bundle,context=context,
                operation=self.owner.token,source_fingerprint=self.owner.source_fingerprint)
                or not self._source_input_matches(group, bundle)):
            raise AssertionError('Staged fallback cannot reuse changed or foreign root input')
        return bundle

    def restart_after_template_failure(self, failure):
        if (type(failure) is not _CornerBraceTemplateRetry or not self.active
                or not failure.roots or not failure.roots <= self._roots.keys()
                or not failure.roots-self._forced_full_roots):
            raise AssertionError('Template fallback cannot retry a completed original root')
        self._forced_full_roots.update(failure.roots)
        self._template_disabled.update(failure.disabled_keys)
        self._retry_inputs = dict(self._roots)
        for evidence in self._support_evidence.values():
            evidence.clear_template()
        self._body_templates.clear()
        self._roots.clear()
        self._source_model_conflicts.clear()
        self.owner._reset_staged_trace()
        self._retry_pending = True

    def _complete_block_root(self, route, tolerances, *, reason=''):
        from .corner_brace_recognition import _build_canonical_geometry
        evidence = self._support_evidence.get(route.root)
        if evidence is None or not evidence.valid_for(route.bundle,context=route.context,
                operation=self.owner.token):
            raise AssertionError('Complete fallback lost its own finite support evidence')
        cached = self._full_geometry.get(route.root)
        if cached is not None and (cached[0] is not route.bundle or cached[1] != tolerances):
            raise AssertionError('Complete fallback input/policy differs from its original core')
        geometry = cached[2] if cached is not None else None
        if cached is None:
            geometry = _build_canonical_geometry(route.root,route.bundle.source_handles,
                route.bundle.supports,tolerances)
            self._full_geometry[route.root] = (route.bundle,tolerances,geometry)
        evidence.clear_template()
        route = route.complete_geometry(replace(route.deferred, geometry=geometry),
            mode='fallback' if reason else 'complete', reason=reason)
        self.record(route)
        return route

    def _prepare_block_root(self, route, tolerances, *, roles=None):
        if route.route != 'canonical' or route.deferred.geometry is not None:
            return route
        from .corner_brace_block_body_templates import (
            _apply_block_body_template, _CornerBraceTemplateMiss,
            _CornerBraceBlockBodyTemplate, _CornerBraceBlockBodyCollection)
        source = route.block_source
        entry = self._body_templates.get(source.lookup_key)
        if route.root in self._forced_full_roots:
            return self._complete_block_root(route,tolerances,reason='staged_formal_gate_fallback')
        if entry is not None:
            prototype, template = entry
            if type(template) not in (_CornerBraceBlockBodyTemplate, _CornerBraceBlockBodyCollection):
                raise _CornerBraceCanonicalFailure('Unknown template registry evidence type')
            if not prototype.current():
                self._invalidate_template_generation(template)
            if not prototype.same_content(source):
                raise AssertionError('Template index collision does not prove actual content')
            try:
                geometry = _apply_block_body_template(template,source,route.bundle,route.context,
                    self.owner,self._support_evidence[route.root],tolerances)
                if geometry.binding is not None:
                    from .corner_brace_template_qualification import _validate_bound_template_relationships
                    if roles is None:
                        raise AssertionError('Collection adoption requires all current finite members')
                    _validate_bound_template_relationships(geometry.binding, roles, tolerances)
            except _CornerBraceTemplateMiss as exc:
                # A new skip-qualification miss must not disable the previously
                # valid body-only template and its complete Ownership route.
                fallback = getattr(template, 'fallback_template', None)
                if fallback is None:
                    return self._complete_block_root(route,tolerances,reason=str(exc))
                try:
                    geometry = _apply_block_body_template(fallback,source,route.bundle,route.context,
                        self.owner,self._support_evidence[route.root],tolerances)
                except _CornerBraceTemplateMiss as fallback_exc:
                    return self._complete_block_root(route,tolerances,reason=str(fallback_exc))
                geometry = replace(geometry, template=template)
                route = replace(route, template_reason=str(exc))
            route = route.bound_template(geometry)
            self.record(route)
            self._support_evidence[route.root].register_template(geometry,self)
            return route
        return self._complete_block_root(route,tolerances)

    def _template_finite_success(self, route, candidates, roles, tolerances, elevation_context):
        from copy import copy
        from . import recognition as rec
        from .corner_brace_recognition import _canonical_body_measurement_projection
        if route.ownership_blocked or len(candidates) != 1:
            return False
        candidate = copy(candidates[0])
        if (candidate.corner_brace_body_resolution != 'unique'
                or candidate.corner_brace_admission_evidence is None
                or not candidate.corner_brace_admission_evidence.admitted):
            return False
        candidate.corner_brace_body_evidence = _canonical_body_measurement_projection(
            candidate.corner_brace_body_evidence,tolerances)
        current = dict(roles,corner_brace=[candidate],corner_brace_evidence=[])
        if rec._refine_corner_brace_axis_intersections(current,tolerances):
            return False
        if (len(current['corner_brace']) != 1
                or len(candidate.corner_brace_relationship_assessments) != 1
                or not candidate.corner_brace_relationship_assessments[0].hard_valid):
            return False
        if elevation_context is not None:
            # Publication precedes project_candidates: this candidate still has
            # a CORE/TEMPLATE signature, while saved settings use the physical
            # target. Read that exact target only after proving this operation's
            # own body/coverage; do not create a source alias or borrow a value.
            from .corner_brace_scope import _scope_mapping_authority_known
            body = candidates[0].corner_brace_body_evidence
            views = tuple(view for view in route.views if view.body == body)
            if not _scope_mapping_authority_known(route.context):
                return False
            if (len(views) != 1 or views[0].operation is not self.owner.token
                    or views[0].source_fingerprint != self.owner.source_fingerprint):
                raise _CornerBraceCanonicalFailure('Template elevation lacks its current body provenance')
            with rec._corner_brace_root_provenance_checks(operation=self.owner.token,
                    _support_evidence=self._support_evidence[route.root]) as checked:
                if not rec._corner_brace_body_provenance_valid(views[0], _root_check=checked):
                    raise _CornerBraceCanonicalFailure('Template elevation body provenance is stale')
            target = rec._corner_brace_physical_target(body, scope_identity=views[0].scope_identity)
            candidate.corner_brace_body_evidence = replace(
                candidate.corner_brace_body_evidence, signature=target.signature)
            relation, = candidate.corner_brace_admission_evidence.relationships
            struts = tuple(m for m in roles.get('strut',())
                if tuple(sorted(m.handles)) == relation.strut_source_handles)
            contributors = relation.waler_contact_position.contributors
            walers = tuple(m for m in roles.get('waler',()) if any(
                tuple(sorted(m.handles)) == c.source_handles and m.split_subject == c.subject
                for c in contributors))
            if (len(struts) != 1 or not walers
                    or not elevation_context.compatible('corner_brace',candidate,'strut',struts[0])
                    or any(not elevation_context.compatible('corner_brace',candidate,'waler',m)
                           for m in walers)):
                return False
        return True

    def _publish_block_template(self, route, roles, tolerances, elevation_context):
        from .corner_brace_block_body_templates import (
            _make_block_body_template, _make_block_body_collection, _CornerBraceTemplateMiss)
        from . import recognition as rec
        source = route.block_source
        if (source is None or route.template_mode == 'template'
                or source.lookup_key in self._body_templates
                or source.lookup_key in self._template_disabled):
            return
        evidence = self._support_evidence[route.root]
        collection = None
        try:
            collection = _make_block_body_collection(source, route, tolerances, evidence,
                generation=self._template_generation+1)
        except _CornerBraceTemplateMiss as exc:
            route = replace(route, template_reason=str(exc))
            self.record(route)
        try:
            template = _make_block_body_template(source,route,roles,tolerances,
                evidence,generation=self._template_generation+1)
        except _CornerBraceTemplateMiss:
            template = None
        # Finite relationship qualification above uses fresh local candidates.
        # Also retain the current CornerBrace elevation gate before publication.
        candidates, _ = rec._corner_brace_candidates_from_evidence(
            route.deferred.group,route.computation.sources,route.computation.assessment,selected_view=True)
        by_signature = {a.body_signature:a for a in route.admissions}
        for candidate in candidates:
            candidate.corner_brace_admission_evidence = by_signature[candidate.corner_brace_body_evidence.signature]
        if template is not None and not self._template_finite_success(
                route,candidates,roles,tolerances,elevation_context):
            template = None
        if collection is not None:
            template = replace(collection, fallback_template=template)
        if template is None:
            return
        self._template_generation += 1
        self._body_templates[source.lookup_key] = (source,template)
        self.record(replace(route,template_mode='prototype'))

    def _invalidate_template_generation(self, template):
        from .corner_brace_block_body_templates import _CornerBraceBlockBodyCollection
        if type(template) is _CornerBraceBlockBodyCollection:
            raise _CornerBraceCanonicalFailure('Collection content or proof dependencies changed')
        roots = {template.prototype_root}
        roots.update(r.root for r in self.canonical if r.template_mode == 'template'
            and r.deferred.geometry.template is template)
        raise _CornerBraceTemplateRetry(roots,disabled_keys=(template.content_key,))

    @staticmethod
    def _attach_template_dispositions(candidates, route):
        from .corner_brace_body_disposition import (
            _CornerBraceBodyDisposition, _corner_brace_root_source_audit)
        geometry = route.deferred.geometry
        plan = geometry.unit_plan
        units = {signature:unit for unit in plan.units for signature in unit.body_signatures}
        audit = _corner_brace_root_source_audit(geometry,route.bundle,plan)
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            unit = units[body.signature]
            candidate.corner_brace_body_disposition = _CornerBraceBodyDisposition(
                root_key=route.root,body_signature=body.signature,
                admission=candidate.corner_brace_admission_evidence,
                unit_keys=(unit.key,),proposed_signature=body.signature,
                selection_proof_kinds=(unit.proof_kind,),
                selected_source_ids=tuple(tuple(f.id for f in t.fragments) for t in body.rail_tracks),
                source_audit=audit)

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

    @staticmethod
    def _body_selection(deferred, admissions, tolerances, *, _support_evidence=None):
        from .corner_brace_body_selection import _prove_corner_brace_body_units
        from .corner_brace_body_ranking import _rank_corner_brace_body_units
        plan = _prove_corner_brace_body_units(
            deferred.geometry, deferred.input_bundle, deferred.context,
            admissions, tolerances,
            _support_evidence=_support_evidence,
        )
        ranking = _rank_corner_brace_body_units(deferred.geometry, plan, admissions)
        if plan.root_key != deferred.root or ranking.root_key != deferred.root:
            raise AssertionError('Body selection belongs to another root')
        return plan, ranking

    @staticmethod
    def _attach_body_dispositions(candidates, plan, ranking, geometry, bundle):
        from .corner_brace_body_disposition import (
            _CornerBraceBodyDisposition, _corner_brace_root_source_audit,
        )
        from .recognition import _corner_brace_admission_stop_message
        scores = {item.body_signature: item for item in ranking.scores}
        outcomes = {item.unit_key: item for item in ranking.unit_outcomes}
        units = {unit.key: unit for unit in plan.units}
        source_audit = _corner_brace_root_source_audit(geometry, bundle, plan)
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
                selected_source_ids=tuple(tuple(fragment.id for fragment in track.fragments)
                                          for track in body.rail_tracks),
                source_audit=source_audit,
            )

    def finalize_body_dispositions(self, roles):
        """Keep finite success provisional until result connections are validated."""
        formal = tuple(roles.get('corner_brace', ()))
        for route in self.admission_routes:
            ranking = route.body_ranking
            if route.template_mode == 'template':
                outcomes = tuple((unit.key,signature,True)
                    for unit in route.unit_plan.units for signature in unit.body_signatures)
            elif ranking is not None and ranking.usable:
                outcomes = tuple((o.unit_key,o.proposed_signature,o.unique) for o in ranking.unit_outcomes)
            else:
                continue
            if (not self.active or route.operation is not self.owner.token
                    or route.context is not route.deferred.context
                    or route.bundle is not route.deferred.input_bundle):
                raise AssertionError('Body disposition outlived its source operation')
            successful = set()
            for unit_key, proposed_signature, unique in outcomes:
                if not unique or route.ownership_blocked:
                    continue
                matches = tuple(candidate for candidate in formal
                    if candidate.corner_brace_group_key == route.root
                    and candidate.corner_brace_body_evidence is not None
                    and candidate.corner_brace_body_evidence.signature == proposed_signature
                    and candidate.corner_brace_body_resolution == 'unique'
                    and candidate.corner_brace_admission_evidence is not None
                    and candidate.corner_brace_admission_evidence.admitted
                    and len(candidate.corner_brace_relationship_assessments) == 1
                    and candidate.corner_brace_relationship_assessments[0].hard_valid)
                if len(matches) == 1:
                    successful.add(unit_key)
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
        self._check_template_finalization({r.root for r in self.canonical if any(
            candidate.corner_brace_group_key == r.root
            and candidate.corner_brace_body_disposition is not None
            and candidate.corner_brace_body_disposition.status == 'finite_unit_winner'
            for candidate in formal)})
        return []

    def _check_template_finalization(self, successful_roots):
        from .corner_brace_block_body_templates import _CornerBraceBlockBodyTemplate, _CornerBraceBlockBodyCollection
        for source,template in tuple(self._body_templates.values()):
            if type(template) not in (_CornerBraceBlockBodyTemplate, _CornerBraceBlockBodyCollection):
                raise _CornerBraceCanonicalFailure('Unknown template registry evidence type')
            if not source.current() or (type(template) is not _CornerBraceBlockBodyCollection
                    and template.prototype_root not in successful_roots):
                self._invalidate_template_generation(template)
        for route in self.canonical:
            if self._independent_template(route):
                evidence = self._support_evidence.get(route.root)
                if evidence is None or not evidence.template_finite_valid_for(route.computation):
                    raise _CornerBraceCanonicalFailure('Collection lost its live finite evidence')
        failed = {r.root for r in self.canonical
            if r.template_mode == 'template' and not self._independent_template(r)
            and r.root not in successful_roots}
        if failed:
            raise _CornerBraceTemplateRetry(failed)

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
            if not self._live_route(disposition.root_key):
                continue
            if not _formally_connected(disposition, corners,
                                       result.corner_brace_connections, walers, struts):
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
        self._check_template_finalization({d.root_key for d in dispositions
            if d.status == 'successful_unit_winner'})
        dispositions, skipped_lines = self._retire_block_connector_lines(
            dispositions, corners, result.corner_brace_connections, walers, struts)
        from .corner_brace_body_disposition import corner_brace_blocking_admissions
        from .recognition import _corner_brace_block_lines_skipped_message
        updated = replace(result, _corner_brace_body_dispositions=tuple(dispositions))
        blocking_admissions = set(corner_brace_blocking_admissions(updated))
        messages = []
        for route in self.admission_routes:
            for candidate, message in route.pending_stop_messages:
                if candidate.corner_brace_admission_evidence in blocking_admissions:
                    messages.append(message)
            skipped = skipped_lines.get(route.root)
            if skipped is not None:
                handle, line_count = skipped
                messages.append(_corner_brace_block_lines_skipped_message(
                    route.deferred.group, handle, line_count))
        return replace(updated, messages=(*result.messages, *messages))

    def _live_route(self, root_key):
        route = self._roots.get(root_key)
        return (route is not None and route.operation is self.owner.token
                and not route.ownership_blocked
                and route.context is route.deferred.context
                and route.bundle is route.deferred.input_bundle)

    def _retire_block_connector_lines(self, dispositions, corners, connections, walers, struts):
        """D2: connector lines inside a fully successful single-INSERT root.

        Only stops whose messages were deferred to this finalizer (D1a) can be
        retired; the decision is typed and made before any message exists.
        Every condition is checked per root, all or nothing.
        """
        from .corner_brace_body_disposition import (
            BLOCK_NON_CORNER_LINES_STATUS, is_connector_line_stop,
            single_insert_source_handle,
        )
        by_root = {}
        for disposition in dispositions:
            by_root.setdefault(disposition.root_key, []).append(disposition)
        retired, skipped_lines = {}, {}
        for route in self.admission_routes:
            members = by_root.get(route.root, ())
            deferred = {candidate.corner_brace_admission_evidence
                        for candidate, _ in route.pending_stop_messages}
            stops = [d for d in members if not d.admission.admitted]
            admitted = [d for d in members if d.admission.admitted]
            if (not stops or not admitted or not self._live_route(route.root)
                    or any(d.status != 'original_path' or not d.blocking
                           or not is_connector_line_stop(d.admission)
                           or d.admission not in deferred
                           or d.source_audit is None for d in stops)):
                continue
            handles = {single_insert_source_handle(
                (ref.source_handle, ref.instance_path) for ref in d.source_audit.raw_source_refs)
                for d in members if d.source_audit is not None}
            if len(handles) != 1 or None in handles or handles & self._source_model_conflicts:
                continue
            if not all(_formally_connected(d, corners, connections, walers, struts)
                       for d in admitted):
                continue
            corner_sources = {source for d in admitted
                              for side in d.selected_source_ids for source in side}
            stop_sources = {source for d in stops
                            for side in d.selected_source_ids for source in side}
            if not stop_sources or corner_sources & stop_sources:
                continue
            for d in stops:
                retired[id(d)] = replace(d, status=BLOCK_NON_CORNER_LINES_STATUS, blocking=False)
            skipped_lines[route.root] = (next(iter(handles)), len(stop_sources))
        return [retired.get(id(d), d) for d in dispositions], skipped_lines

    def activate_deferred_roots(self, roles, tolerances, *, elevation_context=None):
        """Publish deferred roots from one complete current member-facts snapshot."""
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
            route = self._prepare_block_root(route, tolerances, roles=roles)
            from .corner_brace_block_body_templates import _CornerBraceTemplateMiss
            try:
                candidates, root_messages = self._activate_deferred_root(
                    root, route, roles, tolerances, existing_by_root, elevation_context)
            except _CornerBraceTemplateMiss as exc:
                if route.template_mode != 'template' or self._independent_template(route):
                    raise
                route = self._complete_block_root(route,tolerances,reason=str(exc))
                candidates, root_messages = self._activate_deferred_root(
                    root, route, roles, tolerances, existing_by_root, elevation_context)
            if (route.template_mode == 'template' and not self._independent_template(route)
                    and not self._template_finite_success(
                    self._roots[root], candidates, roles, tolerances, elevation_context)):
                route = self._complete_block_root(self._roots[root], tolerances,
                    reason='current_template_engineering_gate_failed')
                candidates, root_messages = self._activate_deferred_root(
                    root, route, roles, tolerances, existing_by_root, elevation_context)
            self._publish_block_template(self._roots[root], roles, tolerances, elevation_context)
            from .corner_brace_scope import _scope_mapping_authority_known
            if route.route == 'canonical' and not _scope_mapping_authority_known(route.context):
                # The common finite refinement retains non-unique source-only
                # bodies in its evidence channel, never in formal output.
                for candidate in candidates:
                    candidate.corner_brace_body_resolution = 'source_authority_unproved'
            activated[root] = candidates
            result_messages.extend(root_messages)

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

    @staticmethod
    def _independent_template(route):
        from .corner_brace_block_body_templates import _CornerBraceTemplateGeometry
        return (route.template_mode == 'template' and route.deferred is not None
                and type(route.deferred.geometry) is _CornerBraceTemplateGeometry
                and route.deferred.geometry.binding is not None)

    # Unit-proof gaps that the complete-root joint result can settle for the
    # source-model check. Scope/proof mismatches and any other reason still fail.
    _JOINT_SOURCE_MODEL_REASONS = frozenset({
        'single_body_unit_not_proved',
        'source_units_unproved',
        'unassigned_body_hypothesis',
    })

    @classmethod
    def _jointly_processed_distinct_models(cls, route, candidates):
        """Accept the complete-root joint result as distinct source models.

        Used only when source units alone are unproved. Every admitted Body of
        the original root must map to exactly one current unique candidate, and
        the mapped Bodies must use disjoint original source lines. Possible
        Bodies that failed admission are not a third member (user decision
        2026-12-14); their evidence is left untouched. This only settles
        MULTIPLE_MODELS_FROM_ONE_SOURCE, never recognition or Ownership.
        """
        from .corner_brace_body_selection import _body_source_ids
        plan, ranking = route.unit_plan, route.body_ranking
        if (not ranking.reasons
                or not set(ranking.reasons) <= cls._JOINT_SOURCE_MODEL_REASONS
                or not set(plan.reasons) <= cls._JOINT_SOURCE_MODEL_REASONS):
            return False
        scored = {score.body_signature for score in ranking.scores}
        if (len(scored) != len(ranking.scores)
                or not {body.signature for body in route.computation.bodies} <= scored):
            return False
        admitted = {score.body_signature for score in ranking.scores if score.admitted}
        mapped = []
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            if (body is None or tuple(sorted(candidate.handles)) != route.bundle.source_handles
                    or candidate.corner_brace_body_resolution != 'unique'):
                return False
            matches = tuple(actual for actual in route.computation.bodies
                if actual.signature in admitted and replace(body, signature=actual.signature) == actual)
            if len(matches) != 1:
                return False
            mapped.append(matches[0])
        signatures = [body.signature for body in mapped]
        if len(set(signatures)) != len(signatures) or set(signatures) != admitted:
            return False
        sources = [_body_source_ids(body) for body in mapped]
        return all(not (first & second)
                   for index, first in enumerate(sources) for second in sources[index + 1:])

    def record_source_model_conflict(self, source_handle):
        """The importer rejected this source's CornerBrace models as several models."""
        self._source_model_conflicts.add(source_handle)

    def independent_source_models(self, candidates, source_handle):
        """Validate current distinct units for the narrow source-model consumer."""
        from .corner_brace_block_body_templates import _CornerBraceBlockBodyCollection
        if not self.active or not candidates:
            return False
        roots = {candidate.corner_brace_group_key for candidate in candidates}
        if len(roots) != 1:
            return False
        route = self._roots.get(next(iter(roots)))
        if (route is None or route.computation is None or route.deferred is None or route.bundle is None
                or route.operation is not self.owner.token
                or route.context is not route.deferred.context
                or route.bundle is not route.deferred.input_bundle):
            return False
        evidence = self._support_evidence.get(route.root)
        if source_handle not in route.bundle.source_handles:
            return False
        if evidence is None:
            # No near-normalization certificate is available when a root has
            # saved per-Body elevation owners. Its unchanged exact source and
            # full core/unit proof can still establish distinct source models.
            # Re-read actual rows and reconstruct with the SAME exact helper;
            # this does not approve approximate union or a formal connection.
            from . import recognition as rec
            from .corner_brace_visible_support import _SupportBundle
            if type(route.bundle) is not _SupportBundle or not self._source_input_matches(
                    route.deferred.group, route.bundle):
                return False
            current, reasons = rec._corner_brace_geometry_support_from_group(
                route.deferred.group, (route.context,))
            if (reasons or current != route.bundle
                    or not rec._corner_brace_root_provenance_valid(route.bundle,
                        route.computation, route.context)):
                return False
        elif not evidence.valid_for(route.bundle, context=route.context, operation=route.operation):
            return False
        if route.route == 'canonical' and route.template_mode not in {'template', 'prototype'}:
            # Full recognition already proved and ranked these source units.
            # A template collection is an optimization, not a prerequisite for
            # recognizing two distinct physical members in the original root.
            plan, ranking = route.unit_plan, route.body_ranking
            if (plan is None or ranking is None
                    or plan.root_key != route.root or ranking.root_key != route.root
                    or route.ownership_blocked
                    or route.block_source is not None and not route.block_source.current()):
                return False
            if not plan.proved or not ranking.usable:
                return self._jointly_processed_distinct_models(route, candidates)
            units = {outcome.proposed_signature: outcome.unit_key
                for outcome in ranking.unit_outcomes if outcome.unique
                and any(unit.key == outcome.unit_key
                    and outcome.proposed_signature in unit.body_signatures for unit in plan.units)}
        else:
            if route.block_source is None:
                return False
            entry = self._body_templates.get(route.block_source.lookup_key)
            if (entry is None or type(entry[1]) is not _CornerBraceBlockBodyCollection
                    or not entry[0].current() or not route.block_source.current()
                    or not entry[0].same_content(route.block_source)):
                return False
            if self._independent_template(route):
                if not evidence.template_finite_valid_for(route.computation):
                    return False
                units = {signature:unit.key for unit in route.deferred.geometry.unit_plan.units
                         for signature in unit.body_signatures}
            elif entry[1].prototype_root == route.root:
                units = {unit.prototype_signature:unit.key for unit in entry[1].qualification.units}
            else:
                return False
        mapped = []
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            if (body is None or tuple(sorted(candidate.handles)) != route.bundle.source_handles
                    or candidate.corner_brace_body_resolution != 'unique'):
                return False
            # Public physical signatures are projected immediately before this
            # consumer. Match every remaining field to actual registered facts.
            matches = tuple(actual.signature for actual in route.computation.bodies
                if actual.signature in units and replace(body, signature=actual.signature) == actual)
            if len(matches) != 1:
                return False
            mapped.append(units[matches[0]])
        return len(mapped) == len(set(mapped))

    @staticmethod
    def template_debug_summary(route):
        """Bounded inert detail; no fake Ownership decision or live references."""
        import json
        geometry = route.deferred.geometry
        return json.dumps(dict(
            calculation='not_executed', reason='qualified_independent_body_template',
            root=route.root, prototype_root=geometry.template.prototype_root,
            generation=geometry.template.generation,
            units=tuple(dict(key=unit.key, bodies=unit.body_signatures,
                source_ids=unit.source_ids) for unit in geometry.unit_plan.units),
            cut_counts=tuple((signature,len(cuts))
                for signature,cuts in route.computation.terminal_cuts),
            source_count=len(route.computation.sources),
            independence='rebound_source_regions', geometry_budget_mm=0.5,
            body_length_budget_mm=12.0,
            stops=tuple((admission.body_signature,admission.rejection_reasons)
                for admission in route.admissions if not admission.admitted),
        ), ensure_ascii=True, separators=(',',':'))

    def _activate_template_root(self, route, roles, tolerances, existing_by_root, elevation_context):
        """Consume all reliably bound units; a local false retains its Body."""
        from . import recognition as rec
        from .corner_brace_recognition import _canonical_finite_bodies, _canonical_body_measurement_projection
        from .corner_brace_support_audit import _CornerBraceTemplateFiniteTrace
        deferred = route.deferred
        geometry = deferred.geometry
        evidence = self._support_evidence[route.root]
        if not evidence.template_valid_for(geometry):
            raise AssertionError('Adopted collection lost its actual root binding')
        admissions = self._measure_admissions(geometry.bodies, roles, tolerances)
        by_signature = {admission.body_signature:admission for admission in admissions}
        active = tuple(admission.body_signature for admission in admissions if admission.admitted)
        computation = _canonical_finite_bodies(geometry, route.bundle.supports, tolerances,
            bundle=route.bundle, active_signatures=active, _support_evidence=evidence)
        route = route.with_computation(computation, admissions,
            unit_plan=geometry.unit_plan, body_ranking=route.body_ranking,
            ownership_blocked=False)
        self.record(route)
        evidence.register_template_finite(computation, self)
        with rec._corner_brace_root_provenance_checks(operation=self.owner.token,
                _support_evidence=evidence) as root_check:
            views = tuple(rec._corner_brace_body_provenance_view(route.bundle, computation,
                route.context, body, (), operation=self.owner.token,
                source_fingerprint=self.owner.source_fingerprint, _root_check=root_check)
                for body in computation.bodies)
        if any(view is None for view in views):
            raise AssertionError('Bound collection lost finite raw provenance')
        by_body = {view.body.signature:view for view in views}
        candidates = rec._corner_brace_body_candidate_views(deferred.group, computation.sources,
            computation.bodies, external_occluding_lines=deferred.external_occluding_lines)
        prior = {candidate.corner_brace_body_evidence.signature:candidate
            for candidate in existing_by_root.get(route.root, ())
            if candidate.corner_brace_body_evidence is not None}
        kept, stopped, stop_messages = [], [], []
        for candidate in candidates:
            body = candidate.corner_brace_body_evidence
            candidate.corner_brace_finite_trace = _CornerBraceTemplateFiniteTrace(by_body[body.signature], evidence)
            candidate.corner_brace_admission_evidence = by_signature[body.signature]
            previous = prior.get(body.signature)
            if previous is not None:
                candidate.elevation_sources = previous.elevation_sources
            elif elevation_context is not None:
                identity = elevation_context.identity('corner_brace', candidate)
                candidate.elevation_sources = (identity,) if identity else ()
            measured = _canonical_body_measurement_projection(body, tolerances)
            candidate.selected_rail_lines = tuple(track.supporting_line for track in measured.rail_tracks)
            candidate.boundary_lines = tuple(dict.fromkeys((*candidate.selected_rail_lines,
                *body.terminal_plate_evidence, *candidate.corner_brace_occluding_lines)))
            if candidate.corner_brace_admission_evidence.admitted:
                kept.append(candidate)
            else:
                candidate.corner_brace_body_resolution = 'stopped'
                stopped.append(candidate)
                stop_messages.append(rec._corner_brace_admission_stop_message(
                    candidate.corner_brace_admission_evidence, body))
        self._attach_template_dispositions(candidates, route)
        self.record(route.with_candidate_views(views, tuple(stopped),
            tuple(zip(stopped, stop_messages))))
        return kept, []

    def _activate_deferred_root(self, root, route, roles, tolerances, existing_by_root,
                                elevation_context):
        from . import recognition as rec
        from .corner_brace_recognition import (
            _canonical_body_measurement_projection, _canonical_finite_ownership)
        result_messages = []
        deferred = route.deferred
        if (deferred is None
                or deferred.operation is not self.owner.token
                or deferred.context is not route.context
                or deferred.input_bundle is not route.bundle):
            raise AssertionError('Deferred CornerBrace root belongs to another operation')

        if self._independent_template(route):
            return self._activate_template_root(route, roles, tolerances, existing_by_root, elevation_context)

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
        template_view = route.template_mode == 'template'
        if route.route == 'canonical':
            if template_view:
                from .corner_brace_block_body_templates import _CornerBraceTemplateMiss
                if len(admitted_bodies) != 1:
                    raise _CornerBraceTemplateMiss('current_template_admission_failed')
                unit_plan = deferred.geometry.unit_plan
                ownership_geometry = deferred.geometry
                active_signatures = tuple(b.signature for b in admitted_bodies)
            else:
                unit_plan, body_ranking = self._body_selection(deferred, admissions, tolerances,
                    _support_evidence=self._support_evidence.get(root))
                ownership_geometry = replace(deferred.geometry,bodies=admitted_bodies)
                active_signatures = body_ranking.active_signatures if body_ranking.usable else None
            computation = _canonical_finite_ownership(
                ownership_geometry,
                deferred.input_bundle.supports,
                tolerances,
                bundle=deferred.input_bundle,
                active_signatures=active_signatures,
                _support_evidence=self._support_evidence.get(root),
            )
            if (not computation.bodies
                    and not rec._corner_brace_root_provenance_valid(
                        deferred.input_bundle,
                        computation,
                        route.context,
                        _support_evidence=self._support_evidence.get(root),
                    )):
                raise AssertionError('Zero-body canonical root lost its original source evidence')

            with rec._corner_brace_root_provenance_checks(
                operation=self.owner.token,
                _support_evidence=self._support_evidence.get(root),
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
            # Only unified-core roots are deferred for admission (F 6.1).
            raise AssertionError('Deferred CornerBrace root is not a unified-core route')

        candidates, candidate_messages = rec._corner_brace_candidates_from_evidence(
            deferred.group,
            computation.sources,
            computation.assessment,
            external_occluding_lines=deferred.external_occluding_lines,
            selected_view=template_view or (body_ranking is not None and body_ranking.usable),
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
            # The post-admission computation can be empty even when reliable
            # source Bodies exist. Describe the actual stage that failed;
            # keep the original blocking code, owners and engineering facts.
            if not provisional_bodies:
                root_reason = 'zero_body_hypotheses'
            elif not admitted_bodies:
                root_reason = ','.join(sorted({reason for admission in admissions
                    for reason in admission.rejection_reasons}))
            else:
                root_reason = 'multiple_body_hypotheses'
            candidate_messages = [
                replace(
                    message,
                    message=(
                        'CornerBrace root has no unique Body solution; '
                        f'body_hypothesis_count={len(provisional_bodies)}; '
                        f'reason={root_reason}.'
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
        selected_unit_view = template_view or (body_ranking is not None and body_ranking.usable)
        if template_view:
            self._attach_template_dispositions(candidates,route)
        elif body_ranking is not None:
            self._attach_body_dispositions(
                (*candidates, *stopped_candidates), unit_plan, body_ranking,
                deferred.geometry, deferred.input_bundle,
            )
        # The root-level ambiguity remains the single completion blocker;
        # each stopped Body is still retained below as structured evidence.
        # D1a: a single-INSERT root whose zero-relationship stops may be
        # connector lines hands its stops to the result finalizer, which
        # publishes every one that its typed disposition still blocks.
        deferred_block_stops = (
            not root_unresolved and not selected_unit_view
            and _block_stops_await_disposition(deferred.input_bundle, stopped_candidates))
        if not root_unresolved and not selected_unit_view and not deferred_block_stops:
            result_messages.extend(stop_messages)
        completed = route.with_computation(computation, admissions,
            unit_plan=unit_plan, body_ranking=body_ranking,
            ownership_blocked=ownership_unresolved)
        self.record(completed.with_candidate_views(views, stopped_candidates,
            tuple(zip(stopped_candidates, stop_messages))
                if (selected_unit_view or deferred_block_stops) and not root_unresolved else ()))
        return list(candidates), result_messages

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
                    _operation=self.owner.token, elevation_context=elevation_context, _events=_events,
                    _support_evidence=self._support_evidence.get(key))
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
        from .corner_brace_scope import _physical_source_scope_identity
        for route in self.canonical:
            bodies = route.deferred.geometry.bodies
            scope_identity = _physical_source_scope_identity(route.bundle.raw,
                route.context, self.owner.source_fingerprint)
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
