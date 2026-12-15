"""Private root-local support certificate audit and live consumption owner.

Structural facts never confer authority on a different root or operation.
The independent audit verifies finite constraints without rerunning producers.
No record here is part of persistence or a global cache.
"""
from dataclasses import dataclass
from fractions import Fraction
import struct

from . import corner_brace_visible_support as support
from .corner_brace_scope import _assess_corner_brace_scope, _tolerant_scope_styles
from .corner_brace_tolerant_support import (
    _TolerantSupportBundle, _CORNER_BRACE_SUPPORT_EQUIVALENCE_MM as EPS,
)

def _binary64_line(line: tuple) -> tuple:
    return tuple(tuple(struct.pack('>d', value).hex() for value in p) for p in line)

def _audit_tolerant_support(bundle: object, group: object) -> bool:
    from .recognition import _corner_brace_source_rows
    if type(bundle) is not _TolerantSupportBundle:
        return False
    p = bundle.projection
    raw = p.raw
    if not raw or type(raw) is not tuple or any(type(r) is not support._RawFragment for r in raw):
        return False
    rows = _corner_brace_source_rows(group)
    if len(raw) != len(rows) or len({r.id for r in raw}) != len(raw):
        return False
    for r, (source, pi, si, primitive, original) in zip(raw, rows):
        if (r.id != source.id or r.source_handle != source.source_handle
            or r.order != (pi,si) or r.entity_type != primitive.entity_type
            or r.leaf != primitive.scope_evidence or _binary64_line(r.line) != _binary64_line(original)
            or _binary64_line((r.leaf.transform, r.leaf.world_z)) != _binary64_line(
                (primitive.scope_evidence.transform, primitive.scope_evidence.world_z))
            or not support._finite_input(r.line)):
            return False
    if any(not support._resolved_projection_style(r.leaf) for r in raw):
        return False
    from .corner_brace_scope import _source_membership_valid
    if not _source_membership_valid(bundle.root_key, bundle.source_handles,
                                     tuple(r.leaf for r in raw), bundle.proof.context):
        return False
    if len({(bundle.root_key,r.leaf.effective_layer,r.leaf.role,r.leaf.usage,
             r.leaf.visible,r.leaf.world_z) for r in raw}) != 1:
        return False
    decision = _assess_corner_brace_scope(bundle.root_key, bundle.source_handles,
        tuple(r.leaf for r in raw), (bundle.proof.context,))
    from .corner_brace_scope import _tolerant_normalization_reasons
    if (decision != p.original_decision or decision != bundle.proof.original
        or bundle.proof.context != p.context or not bundle.proof.source_fingerprint
        or not p.operation_key or _tolerant_normalization_reasons(decision, bundle.proof.context)):
        return False
    intervals = tuple(support._exact_interval(r.line) for r in raw)
    exact = p.exact_supports
    if not exact or type(exact) is not tuple or tuple(sorted(exact,key=lambda s:s.geometry_key)) != exact:
        return False
    raw_owners = {}
    for index, s in enumerate(exact):
        if type(s) is not support._FiniteSupport or not s.start < s.end:
            return False
        members = [i for i,(key,lo,hi) in enumerate(intervals)
                   if key == s.line_key and s.start <= lo < hi <= s.end]
        markers = sorted({value for i in members for value in intervals[i][1:]})
        if not markers or (markers[0],markers[-1]) != (s.start,s.end):
            return False
        expected_atoms = tuple((lo,hi,tuple(i for i in members if intervals[i][1]<=lo<hi<=intervals[i][2]))
                               for lo,hi in zip(markers,markers[1:]))
        if any(not indices for _,_,indices in expected_atoms) or expected_atoms != tuple(
                (a.start,a.end,a.raw_indices) for a in s.atoms):
            return False
        if s.endpoint_coverage != tuple((v,tuple(i for i in members if intervals[i][1]<=v<=intervals[i][2]))
                                       for v in markers):
            return False
        relations=[]
        for i in members:
            if i in raw_owners:
                return False
            raw_owners[i]=index
            for j in members:
                if i==j:continue
                lo,hi=intervals[i][1:];a,b=intervals[j][1:]
                if (lo,hi)==(a,b):
                    relations.append((i,j,'duplicate' if raw[i].line[0]==raw[j].line[0] else 'reverse_duplicate'))
                elif a<=lo and hi<=b:relations.append((i,j,'covered'))
        if s.relations != tuple(sorted(relations)):
            return False
    if set(raw_owners) != set(range(len(raw))):
        return False
    # Adjacent certificates on the same exact line must have been maximal.
    by_line={}
    for s in exact:by_line.setdefault(s.line_key,[]).append((s.start,s.end))
    if any(any(b>=c for (_,b),(c,_) in zip(sorted(v),sorted(v)[1:])) for v in by_line.values()):
        return False
    ranked=sorted(range(len(exact)),key=lambda i:(-exact[i].squared_length,exact[i].geometry_key))
    retained=[]
    aliases=[]
    # Same EPS-expanded bbox test as before; each line and box computed once per call.
    exact_lines=tuple(s.exact_line for s in exact)
    boxes=tuple(tuple((min(q[k] for q in line)-EPS,max(q[k] for q in line)+EPS) for k in (0,1))
                for line in exact_lines)
    def possible(member_index, rep_index):
        box=boxes[rep_index]
        return all(box[k][0] <= point[k] <= box[k][1]
                   for point in exact_lines[member_index] for k in (0,1))
    for i in ranked:
        eligible=[]
        for j in retained:
            if possible(i,j):
                measured=support._match_finite_support(exact[i],exact[j],epsilon_mm=EPS)
                if measured.admissible:eligible.append((j,measured))
        if eligible:rep,measured=eligible[0]
        else:
            rep=i;retained.append(i)
            measured=support._match_finite_support(exact[i],exact[i],epsilon_mm=EPS)
        aliases.append((i,rep,measured,tuple(j for j,_ in eligible)))
    if tuple(sorted(retained,key=lambda i:exact[i].geometry_key)) != p.representative_indices:
        return False
    if tuple(sorted(aliases)) != tuple((a.support_index,a.representative_index,a.match,a.eligible_representatives)
                                      for a in p.direct_aliases):
        return False
    alias_by_index={i:rep for i,rep,_,_ in aliases}
    if tuple(r.raw_index for r in p.raw_projections) != tuple(range(len(raw))):
        return False
    for r in p.raw_projections:
        owner=raw_owners[r.raw_index];rep=alias_by_index[owner]
        key,lo,hi=intervals[r.raw_index]
        member=support._FiniteSupport(key,lo,hi,(),(),())
        measured=support._match_finite_support(member,exact[rep],epsilon_mm=EPS)
        if (not measured.admissible or (r.support_index,r.representative_index,r.match)!=(owner,rep,measured)):
            return False
    return _tolerant_scope_styles(p)==(bundle.proof.groups,bundle.proof.common_styles)


