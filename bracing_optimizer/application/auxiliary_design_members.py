"""Minimal durable settings identities bound to existing auxiliary source facts."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any, Literal

from .engineering_constraints import EngineeringConstraintSources
from bracing_optimizer.domain.support_design import _fields, _text


@dataclass(frozen=True)
class AuxiliaryDesignMember:
    id: str
    role: Literal["beam", "corner_brace"]
    display_id: str
    source_key: str

    def __post_init__(self) -> None:
        if self.role not in ("beam", "corner_brace"):
            raise ValueError("輔助清冊只接受托梁與角撐。")
        for field in ("id", "display_id", "source_key"):
            object.__setattr__(self, field, _text(getattr(self, field), f"輔助構件.{field}"))


@dataclass(frozen=True)
class AuxiliaryDesignMembers:
    members: tuple[AuxiliaryDesignMember, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.members, tuple) or any(not isinstance(item, AuxiliaryDesignMember) for item in self.members):
            raise ValueError("輔助清冊必須是不可變身分序列。")
        for label, values in (("身分", [m.id for m in self.members]), ("來源", [m.source_key for m in self.members])):
            if len(set(values)) != len(values):
                raise ValueError(f"輔助構件{label}重複。")

    def to_data(self) -> dict[str, Any]:
        return {"format_version": 1,
                "members": [{"id": m.id, "role": m.role, "display_id": m.display_id, "source_key": m.source_key}
                            for m in self.members]}


def auxiliary_members_from_data(value: object) -> AuxiliaryDesignMembers:
    data = _fields(value, {"format_version", "members"}, "auxiliary_design_members")
    if type(data["format_version"]) is not int or data["format_version"] != 1 or not isinstance(data["members"], list):
        raise ValueError("不支援的輔助清冊格式或版本。")
    return AuxiliaryDesignMembers(tuple(AuxiliaryDesignMember(**_fields(item, {"id", "role", "display_id", "source_key"},
                                                                        f"members[{index}]"))
                                        for index, item in enumerate(data["members"])))


def validate_auxiliary_members(members: AuxiliaryDesignMembers, sources: EngineeringConstraintSources | None) -> None:
    """Require exact one-to-one evidence; scalar conditions never create members."""
    if sources is None:
        if members.members:
            raise ValueError("輔助清冊缺少可追溯來源。")
        return
    if sources.format_version != 2:
        raise ValueError("輔助清冊需要設定模式的來源 format 2。")
    facts = {source.key: source for source in sources.sources}
    if {member.source_key for member in members.members} != set(facts):
        raise ValueError("輔助清冊與來源必須一對一，不得遺失或新增來源。")
    for member in members.members:
        fact = facts[member.source_key]
        if (member.role, member.id) != (fact.role, fact.member_id):
            raise ValueError(f"輔助構件 {member.id} 的角色或來源身分不符。")
