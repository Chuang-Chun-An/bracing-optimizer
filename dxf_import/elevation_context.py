"""Immutable elevation inputs for source preparation and pure geometry gates.

The context is a projection of Review-owned assignments. It neither fills
missing restored values nor owns assignments. A fresh import explicitly opts
into creation defaults; low-level geometry-only helpers can omit the context.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, Iterable, Mapping

from bracing_optimizer.domain.member_elevation import MemberElevation, same_member_elevation
from .member_elevations import ElevationRecord, elevation_identity
from .source_exclusion import canonical_source_identity, normalize_source_handles


def _member_handles(member: Any) -> tuple[str, ...]:
    raw = getattr(member, "source_handles", getattr(member, "handles", None))
    if raw is None:
        handle = getattr(member, "handle", "")
        raw = (handle,) if handle else ()
    return normalize_source_handles(tuple(raw))


@dataclass(frozen=True)
class ElevationContext:
    records: tuple[ElevationRecord, ...] = ()
    fresh: bool = False
    preserved_subjects: frozenset[str] = frozenset()
    source_bindings: tuple[tuple[str, str], ...] = ()
    session_values: tuple[tuple[tuple[str, str], int], ...] = ()
    unavailable_subjects: frozenset[str] = frozenset()
    prepare_unassigned_sources: bool = False
    # Exact new root values, scoped to one private initialization transaction.
    initial_source_values: tuple[tuple[str, int], ...] = ()

    def __post_init__(self) -> None:
        # Persistence orders assignments by key. Projection equality must not
        # turn that harmless ordering difference into a cache replacement.
        object.__setattr__(self, 'records', tuple(sorted(self.records, key=lambda record:record.identity)))
        object.__setattr__(self, 'source_bindings', tuple(sorted(self.source_bindings)))
        object.__setattr__(self, 'session_values', tuple(sorted(self.session_values)))
        object.__setattr__(self, 'initial_source_values', tuple(sorted(self.initial_source_values)))

    def validate_source_groups(self, groups: Mapping[str, str | None]) -> ElevationContext:
        """Reject moved roots before their elevation can affect recognition."""
        from dataclasses import replace
        records = []
        for record in self.records:
            expected = ({groups.get(handle) for handle in record.source_identity.removeprefix("waler:").split("|")}
                        if record.role == "waler" else
                        {"primary_support" if record.role in {"strut", "corner_brace"} else record.role})
            records.append(record if expected == {record.group} else replace(
                record, status="requires_review", reason="構件來源已移組或無法唯一對應，請重設高程。"))
        owners = {record.identity: record for record in records}
        unavailable = set(self.unavailable_subjects)
        for identity, owner in self.source_bindings:
            record = owners.get(owner)
            if record is not None and record.role == "waler" and identity.startswith("waler:"):
                if {groups.get(handle) for handle in identity.removeprefix("waler:").split("|")} != {record.group}:
                    unavailable.add(identity)
        return replace(self, records=tuple(records), unavailable_subjects=frozenset(unavailable))

    def identity(self, role: str, member: Any) -> str | None:
        """Use the same complete source key for candidates and formal members."""
        handles = _member_handles(member)
        if not handles:
            return None
        proxy = SimpleNamespace(
            source_handles=handles,
            selection_source=getattr(member, "selection_source", "auto"),
            repair_provenance=getattr(member, "repair_provenance", None),
            joist_assembly_key=getattr(member, "joist_assembly_key", ""),
            joist_axis_slot=getattr(member, "joist_axis_slot", None),
            split_subject=getattr(member, "split_subject", None),
            body_geometry_evidence=getattr(member, "body_geometry_evidence",
                                           getattr(member, "corner_brace_body_evidence", None)),
        )
        return elevation_identity(role, proxy)

    def with_bindings(self, bindings: Iterable[tuple[str, str]]) -> ElevationContext:
        """Project proven consolidation events; never infer from containment."""
        from dataclasses import replace
        owners = dict(self.source_bindings)
        owners.update(bindings)
        # A consolidation may grow A|B into A|B|C in this same pass.
        for subject in owners:
            owner, seen = owners[subject], {subject}
            while owner in owners:
                if owner in seen:
                    raise ValueError("高程來源綁定形成循環。")
                seen.add(owner)
                owner = owners[owner]
            owners[subject] = owner
        return replace(self, source_bindings=tuple(sorted(owners.items())))

    def reading(self, role: str, member: Any) -> MemberElevation:
        """Look up the single assignment owning this proven source evidence."""
        identity = self.identity(role, member)
        if identity in self.unavailable_subjects:
            return MemberElevation(None, True, "構件來源已移組或無法唯一對應，請重設高程。")
        if identity is None:
            value = dict(self.session_values).get((role, getattr(member, "id", "")))
            if value is not None:
                return MemberElevation(value, session_only=True)
            return MemberElevation(None, True, "來源身分尚未確認。")
        identity = dict(self.source_bindings).get(identity, identity)
        found = [record for record in self.records if record.identity == identity]
        if len(found) == 1:
            record = found[0]
            return MemberElevation(record.value_mm if record.status == "active" else None,
                                   record.status != "active", record.reason)
        if found:
            return MemberElevation(None, True, "高程來源身分不唯一。")
        initial = dict(self.initial_source_values)
        values = tuple(initial.get(canonical_source_identity(role, (handle,)))
                       for handle in _member_handles(member))
        if values and all(value is not None for value in values) and len(set(values)) == 1:
            return MemberElevation(values[0])
        return MemberElevation(0) if self.fresh else MemberElevation(None, True, "未設定中心高程。")

    def compatible(self, first_role: str, first: Any, second_role: str, second: Any) -> bool:
        if "column" in {first_role, second_role}:
            return True
        return same_member_elevation(self.reading(first_role, first), self.reading(second_role, second))

    def bound_owner_is_excluded(self, role: str, member: Any, excluded: frozenset[str]) -> bool:
        """A constituent stays evidence of its explicitly excluded canonical owner."""
        owner = dict(self.source_bindings).get(self.identity(role, member))
        record = next((record for record in self.records if record.identity == owner), None)
        return record is not None and record.source_identity in excluded

    def source_identity(self, role: str, member: Any) -> str:
        return canonical_source_identity(role, _member_handles(member))

    def assembly_owner(self, role: str, handles: Iterable[str]) -> str | None:
        """An explicit saved full-handle set may be reassembled from its parts.

        This authorizes assembling that exact source only, not assigning the
        saved elevation to every constituent as an independent member.
        """
        source = set(normalize_source_handles(tuple(handles)))
        owners = {record.source_identity for record in self.records
                  if record.role == role and source
                  and source <= set(record.source_identity.removeprefix(role + ":").split("|"))}
        return next(iter(owners)) if len(owners) == 1 else None

    def can_consolidate(self, role: str, first: Any, second: Any) -> bool:
        owners = dict(self.source_bindings)
        first_key, second_key = self.identity(role, first), self.identity(role, second)
        owner = owners.get(first_key)
        if (owner is not None and owner == owners.get(second_key)
                and any(record.identity == owner for record in self.records)):
            return True  # Evidence of one proven existing subject, not two members.
        left, right = self.source_identity(role, first), self.source_identity(role, second)
        records = {record.identity: record for record in self.records}
        left_owner, right_owner = owners.get(first_key, first_key), owners.get(second_key, second_key)
        left = records[left_owner].source_identity if left_owner in records else left
        right = records[right_owner].source_identity if right_owner in records else right
        if left != right and left in self.preserved_subjects and right in self.preserved_subjects:
            return False
        return self.compatible(role, first, role, second)

    def _beam_reassembly_owners(self, members: Iterable[Any]) -> dict[str, str]:
        """Prove complete saved Beam groups for this dedup pass only.

        Returned owners permit intermediate consolidation evidence, not an
        elevation assignment to a partial member. Current geometry must still
        pass the caller's original duplicate predicates at every merge.
        """
        if not self.prepare_unassigned_sources:
            return {}
        bindings = dict(self.source_bindings)
        if len(bindings) != len(self.source_bindings):
            return {}
        sources = tuple((self.identity('beam', member), _member_handles(member), member)
                        for member in members)
        result: dict[str, str] = {}
        for record in self.records:
            owner = record.identity
            if (record.role != 'beam' or record.group != 'beam'
                    or owner != record.source_identity or not owner.startswith('beam:')
                    or record.status != 'active' or type(record.value_mm) is not int
                    or sum(r.identity == owner for r in self.records) != 1):
                continue
            handles = set(owner.removeprefix('beam:').split('|'))
            parts = tuple((key, roots, member) for key, roots, member in sources
                          if bindings.get(key) == owner)
            if (len(parts) < 3 or len({key for key, _, _ in parts}) != len(parts)
                    or set().union(*(set(roots) for _, roots, _ in parts)) != handles
                    or any(not roots or key != canonical_source_identity('beam', roots)
                           or getattr(member, 'selection_source', 'auto') != 'auto'
                           or getattr(member, 'repair_provenance', None) is not None
                           for key, roots, member in parts)):
                continue
            keys = {key for key, _, _ in parts}
            # An unaccounted candidate, independent record, protected source or
            # unavailable intermediate cannot borrow this complete owner.
            if (any(set(roots) & handles and key not in keys for key, roots, _ in sources)
                    or any(r.role == 'beam' and r.identity != owner and handles.intersection(
                        r.source_identity.removeprefix('beam:').split('|')) for r in self.records)
                    or any(key.startswith('beam:') and key != owner and handles.intersection(
                        key.removeprefix('beam:').split('|')) for key in self.preserved_subjects)
                    or any(key.startswith('beam:') and handles.intersection(
                        key.removeprefix('beam:').split('|')) for key in self.unavailable_subjects)):
                continue
            result.update((key, owner) for key in keys)
        return result

    def can_deduplicate(self, role: str, first: Any, second: Any) -> bool:
        """Accept proven duplicate geometry without inventing an elevation.

        Only source preparation opts in. The caller must have checked the
        existing geometry equivalence rules. Unassigned drawing evidence can
        form its first subject, or reassemble that exact saved subject; it
        cannot absorb any independently established or unavailable source.
        Engineering connections continue to use ``compatible``.
        """
        if self.can_consolidate(role, first, second):
            return True
        if not self.prepare_unassigned_sources:
            return False
        keys = (self.identity(role, first), self.identity(role, second))
        if any(key is None or key in self.unavailable_subjects for key in keys):
            return False
        handles = set(_member_handles(first)) | set(_member_handles(second))
        # Any elevation fact (including a recovery-only fact) keeps the
        # ordinary elevation gate authoritative. Missing is never equal zero.
        if any(record.role == role and handles.intersection(
                record.source_identity.removeprefix(role + ":").split("|"))
               for record in self.records):
            return False
        owner = canonical_source_identity(role, tuple(handles))
        for established in self.preserved_subjects:
            if not established.startswith(role + ":") or established == owner:
                continue
            if handles.intersection(established.removeprefix(role + ":").split("|")):
                return False
        return True
