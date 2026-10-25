"""Pure source-bound design assignment and eligibility for Live DXF Review."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Mapping, Sequence

from bracing_optimizer.domain.support_design import SupportDesignSettings, settings_from_data
from .models import DXFImportResult, ReviewItem
from .review_confirmation import review_confirmation_identity, review_item_can_be_confirmed
from .source_exclusion import canonical_source_identity


@dataclass(frozen=True)
class ReviewDesignState:
    settings: SupportDesignSettings = SupportDesignSettings()
    assignments: tuple[tuple[str, str], ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.settings, SupportDesignSettings) or not isinstance(self.assignments, tuple):
            raise ValueError("Review 設計設定必須使用不可變 state。")
        if any(not isinstance(pair, tuple) or len(pair) != 2 for pair in self.assignments):
            raise ValueError("Review 設計分區指派必須是不可變的來源／分區配對。")
        keys = set()
        zone_ids = {zone.id for zone in self.settings.zones}
        for key, zone_id in self.assignments:
            if (not isinstance(key, str) or not key.startswith("strut:") or not key[6:]
                    or key in keys or not isinstance(zone_id, str) or zone_id not in zone_ids):
                raise ValueError("Review 設計分區來源或引用不一致。")
            keys.add(key)

    def to_data(self) -> dict:
        return {**self.settings.to_data(), "assignments": dict(self.assignments)}


def review_design_from_data(value) -> ReviewDesignState:
    if not isinstance(value, Mapping) or set(value) != {"format_version", "forms", "zones", "assignments"}:
        raise ValueError("Review support_design_settings 格式錯誤。")
    assignments = value["assignments"]
    if not isinstance(assignments, Mapping):
        raise ValueError("Review 設計分區 assignments 必須是物件。")
    settings = settings_from_data({key: value[key] for key in ("format_version", "forms", "zones")})
    return ReviewDesignState(settings, tuple(sorted(assignments.items())))


def rebind_review_design(state: ReviewDesignState, source_mapping: Mapping[str, str]) -> ReviewDesignState:
    """Consume only the existing recovery planner's proven source matches."""
    proposed = {source: source_mapping.get(source) for source, _ in state.assignments}
    counts = Counter(value for value in proposed.values() if value)
    assignments = []
    for source, zone_id in state.assignments:
        target = proposed[source]
        if not target or counts[target] != 1:
            target = source if source.startswith("strut:pending:") else "strut:pending:" + source[6:]
        assignments.append((target, zone_id))
    return ReviewDesignState(state.settings, tuple(sorted(assignments)))


@dataclass(frozen=True)
class ReviewDesignEntry:
    key: str
    member_id: str
    source_width: float | None
    eligible: bool
    reason: str = ""
    zone_id: str | None = None


def design_entries(
    result: DXFImportResult | None, review_items: Sequence[ReviewItem], state: ReviewDesignState,
) -> tuple[ReviewDesignEntry, ...]:
    assignments = dict(state.assignments)
    if result is None:
        return tuple(ReviewDesignEntry(key, "", None, False, "來源尚未恢復或失效，待處理", zone_id)
                     for key, zone_id in state.assignments)
    identities = [canonical_source_identity("strut", member.source_handles) if member.source_handles else ""
                  for member in result.struts]
    counts = Counter(identities)
    member_counts = Counter(member.id for member in result.struts)
    entries = []
    seen = set()
    for member, key in zip(result.struts, identities):
        if not key or counts[key] != 1:
            continue
        items = [item for item in review_items if item.role == "strut" and item.member_id == member.id
                 and review_confirmation_identity(item) == key]
        eligible = (member_counts[member.id] == 1 and len(items) == 1 and review_item_can_be_confirmed(items[0])
                    and not any(str(problem.severity).lower() in {"error", "critical"} for problem in items[0].problems))
        entries.append(ReviewDesignEntry(key, member.id, member.source_width, eligible,
                                        "" if eligible else "辨識未完成或本支撐存在阻擋問題", assignments.get(key)))
        seen.add(key)
    for key, zone_id in state.assignments:
        if key not in seen:
            entries.append(ReviewDesignEntry(key, "", None, False, "來源失效或無法唯一對應，待處理", zone_id))
    return tuple(entries)


def stage_review_design(
    before: ReviewDesignState, settings: SupportDesignSettings, assignments: Mapping[str, str],
    entries: Sequence[ReviewDesignEntry],
) -> ReviewDesignState:
    state = ReviewDesignState(settings, tuple(sorted(assignments.items())))
    previous = dict(before.assignments)
    eligible = {entry.key for entry in entries if entry.eligible}
    for key, zone_id in state.assignments:
        if previous.get(key) != zone_id and key not in eligible:
            raise ValueError("只有正式辨識且無阻擋錯誤的支撐能加入分區。")
    return state
