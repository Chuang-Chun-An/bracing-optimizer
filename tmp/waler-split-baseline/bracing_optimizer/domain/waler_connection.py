"""Finite Waler connection projection shared by Main validation and inputs."""

from __future__ import annotations

import math


MAIN_WALER_CONNECTION_TOLERANCE_MM = 50.0


def waler_connection_station(
    start: tuple[float, float],
    end: tuple[float, float],
    point: tuple[float, float],
    *,
    tolerance_mm: float = MAIN_WALER_CONNECTION_TOLERANCE_MM,
) -> int | None:
    """Project an accepted point onto the finite axis without moving inputs."""
    if not all(math.isfinite(value) for value in (*start, *end, *point)):
        return None
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = math.hypot(dx, dy)
    if length <= 0 or not math.isfinite(length):
        return None
    ux, uy = dx / length, dy / length
    station = min(max((point[0] - start[0]) * ux + (point[1] - start[1]) * uy, 0.0), length)
    nearest = start[0] + station * ux, start[1] + station * uy
    if math.hypot(point[0] - nearest[0], point[1] - nearest[1]) > tolerance_mm:
        return None
    return int(round(station))
