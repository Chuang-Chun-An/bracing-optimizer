"""Original-source proof for recovery identity, never elevation eligibility."""
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Any, Mapping, Sequence


def _value(value: Any, name: str, default: Any = None) -> Any:
    return value.get(name, default) if isinstance(value, Mapping) else getattr(value, name, default)


@dataclass(frozen=True)
class _SourcePart:
    points: tuple[tuple[float, float], ...]
    closed: bool
    entity_type: str


def _parts(source: Any, role: str, handles: tuple[str, ...], layer: str) -> dict[str, list[_SourcePart]] | None:
    values = _value(source, 'source_geometry', ())
    if not isinstance(values, (list, tuple)):
        return None
    result: dict[str, list[_SourcePart]] = {handle: [] for handle in handles}
    for item in values:
        handle = str(_value(item, 'source_handle', '')).strip().upper()
        if _value(item, 'role') != role or handle not in result:
            continue
        points = _value(item, 'points')
        closed = _value(item, 'closed')
        entity_type = _value(item, 'source_entity_type')
        if (type(closed) is not bool or not isinstance(entity_type, str) or not entity_type
                or _value(item, 'source_layer') != layer
                or not isinstance(points, (list, tuple)) or len(points) < 2):
            return None
        parsed = []
        for point in points:
            if (not isinstance(point, (list, tuple)) or len(point) != 2
                    or any(type(coordinate) not in (int, float) or not math.isfinite(coordinate) for coordinate in point)):
                return None
            parsed.append((float(point[0]), float(point[1])))
        result[handle].append(_SourcePart(tuple(parsed), closed, entity_type))
    return result if all(result.values()) else None


def _part_error(first: _SourcePart, second: _SourcePart) -> float:
    if (first.closed != second.closed or first.entity_type != second.entity_type
            or len(first.points) != len(second.points)):
        return math.inf
    errors = []
    for points in (second.points, tuple(reversed(second.points))):
        for offset in range(len(points) if second.closed else 1):
            errors.append(max(math.dist(point, points[(index + offset) % len(points)])
                              for index, point in enumerate(first.points)))
    return min(errors)


def _complete_error(first: Sequence[_SourcePart], second: Sequence[_SourcePart], tolerance: float) -> float | None:
    if len(first) != len(second):
        return None
    edges = [[(_part_error(left, right), index) for index, right in enumerate(second)] for left in first]
    choices = [sorted((error, index) for error, index in row if error <= tolerance) for row in edges]
    if not all(choices):
        return None
    owners: dict[int, int] = {}

    def assign(left: int, seen: set[int]) -> bool:
        for _, right in choices[left]:
            if right in seen:
                continue
            seen.add(right)
            if right not in owners or assign(owners[right], seen):
                owners[right] = left
                return True
        return False

    if not all(assign(left, set()) for left in range(len(first))):
        return None
    return max(edges[left][right][0] for right, left in owners.items())


def source_geometry_error_mm(role: str, handles: tuple[str, ...], layer: str,
                             saved_state: Mapping[str, Any], candidate_result: Any,
                             geometry_tolerance_mm: float) -> float | None:
    """Prove complete same-root geometry without granting engineering effects.

    The caller must already require equal complete normalized handle sets and
    source layers. Missing legacy evidence only disables this fallback.
    """
    if not handles:
        return None
    saved_roles = saved_state.get('layer_classification')
    candidate_roles = _value(candidate_result, 'layer_classification')
    if not isinstance(saved_roles, Mapping) or not isinstance(candidate_roles, Mapping):
        return None
    usage = saved_roles.get(layer)
    allowed = {'waler', 'waler_secondary'} if role == 'waler' else {role}
    if usage not in allowed or candidate_roles.get(layer) != usage:
        return None
    saved = _parts(saved_state, role, handles, layer)
    candidate = _parts(candidate_result, role, handles, layer)
    if saved is None or candidate is None:
        return None
    errors = [_complete_error(saved[handle], candidate[handle], geometry_tolerance_mm) for handle in handles]
    return None if any(error is None for error in errors) else max(errors)
