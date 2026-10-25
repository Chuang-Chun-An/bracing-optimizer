"""Pure elevation grouping and source identities, independent of GUI/recognition."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from collections import Counter
import json
from typing import Any, Mapping

from bracing_optimizer.domain.member_elevation import MemberElevation, parse_elevation_m, validate_elevation_mm
from .layer_roles import waler_groups
from .models import DXFImportResult
from .source_exclusion import canonical_source_identity, normalize_source_handles


GROUP_LABELS = {
    "primary_support": "第一層圍令／支撐／角撐",
    "secondary_waler": "第二層圍令",
    "brace": "斜撐",
    "beam": "托梁",
}
ROLE_COLLECTIONS = {
    "waler": "walers", "strut": "struts", "brace": "braces",
    "corner_brace": "corner_braces", "beam": "beams",
}
SESSION_ONLY_REASON = "此構件沒有可重建的來源身分，高程僅本次有效；續作後須重新設定"


def member_group(result: DXFImportResult, role: str, member: Any) -> str:
    if role == "waler":
        groups = waler_groups(result.layer_classification, (member.source_layer,), legacy_waler=True)
        if len(groups) != 1:
            raise ValueError(f"{member.id} 無法唯一歸組，請先修正來源圖層分類。")
        return "secondary_waler" if 2 in groups else "primary_support"
    if role in {"strut", "corner_brace"}:
        return "primary_support"
    if role in {"brace", "beam"}:
        return role
    raise ValueError("此角色不適用構件中心高程。")


def elevation_identity(role: str, member: Any) -> str | None:
    """Reuse existing source/replay keys; never invent an ordinal or geometry key."""
    provenance = getattr(member, "repair_provenance", None)
    if role == "corner_brace" and provenance is not None:
        return json.dumps([role, asdict(provenance.subject_key)], sort_keys=True, separators=(",", ":"))
    if not normalize_source_handles(member.source_handles):
        return None
    identity = canonical_source_identity(role, member.source_handles)
    # Manual inputs must follow exactly the key used by their existing replay.
    manual = getattr(member, "selection_source", "auto") in {"cad_manual", "manual_candidate_points", "waler_contact_adjustment"}
    if not manual and role == "beam" and getattr(member, "joist_assembly_key", ""):
        return json.dumps([identity, member.joist_assembly_key, member.joist_axis_slot], separators=(",", ":"))
    evidence = getattr(member, "body_geometry_evidence", None)
    if not manual and role == "corner_brace" and evidence is not None:
        return json.dumps([identity, evidence.signature], separators=(",", ":"))
    return identity


@dataclass(frozen=True)
class ElevationSubject:
    role: str
    member_id: str
    identity: str | None
    group: str | None
    error: str = ""
    source_identity: str = ""


def elevation_subjects(result: DXFImportResult) -> tuple[ElevationSubject, ...]:
    subjects = []
    for role, collection in ROLE_COLLECTIONS.items():
        for member in getattr(result, collection):
            try:
                group, error = member_group(result, role, member), ""
            except ValueError as exc:
                group, error = None, str(exc)
            subjects.append(ElevationSubject(role, member.id, elevation_identity(role, member), group, error,
                                             canonical_source_identity(role, member.source_handles)))
    return tuple(subjects)


@dataclass(frozen=True)
class ElevationRecord:
    identity: str
    role: str
    source_identity: str
    group: str
    value_mm: int
    status: str = "active"
    reason: str = ""


@dataclass(frozen=True)
class ElevationChange:
    changed: bool
    changed_subjects: tuple[tuple[str, str], ...] = ()


class MemberElevations:
    """Review-owned facts; histories never act as inheritance defaults."""

    def __init__(self, raw: object = None, *, source_matches: bool = True) -> None:
        self.group_values_mm: dict[str, int | None] = dict.fromkeys(GROUP_LABELS)
        self.records: dict[str, ElevationRecord] = {}
        self.subjects: tuple[ElevationSubject, ...] = ()
        self.session_values: dict[tuple[str, str], int] = {}
        self.collisions: set[str] = set()
        if raw is None:
            return
        if (not isinstance(raw, Mapping)
                or set(raw) - {"format_version", "group_values_mm", "assignments"}
                or not {"format_version", "group_values_mm", "assignments"} <= set(raw)):
            raise ValueError("center_elevations 格式不完整。")
        if type(raw["format_version"]) is not int or raw["format_version"] != 1:
            raise ValueError("不支援的 center_elevations 版本。")
        history = raw["group_values_mm"]
        if not isinstance(history, Mapping) or set(history) != set(GROUP_LABELS):
            raise ValueError("高程組歷史不完整。")
        for group, value in history.items():
            self.group_values_mm[group] = None if value is None else validate_elevation_mm(value)
        if not isinstance(raw["assignments"], list):
            raise ValueError("高程 assignments 必須是陣列。")
        for item in raw["assignments"]:
            if not isinstance(item, Mapping) or set(item) != set(ElevationRecord.__dataclass_fields__):
                raise ValueError("高程 assignment 格式錯誤。")
            record = ElevationRecord(**item)
            validate_elevation_mm(record.value_mm)
            if (not isinstance(record.identity, str) or not record.identity
                    or record.identity in self.records or record.role not in ROLE_COLLECTIONS
                    or not isinstance(record.source_identity, str) or not record.source_identity.startswith(record.role + ":")
                    or record.source_identity == record.role + ":" or record.group not in GROUP_LABELS
                    or record.status not in {"active", "dormant", "requires_review", "disabled"}
                    or not isinstance(record.reason, str)):
                raise ValueError("高程 assignment 身分或狀態錯誤。")
            if not source_matches:
                from dataclasses import replace
                record = replace(record, status="requires_review", reason="來源內容改變，請明確重設高程。")
            self.records[record.identity] = record

    def reconcile(self, result: DXFImportResult, *, rebuilt: bool = False) -> None:
        """Bind only exact existing keys after manual replay; never guess."""
        from dataclasses import replace
        subjects = elevation_subjects(result)
        counts = Counter(s.identity for s in subjects if s.identity)
        self.collisions = {identity for identity, count in counts.items() if count > 1}
        # Collision facts cannot survive in any saved history or mapping.
        for identity in self.collisions:
            self.records.pop(identity, None)
        if rebuilt:
            self.session_values.clear()
        live = {s.identity: s for s in subjects if s.identity and s.identity not in self.collisions}
        excluded = {source.identity for source in result.excluded_sources}
        for identity, record in tuple(self.records.items()):
            subject = live.get(identity)
            if subject is None:
                dormant = record.source_identity in excluded
                # Exclusion must not launder an unresolved decision into an
                # active value when the source is later restored.
                if dormant and record.status in {"requires_review", "disabled"}:
                    self.records[identity] = replace(record, status="requires_review",
                        reason=record.reason or "此來源須明確重設高程。")
                else:
                    self.records[identity] = replace(record, status="dormant" if dormant else "disabled",
                                                    reason="來源已排除" if dormant else "來源已不存在／無目前構件可對應")
            elif (subject.error or subject.group != record.group
                    or subject.role != record.role or subject.source_identity != record.source_identity):
                self.records[identity] = replace(record, status="requires_review", reason=subject.error or "構件已移組，請重設高程。")
            elif record.status == "dormant":
                latest = self.group_values_mm[record.group]
                conflict = latest is not None and latest != record.value_mm
                self.records[identity] = replace(record, status="requires_review" if conflict else "active",
                                                reason="排除期間組值已變更，請明確重設高程。" if conflict else "")
            elif record.status == "disabled":
                self.records[identity] = replace(record, status="requires_review", reason="此來源重新出現，請明確重設高程。")
        self.subjects = subjects

    def reading(self, role: str, member_id: str) -> MemberElevation:
        subject = next((s for s in self.subjects if (s.role, s.member_id) == (role, member_id)), None)
        if subject is None:
            return MemberElevation(None, True, "沒有目前適用構件。")
        if subject.error:
            return MemberElevation(None, True, subject.error)
        if subject.identity in self.collisions:
            peers = "、".join(s.member_id for s in self.subjects if s.identity == subject.identity)
            return MemberElevation(None, True, f"高程身分碰撞：{peers}（{subject.identity}）；請檢查來源。")
        if subject.identity is None:
            value = self.session_values.get((role, member_id))
            return MemberElevation(value, value is None, SESSION_ONLY_REASON, True)
        record = self.records.get(subject.identity)
        if record is None:
            return MemberElevation(None, True, "未設定中心高程。")
        active = record.status == "active" and record.group == subject.group
        return MemberElevation(record.value_mm if active else None, not active, record.reason)

    def reconcile_corner_repair(self, result: DXFImportResult, old_member_id: str, new_member_id: str) -> None:
        """Carry an explicitly adopted member to its existing manual replay key.

        Only the repair command's validated before/after subjects authorize
        this transition. Ordinary rebuilds never search for a replacement.
        """
        from dataclasses import replace
        old = [s for s in self.subjects if (s.role, s.member_id) == ("corner_brace", old_member_id)]
        record = self.records.get(old[0].identity) if len(old) == 1 and old[0].identity not in self.collisions else None
        was_active = bool(record and self.reading("corner_brace", old_member_id).is_set)
        self.reconcile(result)
        new = [s for s in self.subjects if (s.role, s.member_id) == ("corner_brace", new_member_id)]
        if not was_active or len(new) != 1:
            return
        subject = new[0]
        if (subject.identity is None or subject.identity in self.collisions or subject.error
                or subject.source_identity != old[0].source_identity or subject.group != old[0].group
                or subject.identity == old[0].identity or subject.identity in self.records):
            return
        member = next(m for m in result.corner_braces if m.id == new_member_id)
        if member.repair_provenance is None:
            return
        self.records.pop(old[0].identity, None)
        self.records[subject.identity] = replace(record, identity=subject.identity)

    def missing(self) -> tuple[tuple[str, str, str], ...]:
        return tuple((s.role, s.member_id, reading.reason) for s in self.subjects
                     if not (reading := self.reading(s.role, s.member_id)).is_set)

    def _set(self, subject: ElevationSubject, value: int) -> bool:
        if subject.error or subject.identity in self.collisions:
            raise ValueError(self.reading(subject.role, subject.member_id).reason)
        before = self.reading(subject.role, subject.member_id)
        if subject.identity is None:
            self.session_values[subject.role, subject.member_id] = value
        else:
            self.records[subject.identity] = ElevationRecord(subject.identity, subject.role,
                subject.source_identity, subject.group, value)
        return before.value_mm != value or before.requires_review

    def set_individual(self, role: str, member_id: str, text: str) -> ElevationChange:
        value = parse_elevation_m(text)
        if value is None:
            return ElevationChange(False)
        subjects = [s for s in self.subjects if (s.role, s.member_id) == (role, member_id)]
        if len(subjects) != 1:
            raise ValueError("請重新選取唯一的適用構件。")
        changed = self._set(subjects[0], value)
        return ElevationChange(changed, ((role, member_id),) if changed else ())

    def set_groups(self, inputs: Mapping[str, str]) -> ElevationChange:
        if not inputs:
            return ElevationChange(False)
        if set(inputs) - set(GROUP_LABELS):
            raise ValueError("不支援的高程組別。")
        errors = [s.error for s in self.subjects if s.error]
        if errors:
            raise ValueError("；".join(errors))
        parsed = {group: parse_elevation_m(text) for group, text in inputs.items()}
        for group, value in parsed.items():
            if value is None:
                raise ValueError(f"{GROUP_LABELS[group]} 請填入中心高程。")
            targets = [s for s in self.subjects if s.group == group]
            if not targets:
                raise ValueError(f"{GROUP_LABELS[group]} 沒有目前可設定構件。")
            for subject in targets:
                if subject.identity in self.collisions:
                    raise ValueError(self.reading(subject.role, subject.member_id).reason)
        changed = []
        history_changed = any(self.group_values_mm[g] != v for g, v in parsed.items())
        for subject in self.subjects:
            if subject.group in parsed and self._set(subject, parsed[subject.group]):
                changed.append((subject.role, subject.member_id))
        self.group_values_mm.update(parsed)
        return ElevationChange(history_changed or bool(changed), tuple(changed))

    def to_data(self) -> dict[str, Any]:
        data = {"format_version": 1, "group_values_mm": dict(self.group_values_mm),
                "assignments": [asdict(record) for identity, record in sorted(self.records.items())
                                if identity not in self.collisions]}
        return data

    def has_data(self) -> bool:
        return bool(self.records or any(v is not None for v in self.group_values_mm.values()))