@dataclass(frozen=True)
class _CornerBraceAuditedSupportFacts:
    bundle: object
    certificate: _TolerantSupportBundle
    context: object
    operation: object
    source_fingerprint: str
    dependencies: tuple


@dataclass(frozen=True)
class _CornerBraceTemplateFiniteTrace:
    """Actual registered finite evidence, explicitly without an assessment."""
    view: object
    evidence: object

    def __deepcopy__(self, memo):
        # Source-catalogue candidate copies contain inert geometry only. A live
        # registry/operation grant must never be copied into result ownership.
        return None

    def valid_for(self, candidate) -> bool:
        from .recognition import _corner_brace_body_provenance_valid, _corner_brace_root_provenance_checks
        from .corner_brace_recognition import _canonical_body_measurement_projection
        body = candidate.corner_brace_body_evidence
        if (body is None or candidate.corner_brace_end_plate_ownership is not None
                or tuple(sorted(candidate.handles)) != self.view.body.source_handles
                or candidate.corner_brace_group_key != self.view.body.group_key
                or not self.evidence.template_finite_valid_for(self.view.computation)):
            return False
        expected = self.view.body
        if body != expected and body != _canonical_body_measurement_projection(
                expected, self.view.computation.geometry.template.tolerances):
            return False
        with _corner_brace_root_provenance_checks(operation=self.view.operation,
                _support_evidence=self.evidence) as check:
            return _corner_brace_body_provenance_valid(self.view, _root_check=check)


