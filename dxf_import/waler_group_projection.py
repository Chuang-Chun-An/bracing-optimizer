"""Snapshot group names, derived from source intentions without granting authority."""
from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Mapping, Sequence

from .project_row_context import project_row_context
from .waler_pair_models import WalerPairDefinition

if TYPE_CHECKING:
    from .models import DXFImportResult


@dataclass(frozen=True)
class WalerGroup:
    pair: WalerPairDefinition
    origin: str
    member_ids: tuple[str, str]
    project_ids: tuple[str, str]
    group_id: str


@dataclass(frozen=True)
class WalerGroupProjection:
    groups: tuple[WalerGroup, ...] = ()

    def group_for(self, member_id: str) -> str:
        return next((group.group_id for group in self.groups if member_id in group.member_ids), "")


def project_waler_groups(
    result: DXFImportResult,
    existing_rows: Mapping[str, Sequence[Mapping[str, Any]]] | None = None,
) -> WalerGroupProjection:
    """Share formal naming context; presence of a group says nothing about validity.

    Bind sources only. Do not assess engineering, refresh contacts, or allocate
    pair-derived permissions just to display a group. Workflow owns intentions;
    the result carries their immutable input snapshot, never durable G numbers.
    """
    from .waler_pair_projection import bind_waler_pair_sources
    context = project_row_context(result, existing_rows)
    mapping = {member.id: name for member, name in zip(result.walers, context.waler_ids)}
    projection = bind_waler_pair_sources(result, result.waler_pair_settings,
                                         requires_review=result.waler_pairs_requires_review)
    used = set(context.reserved_waler_groups)
    groups = []
    number = 1
    for outcome in sorted(projection.resolutions, key=lambda item: item.pair.identity):
        if not outcome.can_project_group:
            continue
        # The binder requires two unique members; never emit half a group.
        first, second = outcome.member_ids
        if first is None or second is None or first not in mapping or second not in mapping:
            continue
        while f"G{number}" in used:
            number += 1
        group = f"G{number}"
        used.add(group)
        number += 1
        groups.append(WalerGroup(outcome.pair, outcome.origin, (first, second),
                                 (mapping[first], mapping[second]), group))
    return WalerGroupProjection(tuple(groups))
