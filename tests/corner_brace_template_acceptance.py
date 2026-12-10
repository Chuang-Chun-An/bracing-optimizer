"""Development-only T7 comparison; never authorizes a recognition result."""
import math


def template_difference(reference, actual, old_admission, admission):
    normal = reference.canonical_normal
    direction = reference.canonical_direction
    result = {
        'width_mm': abs(actual.rail_separation_mm-reference.rail_separation_mm),
        'axis_lateral_mm': max(abs(math.fsum((p[k]-reference.midline[0][k])*normal[k]
            for k in (0, 1))) for p in actual.midline),
        'body_span_mm': abs(math.dist(*actual.midline)-math.dist(*reference.midline)),
        'direction_degrees': math.degrees(math.atan2(abs(direction[0]*actual.canonical_direction[1]
            -direction[1]*actual.canonical_direction[0]),
            abs(math.fsum(a*b for a,b in zip(direction,actual.canonical_direction))))),
        'original_visible_mm': old_admission.visible_lengths_mm,
        'template_visible_mm': admission.visible_lengths_mm,
        'finite_endpoints': (reference.midline, actual.midline),
        'formal_span_mm': (abs(admission.expected_span_mm-old_admission.expected_span_mm)
                           if old_admission.admitted and admission.admitted else None),
        # Both producers use the Waler, Strut role order. Never nearest-match.
        'contacts_mm': ([math.dist(p,q) for p,q in zip(old_admission.finite_intersections,
            admission.finite_intersections)] if old_admission.admitted and admission.admitted else None),
        'relationship_identities_equal': [(r.waler_source_handles,r.strut_source_handles)
            for r in old_admission.relationships] == [(r.waler_source_handles,r.strut_source_handles)
            for r in admission.relationships],
    }
    return result


def within_template_budget(difference):
    """Inclusive approved limits, with no rounding allowance or runtime epsilon."""
    small = (difference['width_mm'], difference['axis_lateral_mm'],
             difference['formal_span_mm'], *(difference['contacts_mm'] or ()))
    return (difference['relationship_identities_equal']
            and difference['contacts_mm'] is not None and len(difference['contacts_mm']) == 2
            and all(type(value) in (float,int) and math.isfinite(value) and 0 <= value <= .5
                    for value in small)
            and math.isfinite(difference['body_span_mm'])
            and 0 <= difference['body_span_mm'] <= 12.)