class _CornerBraceSupportEvidence:
    """One root's checked immutable facts, borrowed from a live replay owner."""

    def __init__(self, owner: object, root: str):
        from .corner_brace_replay_trace import _CornerBraceReplayOperation
        if (type(owner) is not _CornerBraceReplayOperation or not owner.active
                or type(root) is not str or not root):
            raise ValueError('Support evidence requires its actual active operation/root')
        self._owner = owner
        self._root = root
        self._facts = None
        self._active = True
        self._template_registration = None
        self._template_finite_registration = None

    @staticmethod
    def _dependencies() -> tuple:
        from . import corner_brace_scope as scope
        from . import corner_brace_tolerant_support as tolerant
        from . import recognition
        return (_audit_tolerant_support, _binary64_line, support._exact_interval,
                support._finite_input, support._match_finite_support,
                support._resolved_projection_style, support._union_supports,
                support._project_tolerant_supports, support._immutable_scope_value,
                scope._assess_corner_brace_scope, scope._tolerant_scope_styles,
                scope._resolved_scope_style, scope._tolerant_normalization_reasons,
                scope._CornerBraceScopeDecision.computation_key,
                recognition._corner_brace_source_rows,
                tolerant._CORNER_BRACE_SUPPORT_EQUIVALENCE_MM,
                tolerant._tolerant_bundle_valid, EPS,
                support._FiniteSupport, support._RawFragment, support._CoverageAtom,
                support._FiniteSupport.exact_line, support._FiniteSupport.geometry_key,
                support._FiniteSupport.squared_length, support._FiniteSupport.line)

    def register(self, bundle: object, group: object, *, _canonical_bundle=None) -> None:
        """Audit once before sharing; a replacement needs its own evidence owner."""
        if not self._active or self._owner is None or not self._owner.active:
            raise RuntimeError('Support evidence owner has expired')
        if self._facts is not None:
            raise RuntimeError('Support evidence can only be registered once')
        if (type(bundle) is not _TolerantSupportBundle or bundle.root_key != self._root
                or not bundle.proof.valid_for(self._owner)):
            raise AssertionError('Support evidence belongs to a different live root/owner')
        # This walk rejects mutable/unknown nested data before reference reuse.
        support._immutable_scope_value(bundle.projection)
        if not _audit_tolerant_support(bundle, group):
            raise AssertionError('Independent finite support certificate audit failed')
        selected = bundle
        if (_canonical_bundle is not None
                and _canonical_bundle.supports == bundle.supports):
            # Preserve an unchanged exact root's original namespace and typed
            # bundle. Its own actual records must match this root's fully
            # audited certificate, never another root's representative groups.
            from .corner_brace_scope import _CornerBraceScopeDecision
            exact = _canonical_bundle
            support._immutable_scope_value(exact)
            if (type(exact) is not support._SupportBundle
                    or type(exact.proof) is not _CornerBraceScopeDecision
                    or exact.proof != bundle.proof.original or not exact.proof.geometry_proved
                    or exact.root_key != bundle.root_key
                    or exact.source_handles != bundle.source_handles
                    or exact.raw != bundle.raw
                    or tuple(_binary64_line(r.line) for r in exact.raw)
                        != tuple(_binary64_line(r.line) for r in bundle.raw)):
                raise AssertionError('Exact bundle does not match its audited current-root certificate')
            selected = exact
        self._facts = _CornerBraceAuditedSupportFacts(
            selected, bundle, bundle.proof.context, self._owner.token,
            self._owner.source_fingerprint, self._dependencies())

    def valid_for(self, bundle: object, *, context: object = None,
                  operation: object = None, source_fingerprint: str | None = None) -> bool:
        """Recheck live grant and dependencies; never cache an authority verdict."""
        facts = self._facts
        if (not self._active or facts is None or self._owner is None
                or not self._owner.active
                or (bundle is not facts.bundle and bundle is not facts.certificate)
                or type(bundle) not in (_TolerantSupportBundle, support._SupportBundle)
                or bundle.root_key != self._root
                or not facts.certificate.proof.valid_for(self._owner)
                or self._owner.token is not facts.operation
                or self._owner.source_fingerprint != facts.source_fingerprint
                or (context is not None and context is not facts.context)
                or (operation is not None and operation is not facts.operation)
                or (source_fingerprint is not None and source_fingerprint != facts.source_fingerprint)
                or self._dependencies() != facts.dependencies):
            return False
        # Reassessment reads current consumer context, not a saved safe flag.
        current = facts.context if context is None else context
        return _assess_corner_brace_scope(bundle.root_key, bundle.source_handles,
            tuple(raw.leaf for raw in bundle.raw), (current,)) == facts.certificate.proof.original

    def close(self) -> None:
        self._active = False
        self._facts = None
        self._owner = None
        self._template_registration = None
        self._template_finite_registration = None

    def audited_projection_for(self, bundle: object, *, context=None, operation=None):
        """Return actual audited aliases after rechecking this root's live grant."""
        if not self.valid_for(bundle, context=context, operation=operation):
            raise AssertionError('Audited projection requires its current root and live owner')
        return self._facts.certificate.projection

    def register_template(self, geometry: object, operation: object) -> None:
        """Bind an actual locally produced measurement, never a full-core claim."""
        from .corner_brace_activation import _CornerBraceRecognitionOperation
        from .corner_brace_block_body_templates import _CornerBraceTemplateGeometry
        if (type(operation) is not _CornerBraceRecognitionOperation
                or operation.owner is not self._owner or not operation.active
                or type(geometry) is not _CornerBraceTemplateGeometry
                or geometry.root_key != self._root):
            raise AssertionError('Template measurement requires its actual current root operation')
        route = operation._roots.get(self._root)
        entry = operation._body_templates.get(geometry.template.content_key)
        if (route is None or route.deferred.geometry is not geometry
                or entry is None or entry[1] is not geometry.template
                or not entry[0].same_content(geometry.source)
                or not self.valid_for(route.bundle, context=route.context, operation=route.operation)):
            raise AssertionError('Template measurement was not produced by this root registry')
        self._template_registration = (geometry, operation, entry)

    def template_valid_for(self, geometry: object) -> bool:
        registration = self._template_registration
        if registration is None or registration[0] is not geometry:
            return False
        _, operation, entry = registration
        route = operation._roots.get(self._root)
        return (self._active and operation.active and operation.owner is self._owner
                and route is not None and route.deferred.geometry is geometry
                and operation._body_templates.get(geometry.template.content_key) is entry
                and entry[1] is geometry.template and entry[0].current() and geometry.source.current()
                and self.valid_for(route.bundle, context=route.context, operation=route.operation))

    def register_template_finite(self, computation: object, operation: object) -> None:
        """Register exactly the finite adapter produced for this adopted binding."""
        from .corner_brace_recognition import _CanonicalFiniteBodies
        if (type(computation) is not _CanonicalFiniteBodies
                or computation.geometry.binding is None
                or not self.template_valid_for(computation.geometry)
                or self._template_registration[1] is not operation
                or operation._roots[self._root].computation is not computation):
            raise AssertionError('Finite template evidence was not produced by this live root')
        self._template_finite_registration = computation

    def template_finite_valid_for(self, computation: object) -> bool:
        return (self._template_finite_registration is not None
                and self._template_finite_registration is computation
                and self._template_registration is not None
                and self.template_valid_for(computation.geometry)
                and self._template_registration[1]._roots[self._root].computation is computation)

    def clear_template(self) -> None:
        self._template_registration = None
        self._template_finite_registration = None
