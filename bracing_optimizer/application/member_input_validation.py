"""Own-member numeric predicates shared by editing and project validation."""
from __future__ import annotations

import math
from collections.abc import Mapping

COORDINATES = ("StartX", "StartY", "EndX", "EndY")


def line_length(start_x: float, start_y: float, end_x: float, end_y: float) -> float:
    return math.hypot(end_x - start_x, end_y - start_y)


def known_member_length(row: Mapping) -> float | None:
    try:
        coordinates = tuple(float(row[field]) for field in COORDINATES)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    if not all(math.isfinite(value) for value in coordinates):
        return None
    return line_length(*coordinates)


def position_within_member(position: float, length: float | None) -> bool:
    return position >= 0 and (length is None or position <= length)
