"""Read-only shared-layout contract derived exclusively from formal Waler rows."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from typing import Mapping

from bracing_optimizer.domain.project_domain import Waler
from .member_elevations import project_member_elevation
from .project_data import ProjectDataModel
from .project_mapper import ProjectRowMapper
from .waler_connection_facts import WalerConnectionFacts, build_waler_connection_facts


WALER_SHARED_LENGTH_TOLERANCE_MM = 5.0


@dataclass(frozen=True)
class WalerGroupIssue:
    code: str
    group_id: str
    member_ids: tuple[str, ...]
    message: str


@dataclass(frozen=True)
class WalerSharedLayoutGroup:
    group_id: str
    members: tuple[Waler, Waler]
    connections: tuple[WalerConnectionFacts, WalerConnectionFacts]
    elevation_mm: int

    @property
    def member_ids(self) -> tuple[str, str]:
        return self.members[0].id, self.members[1].id

    @property
    def candidate_source_id(self) -> str:
        for member, facts in zip(self.members, self.connections):
            if facts.has_connections:
                return member.id
        return min(self.members, key=lambda member: (round(member.axis.length), member.id)).id

    @property
    def signature(self) -> tuple:
        return (self.group_id, self.elevation_mm, tuple((
            member.id, member.axis.start.as_tuple(), member.axis.end.as_tuple(), member.material_spec,
            tuple((reference.role, reference.member_id, reference.endpoint, reference.source_key, reference.pending)
                  for reference in facts.references),
        ) for member, facts in zip(self.members, self.connections)))


@dataclass(frozen=True)
class WalerGroupContract:
    groups: tuple[WalerSharedLayoutGroup, ...] = ()
    issues: tuple[WalerGroupIssue, ...] = ()

    def group_for(self, identifier: str) -> WalerSharedLayoutGroup | None:
        return next((group for group in self.groups if identifier in group.member_ids), None)


def build_waler_group_contract(data: ProjectDataModel, *, target_ids: frozenset[str] | None = None,
                              connection_facts: Mapping[str, WalerConnectionFacts] | None = None) -> WalerGroupContract:
    """Check group meaning without rewriting directions, rows, or connections.

    Parallel qualification reuses the existing formal Waler-axis predicate.
    Each current Start is its own station zero; no world-origin offset gate or
    persisted longitudinal model is introduced.
    """
    from .project_validation import _walers_nearly_parallel
    rows_by_group = defaultdict(list)
    counts = Counter(str(row.get("WalerID", "")).strip() for row in data.walers)
    for row in data.walers:
        group = row.get("SharedLayoutGroup", "")
        if isinstance(group, str) and group.strip():
            rows_by_group[group.strip()].append(row)
    connections = build_waler_connection_facts(data) if rows_by_group else {}
    if connection_facts is not None:
        for identifier, facts in connection_facts.items():
            if identifier not in connections or facts.waler_id != identifier:
                raise ValueError('Connection facts must identify a current Waler')
            original = connections[identifier]
            connections[identifier] = WalerConnectionFacts(identifier, tuple(sorted(set(
                (*original.references, *facts.references)), key=lambda ref: (
                    ref.role, ref.member_id, ref.endpoint, ref.source_key, ref.pending))))
    groups, issues = [], []
    for group_id, rows in sorted(rows_by_group.items()):
        ids = tuple(sorted(str(row.get("WalerID", "")).strip() for row in rows))
        if target_ids is not None and not target_ids.intersection(ids):
            continue
        before = len(issues)

        def add(code: str, message: str) -> None:
            issues.append(WalerGroupIssue(code, group_id, ids,
                f"雙圍令群組 {group_id}（{'、'.join(ids)}）：{message}"))

        if len(rows) != 2 or any(not identifier or counts[identifier] != 1 for identifier in ids):
            add("WALER_GROUP_MEMBERS", "必須恰有兩支編號唯一的實體圍令。")
            continue
        rows = sorted(rows, key=lambda row: str(row["WalerID"]).strip())
        try:
            members = tuple(ProjectRowMapper.waler(row) for row in rows)
        except (ValueError, TypeError):
            add("WALER_GROUP_GEOMETRY", "缺少可靠的正式軸線／起終點。")
            continue
        if any(member.axis is None or member.axis.length <= 0 for member in members):
            add("WALER_GROUP_GEOMETRY", "缺少可靠的正式軸線／起終點。")
            continue
        first, second = members
        if not _walers_nearly_parallel(*rows):
            add("WALER_GROUP_AXIS", "兩支正式軸線未通過既有平行資格。")
        vectors = tuple((member.axis.end.x - member.axis.start.x,
                         member.axis.end.y - member.axis.start.y) for member in members)
        if sum(a * b for a, b in zip(*vectors)) <= 0:
            add("WALER_GROUP_DIRECTION", "起終點方向不一致，請修正正式資料；不會自動反轉。")
        if abs(first.axis.length - second.axis.length) > WALER_SHARED_LENGTH_TOLERANCE_MM:
            add("WALER_GROUP_LENGTH", "原始幾何長度差超過 5 mm。")
        heights = tuple(project_member_elevation(data, "walers", member.id).value_mm for member in members)
        if any(type(height) is not int for height in heights) or heights[0] != heights[1]:
            add("WALER_GROUP_ELEVATION", "兩支必須有相同有效中心高程。")
        if first.material_spec != second.material_spec:
            add("WALER_GROUP_MATERIAL", "最終有效材料規格必須相同。")
        facts = tuple(connections[member.id] for member in members)
        if any(fact.pending for fact in facts):
            add("WALER_GROUP_PENDING_CONNECTION", "尚有失配／待確認關係，不得視為零連接。")
        if all(fact.has_connections for fact in facts):
            add("WALER_GROUP_BOTH_CONNECTED", "兩支均有支撐、斜撐或角撐關係，禁止共同求解。")
        if len(issues) == before:
            groups.append(WalerSharedLayoutGroup(group_id, members, facts, heights[0]))
    return WalerGroupContract(tuple(groups), tuple(issues))


def require_waler_group_contract(data: ProjectDataModel, *, target_ids: frozenset[str] | None = None,
                                connection_facts: Mapping[str, WalerConnectionFacts] | None = None) -> WalerGroupContract:
    contract = build_waler_group_contract(data, target_ids=target_ids, connection_facts=connection_facts)
    if contract.issues:
        from .solver_input_builder import SolverInputBuildError
        raise SolverInputBuildError(tuple(issue.message for issue in contract.issues))
    return contract
