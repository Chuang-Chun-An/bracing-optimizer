"""Private typed adapter for proved tolerant supports in one live operation.

The original exact ScopeDecision is preserved. This bundle never impersonates
that decision, and a projected trace never grants a raw source more coverage.
"""
from dataclasses import dataclass
from fractions import Fraction

from .corner_brace_scope import _CornerBraceTolerantScopeProof, _tolerant_scope_styles
from .corner_brace_visible_support import (
    _TolerantSupportProjection, _exact_interval, _project_tolerant_supports,
)


_CORNER_BRACE_SUPPORT_EQUIVALENCE_MM = Fraction('1e-10')


@dataclass(frozen=True)
class _TolerantSupportBundle:
    proof: _CornerBraceTolerantScopeProof
    projection: _TolerantSupportProjection

    def __post_init__(self):
        if (type(self.proof) is not _CornerBraceTolerantScopeProof
                or type(self.projection) is not _TolerantSupportProjection):
            raise TypeError('Tolerant input requires its actual immutable proof and projection')

    @property
    def root_key(self):
        return self.proof.context.root_key

    @property
    def source_handles(self):
        return self.proof.context.source_handles

    @property
    def raw(self):
        return self.projection.raw

    @property
    def supports(self):
        return self.projection.supports

    @property
    def scope_key(self):
        if not self.proof.common_styles:
            return self.proof.original.computation_key
        leaf = self.raw[0].leaf
        context = self.proof.context
        z = leaf.world_z[0]
        z = 0.0 if z == 0.0 else z
        # Match the established scalar scope namespace. Never embed a private
        # proof/context record or its producer/rejection details in a target.
        return repr(('direct-finite-support-v1', self.root_key, leaf.effective_layer,
                     leaf.usage, leaf.role, self.proof.common_styles, leaf.visible, z,
                     context.elevation_owner, context.elevation_status,
                     context.activity_owner, context.activity, context.authority,
                     context.target_owners))

    def trace_line(self, line):
        """Actual finite carrier/cut -> all original limited witnesses.

        A shared representative is not a source junction or a manual alias.
        Original endpoint parameters and the clipped query range stay distinct.
        """
        key, lo, hi = _exact_interval(line)
        matches = tuple(i for i in self.projection.representative_indices
                        if self.projection.exact_supports[i].line_key == key
                        and self.projection.exact_supports[i].start <= lo < hi
                        <= self.projection.exact_supports[i].end)
        if len(matches) != 1:
            return ()
        return self.projection.trace_interval(matches[0], lo, hi)

    def trace_carrier_cut(self, carrier, cut):
        """Project an explicitly registered cut on its original finite carrier.

        Existing finite-junction arithmetic can return a binary64 cut slightly
        off the exact carrier. The caller must prove the carrier reference; no
        near-line search, new equivalence or geometry alteration occurs here.
        """
        key, lo, hi = _exact_interval(carrier)
        matches = tuple(i for i in self.projection.representative_indices
                        if self.projection.exact_supports[i].line_key == key
                        and self.projection.exact_supports[i].start == lo
                        and self.projection.exact_supports[i].end == hi)
        if len(matches) != 1:
            return ()
        origin, end = self.projection.exact_supports[matches[0]].exact_line
        direction = tuple(b-a for a, b in zip(origin, end))
        length_squared = sum(d*d for d in direction)
        parameters = sorted(sum((Fraction(v)-a)*d for v, a, d in zip(point, origin, direction))
                            / length_squared for point in cut)
        start, stop = max(Fraction(0), parameters[0]), min(Fraction(1), parameters[1])
        if start >= stop:
            return ()
        return self.projection.trace_interval(matches[0], lo+(hi-lo)*start, lo+(hi-lo)*stop)


def _tolerant_bundle_valid(bundle, *, context=None, operation=None, source_fingerprint=None,
                           _support_evidence=None):
    """Reproduce the producer facts; neither a token nor a class is authority."""
    if type(bundle) is not _TolerantSupportBundle:
        return False
    if _support_evidence is not None:
        from .corner_brace_support_audit import _CornerBraceSupportEvidence
        return (type(_support_evidence) is _CornerBraceSupportEvidence
                and _support_evidence.valid_for(bundle, context=context,
                    operation=operation, source_fingerprint=source_fingerprint))
    proof, projection = bundle.proof, bundle.projection
    if (not proof.source_fingerprint or not projection.raw
            or proof.original != projection.original_decision or proof.context != projection.context
            or (context is not None and proof.context != context)
            or (operation is not None and proof.operation is not operation)
            or (source_fingerprint is not None and proof.source_fingerprint != source_fingerprint)):
        return False
    # Exact reconstruction validates raw membership, all direct measurements,
    # deterministic representatives, boundary facts, and absence of gap union.
    expected, reasons = _project_tolerant_supports(
        projection.raw, (proof.context,), operation_key=projection.operation_key,
        epsilon_mm=_CORNER_BRACE_SUPPORT_EQUIVALENCE_MM)
    return (not reasons and expected == projection
            and _tolerant_scope_styles(projection) == (proof.groups, proof.common_styles))


def _tolerant_support_bundle_from_group(group, contexts, *, owner, _support_evidence=None,
                                        _canonical_bundle=None):
    from .corner_brace_scope import _produce_tolerant_corner_brace_scope
    # A caller's composite marker is not evidence of a common source scope.
    if group.constituent_groups and not any(
            c.root_key == group.key and c.constituents for c in contexts or ()):
        return None, ('aggregate_scope_unproved',)
    proof, projection, reasons = _produce_tolerant_corner_brace_scope(
        group, contexts, owner=owner, epsilon_mm=_CORNER_BRACE_SUPPORT_EQUIVALENCE_MM)
    if proof is None:
        return None, reasons
    bundle = _TolerantSupportBundle(proof, projection)
    if _support_evidence is not None:
        from .corner_brace_support_audit import _CornerBraceSupportEvidence
        if type(_support_evidence) is not _CornerBraceSupportEvidence:
            raise TypeError('Expected the actual root support evidence owner')
        _support_evidence.register(bundle, group, _canonical_bundle=_canonical_bundle)
    if not proof.valid_for(owner) or not _tolerant_bundle_valid(bundle,
            _support_evidence=_support_evidence):
        raise AssertionError('Tolerant scope does not match its current source operation')
    return bundle, ()
