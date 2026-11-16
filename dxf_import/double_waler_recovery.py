"""Conservative one-to-one source assembly and child matching for recovery."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from itertools import permutations

from .double_waler_models import DoubleWalerMember, DoubleWalerState
from .review_recovery import _line_error_mm


@dataclass(frozen=True)
class DoubleWalerRecoveryMatch:
    assemblies: tuple[tuple[str, str], ...] = ()
    members: tuple[tuple[DoubleWalerMember, DoubleWalerMember], ...] = ()
    unmatched: tuple[str, ...] = ()

    def recovered_state(self, saved: DoubleWalerState, current: DoubleWalerState) -> DoubleWalerState:
        mapping = dict(self.assemblies)
        suppressions = set(current.suppressed_assemblies)
        suppressions.update(mapping[assembly] for assembly in saved.suppressed_assemblies if assembly in mapping)
        return replace(current, suppressed_assemblies=tuple(sorted(suppressions)))


def match_double_waler_sources(saved: DoubleWalerState, current: DoubleWalerState, *,
                               geometry_tolerance_mm: float, ambiguity_tolerance_mm: float) -> DoubleWalerRecoveryMatch:
    old_groups, new_groups = defaultdict(list), defaultdict(list)
    for member in saved.members:
        old_groups[member.assembly_key].append(member)
    for member in current.members:
        new_groups[member.assembly_key].append(member)
    choices = {}
    for old_key, old in old_groups.items():
        qualified = []
        for new_key, new in new_groups.items():
            if old[0].usage != new[0].usage:
                continue
            assignments = []
            for ordered in permutations(new):
                errors = []
                for first, second in zip(old, ordered):
                    face_error = min(max(_line_error_mm(a, b) for a, b in zip(first.outer_faces, faces))
                                     for faces in permutations(second.outer_faces))
                    errors.append(max(_line_error_mm(first.source_axis, second.source_axis), face_error))
                assignments.append((max(errors), tuple(zip(old, ordered))))
            assignments.sort(key=lambda item: item[0])
            error, pairs = assignments[0]
            if error > geometry_tolerance_mm:
                continue
            if len(assignments) > 1 and assignments[1][0] - error <= ambiguity_tolerance_mm:
                continue
            priority = 0 if old[0].parent_handles == new[0].parent_handles else 1
            qualified.append((priority, error, new_key, pairs))
        qualified.sort(key=lambda item: (item[0], item[1]))
        if not qualified:
            continue
        best = qualified[0]
        if sum(item[0] == best[0] and abs(item[1] - best[1]) <= ambiguity_tolerance_mm for item in qualified) == 1:
            choices[old_key] = best
    counts = Counter(value[2] for value in choices.values())
    choices = {key: value for key, value in choices.items() if counts[value[2]] == 1}
    return DoubleWalerRecoveryMatch(
        tuple((key, value[2]) for key, value in sorted(choices.items())),
        tuple(pair for _, value in sorted(choices.items()) for pair in value[3]),
        tuple(sorted(set(old_groups) - set(choices))),
    )
