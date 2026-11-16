"""Read-only elevation projections for DXF Preview, independent of engineering gates."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Literal, Mapping

from bracing_optimizer.domain.member_elevation import (
    MemberElevation, format_elevation_m, validate_elevation_mm,
)

from .source_exclusion import normalize_source_handles


ROLE_COLLECTIONS = {
    "waler": "walers", "strut": "struts", "brace": "braces",
    "corner_brace": "corner_braces", "beam": "beams",
}
REFERENCE_ROLES = frozenset({"column", "continuous_wall", "auxiliary"})


@dataclass(frozen=True)
class ElevationFilter:
    mode: Literal["all", "unset", "exact"] = "all"
    value_mm: int | None = None

    def __post_init__(self) -> None:
        if self.mode not in {"all", "unset", "exact"}:
            raise ValueError("不支援的高程顯示模式。")
        if self.mode == "exact":
            validate_elevation_mm(self.value_mm)
        elif self.value_mm is not None:
            raise ValueError("只有指定高程模式可提供數值。")

    @property
    def label(self) -> str:
        if self.mode == "all":
            return "全部"
        if self.mode == "unset":
            return "未設定"
        return f"{format_elevation_m(self.value_mm)} m"

    def matches(self, value_mm: int | None) -> bool:
        if self.mode == "all":
            return True
        if self.mode == "unset":
            return value_mm is None
        return value_mm == self.value_mm


@dataclass(frozen=True)
class ElevationProjection:
    """Disposable display data; never an assignment or source-binding owner."""

    members: Mapping[tuple[str, str], int | None]
    sources: Mapping[tuple[str, str], tuple[int | None, ...]]
    values_mm: tuple[int, ...]

    @property
    def signature(self) -> tuple:
        return (tuple(sorted(self.members.items())), tuple(sorted(self.sources.items())))

    def options(self, current: ElevationFilter) -> tuple[ElevationFilter, ...]:
        values = set(self.values_mm)
        if current.mode == "exact":
            values.add(current.value_mm)
        return (ElevationFilter(), ElevationFilter("unset"), *(
            ElevationFilter("exact", value) for value in sorted(values)
        ))

    def member_matches(self, role: str, identifier: str, choice: ElevationFilter) -> bool:
        return role in REFERENCE_ROLES or choice.matches(self.members.get((role, identifier)))

    def source_matches(self, role: str, handle: str, choice: ElevationFilter) -> bool:
        if role in REFERENCE_ROLES or choice.mode == "all":
            return True
        normalized = normalize_source_handles((handle,))
        values = self.sources.get((role, normalized[0]), (None,)) if normalized else (None,)
        return any(choice.matches(value) for value in values)


def build_elevation_projection(
    result: Any,
    readings: Mapping[tuple[str, str], MemberElevation],
) -> ElevationProjection:
    """Consume only current provenance and already-resolved Workflow readings."""

    members: dict[tuple[str, str], int | None] = {}
    fallback: dict[tuple[str, str], set[int | None]] = {}
    catalogue: dict[tuple[str, str], set[int | None]] = {}
    values: set[int] = set()
    excluded = {
        (source.role, handle)
        for source in getattr(result, "excluded_sources", ())
        for handle in normalize_source_handles(source.source_handles)
    }

    def register(role: str, member: Any, target: dict, *, formal: bool) -> None:
        handles = normalize_source_handles(member.source_handles)
        if any((role, handle) in excluded for handle in handles):
            return
        reading = readings.get((role, member.id))
        value = reading.value_mm if reading is not None and reading.is_set else None
        if formal:
            members[(role, member.id)] = value
        if value is not None:
            values.add(value)
        for handle in handles:
            target.setdefault((role, handle), set()).add(value)

    for role, collection in ROLE_COLLECTIONS.items():
        for member in getattr(result, collection, ()):
            register(role, member, fallback, formal=True)
    for role, member in getattr(result, "source_member_catalogue", ()):
        # When the catalogue identity is already a current formal subject,
        # Workflow exposes only that formal reading (not a second source ID).
        # Only independently addressable source readings override the fallback.
        if role in ROLE_COLLECTIONS and (role, member.id) in readings:
            register(role, member, catalogue, formal=False)
    # A qualified source's invalid reading must not borrow a broader owner's value.
    source_values = fallback | catalogue
    sources = {
        key: tuple(sorted(items, key=lambda value: (value is not None, value or 0)))
        for key, items in source_values.items()
    }
    return ElevationProjection(
        MappingProxyType(members), MappingProxyType(sources), tuple(sorted(values)),
    )
