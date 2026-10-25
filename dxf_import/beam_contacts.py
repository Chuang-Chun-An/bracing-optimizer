"""Pure finite-contact geometry shared by Beam and BIM Joist recognition."""

from __future__ import annotations

from .geometry import Point
from bracing_optimizer.domain.auxiliary_constraints import (
    DEFAULT_AUXILIARY_GEOMETRY_POLICY,
    finite_perpendicular_contact as _finite_perpendicular_contact,
)


BEAM_MEMBER_PERPENDICULAR_TOLERANCE_DEG = DEFAULT_AUXILIARY_GEOMETRY_POLICY.perpendicular_tolerance_deg


def finite_perpendicular_contact(
    subject_segment: tuple[Point, Point],
    member_segment: tuple[Point, Point],
    *,
    angle_tolerance_deg: float = BEAM_MEMBER_PERPENDICULAR_TOLERANCE_DEG,
) -> tuple[Point, float] | None:
    """Return a real finite intersection and station on ``member_segment``.

    Shared finite endpoints are valid intersections.  Infinite-line
    projections, nearest points, and finite gaps are deliberately excluded.
    """

    return _finite_perpendicular_contact(subject_segment, member_segment, angle_tolerance_deg=angle_tolerance_deg)


__all__ = [
    "BEAM_MEMBER_PERPENDICULAR_TOLERANCE_DEG",
    "finite_perpendicular_contact",
]
