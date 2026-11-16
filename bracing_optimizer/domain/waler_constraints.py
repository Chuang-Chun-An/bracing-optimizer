"""Shared Waler connection stations and joint clearance, without I/O."""

from __future__ import annotations

WALER_JOINT_CLEARANCE_MM = 300


def waler_connection_forbidden_points(
    station: int | float,
    before: int | float | None = None,
    after: int | float | None = None,
) -> tuple[int | float, ...]:
    """Preserve projection precision, offset precision and out-of-line points."""
    points = [station]
    if before is not None:
        points.append(station - before)
    if after is not None:
        points.append(station + after)
    return tuple(points)


def waler_joint_has_clearance(
    joint: int | float,
    forbidden_point: int | float,
    clearance: int | float = WALER_JOINT_CLEARANCE_MM,
) -> bool:
    return abs(joint - forbidden_point) >= clearance
