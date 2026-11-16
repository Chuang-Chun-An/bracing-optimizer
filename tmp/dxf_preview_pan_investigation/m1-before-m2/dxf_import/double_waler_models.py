"""Source-backed double-Waler membership, separate from Project group truth."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import math
from typing import Any, Mapping, Sequence
from uuid import NAMESPACE_URL, uuid5

from .geometry import Point
from .waler_identity import WalerSubjectKey


Segment = tuple[Point, Point]


@dataclass(frozen=True)
class DoubleWalerMember:
    """Immutable recognition evidence; never a station frame or manual split."""

    assembly_key: str
    parent_handles: tuple[str, ...]
    slot: int
    source_axis: Segment
    outer_faces: tuple[Segment, Segment]
    usage: str

    def __post_init__(self) -> None:
        if (not isinstance(self.assembly_key, str) or len(self.assembly_key) != 64
                or any(c not in "0123456789abcdef" for c in self.assembly_key)):
            raise ValueError("Invalid double-Waler source assembly key")
        if (not isinstance(self.parent_handles, tuple) or not self.parent_handles
                or any(not isinstance(h, str) or not h or h != h.strip().upper() for h in self.parent_handles)
                or tuple(sorted(set(self.parent_handles))) != self.parent_handles):
            raise ValueError("Double-Waler membership requires normalized real source handles")
        if type(self.slot) is not int or self.slot not in (0, 1):
            raise ValueError("A double Waler requires exactly two component slots")
        if self.usage not in {"waler", "waler_secondary"}:
            raise ValueError("Invalid double-Waler source usage")
        if not isinstance(self.outer_faces, tuple) or len(self.outer_faces) != 2:
            raise ValueError("A double-Waler child requires its two own outer faces")
        for line in (self.source_axis, *self.outer_faces):
            if (not isinstance(line, tuple) or len(line) != 2
                    or any(not isinstance(point, tuple) or len(point) != 2 for point in line)
                    or not all(type(value) in (int, float) and math.isfinite(value) for point in line for value in point)
                    or math.dist(*line) <= 0):
                raise ValueError("Double-Waler evidence requires finite nonzero source lines")

    @classmethod
    def from_dict(cls, value: Mapping[str, Any]) -> DoubleWalerMember:
        expected = {"assembly_key", "parent_handles", "slot", "source_axis", "outer_faces", "usage"}
        if not isinstance(value, Mapping) or set(value) != expected:
            raise ValueError("Invalid double-Waler source component fields")
        try:
            if not isinstance(value["parent_handles"], (list, tuple)):
                raise ValueError("Invalid double-Waler parent handles")
            return cls(value["assembly_key"], tuple(value["parent_handles"]), value["slot"],
                tuple(tuple(point) for point in value["source_axis"]),
                tuple(tuple(tuple(point) for point in line) for line in value["outer_faces"]), value["usage"])
        except (TypeError, KeyError) as exc:
            raise ValueError("Invalid double-Waler source component") from exc

    @property
    def subject(self) -> WalerSubjectKey:
        # Reuse the existing opaque engineering-child key encoding. This does
        # not create a WalerSplitOperation or synthetic DXF handle.
        root = "waler:" + "|".join(self.parent_handles)
        node = uuid5(NAMESPACE_URL, f"double-waler-v1:{self.assembly_key}:{self.slot}")
        return WalerSubjectKey(root, str(node))


@dataclass(frozen=True)
class DoubleWalerState:
    """Known source evidence and explicit unpair intent, not validity verdicts."""

    members: tuple[DoubleWalerMember, ...] = ()
    suppressed_assemblies: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        groups: dict[str, list[DoubleWalerMember]] = {}
        for member in self.members:
            if not isinstance(member, DoubleWalerMember):
                raise ValueError("Invalid saved double-Waler member")
            groups.setdefault(member.assembly_key, []).append(member)
        parents = []
        for members in groups.values():
            if (len(members) != 2 or {member.slot for member in members} != {0, 1}
                    or len({(member.parent_handles, member.usage) for member in members}) != 1):
                raise ValueError("A saved double-Waler assembly requires exactly two source components")
            parents.append((members[0].parent_handles, members[0].usage))
        if len(set(parents)) != len(parents):
            raise ValueError("One source cannot own conflicting double-Waler assemblies")
        if (any(not isinstance(key, str) for key in self.suppressed_assemblies)
                or len(set(self.suppressed_assemblies)) != len(self.suppressed_assemblies)
                or not set(self.suppressed_assemblies) <= set(groups)):
            raise ValueError("An unpair decision must reference a known double-Waler source")
        object.__setattr__(self, "members", tuple(sorted(self.members, key=lambda member: (member.assembly_key, member.slot))))
        object.__setattr__(self, "suppressed_assemblies", tuple(sorted(self.suppressed_assemblies)))

    def with_members(self, current: Sequence[DoubleWalerMember]) -> DoubleWalerState:
        replacing = {(member.parent_handles, member.usage) for member in current}
        retained = tuple(member for member in self.members
                         if (member.parent_handles, member.usage) not in replacing)
        members = (*retained, *current)
        known = {member.assembly_key for member in members}
        return DoubleWalerState(tuple(members), tuple(key for key in self.suppressed_assemblies if key in known))

    def to_dict(self) -> dict[str, Any]:
        return {"version": 1, "members": [asdict(member) for member in self.members],
                "suppressed_assemblies": list(self.suppressed_assemblies)}

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any] | None) -> DoubleWalerState:
        if raw is None:
            return cls()
        if (not isinstance(raw, Mapping) or set(raw) != {"version", "members", "suppressed_assemblies"}
                or type(raw["version"]) is not int or raw["version"] != 1
                or not isinstance(raw["members"], list) or not isinstance(raw["suppressed_assemblies"], list)):
            raise ValueError("Invalid double_waler_state v1")
        members = []
        for value in raw["members"]:
            members.append(DoubleWalerMember.from_dict(value))
        return cls(tuple(members), tuple(raw["suppressed_assemblies"]))
