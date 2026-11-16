"""Read-only existing-source evidence for automatic block LINE suppression.

Only presence and source references are inspected.  Assignment values, status,
geometry, materials and confirmation validity never grant suppression rights.
"""

from __future__ import annotations

from dataclasses import dataclass
import json
from typing import Any, Iterable, Mapping, Sequence

from .source_exclusion import normalize_source_handles


@dataclass(frozen=True)
class SourceProtection:
    handles: frozenset[str] = frozenset()
    unresolved: bool = False
    source_identities: frozenset[str] = frozenset()

    def protects(self, handles: Iterable[str]) -> bool:
        # An unsafe reference disables only the new destructive classification;
        # the existing validation/replay path still owns its original verdict.
        return self.unresolved or bool(self.handles.intersection(normalize_source_handles(tuple(handles))))

    def union(self, other: SourceProtection) -> SourceProtection:
        return SourceProtection(self.handles | other.handles, self.unresolved or other.unresolved,
                                self.source_identities | other.source_identities)


def project_source_protection(
    *, identities: Iterable[str] = (), handle_sets: Iterable[Sequence[str]] = (),
    saved_state: Mapping[str, Any] | None = None,
) -> SourceProtection:
    """Project known member/decision fields, never raw preview/debug geometry."""
    handles: set[str] = set()
    sources: set[str] = set()
    unresolved = False

    def add_handles(raw: Any) -> tuple[str, ...]:
        nonlocal unresolved
        if (not isinstance(raw, (str, bytes, list, tuple))
                or (isinstance(raw, (list, tuple))
                    and any(not isinstance(value, str) or not value.strip() for value in raw))):
            unresolved = True
        normalized = normalize_source_handles(raw)
        if not normalized:
            unresolved = True
        handles.update(normalized)
        return normalized

    def add_source(role: Any, raw: Any) -> None:
        normalized = add_handles(raw)
        if normalized and isinstance(role, str) and role in {"waler", "strut", "brace", "beam", "corner_brace"}:
            sources.add(str(role) + ":" + "|".join(normalized))

    def add_identity(raw: Any) -> None:
        nonlocal unresolved
        if not isinstance(raw, str):
            unresolved = True
            return
        if raw.startswith("["):
            try:
                key = json.loads(raw)
                if isinstance(key, list) and key:
                    if isinstance(key[0], str) and ":" in key[0]:
                        add_identity(key[0])
                        return
                    if len(key) > 1 and isinstance(key[1], Mapping):
                        add_source(key[0], key[1].get("source_handles"))
                        return
            except (ValueError, TypeError):
                pass
            unresolved = True
            return
        role, separator, source = raw.partition(":")
        if separator and role in {"waler", "strut", "brace", "beam", "corner_brace", "column"}:
            parts = source.split("|")
            if any(not part.strip() for part in parts):
                unresolved = True
            add_source(role, parts)
        else:
            unresolved = True

    def rows(raw: Any) -> Sequence[Any]:
        nonlocal unresolved
        if not isinstance(raw, (list, tuple)):
            unresolved = True
            return ()
        return raw

    for identity in identities:
        add_identity(identity)
    for source in handle_sets:
        add_handles(source)
    state = saved_state or {}
    if "waler_splits" in state:
        from .waler_split_state import WalerSplitState
        splits = WalerSplitState.from_dict(state["waler_splits"])
        for root in splits.roots:
            add_identity(root.root_source_key)
    converted = state.get("converted", {})
    if isinstance(converted, Mapping):
        for collection, role in (("walers", "waler"), ("struts", "strut"), ("braces", "brace"),
                                 ("columns", "column"), ("beams", "beam"), ("corner_braces", "corner_brace")):
            for member in rows(converted.get(collection, ())):
                add_source(role, member.get("source_handles") if isinstance(member, Mapping) else None)
    else:
        unresolved = True
    for field in ("manual_overrides", "excluded_sources"):
        for decision in rows(state.get(field, ())):
            if isinstance(decision, Mapping):
                add_source(decision.get("role"), decision.get("source_handles"))
            else:
                add_handles(None)
    confirmations = state.get("review_confirmations", {})
    if isinstance(confirmations, Mapping):
        for identity in confirmations:
            add_identity(identity)
    else:
        unresolved = True
    independent = state.get("elevation_independent_subjects", {})
    if isinstance(independent, Mapping):
        for identity in rows(independent.get("subjects", ())):
            add_identity(identity)
    else:
        unresolved = True
    elevations = state.get("center_elevations", {})
    if isinstance(elevations, Mapping):
        for record in rows(elevations.get("assignments", ())):
            add_identity(record.get("source_identity") if isinstance(record, Mapping) else None)
        bindings = elevations.get("source_bindings", {})
        if isinstance(bindings, Mapping):
            for binding in rows(bindings.get("owners", ())):
                if isinstance(binding, Mapping):
                    add_identity(binding.get("identity"))
                    add_identity(binding.get("owner_identity"))
                else:
                    unresolved = True
        else:
            unresolved = True
    else:
        unresolved = True
    return SourceProtection(frozenset(handles), unresolved, frozenset(sources))
