"""Pure elevation grouping and source identities, independent of GUI/recognition."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from collections import Counter
import json
from typing import Any, Mapping, Sequence

from bracing_optimizer.domain.member_elevation import MemberElevation, parse_elevation_m, validate_elevation_mm
from .layer_roles import waler_groups
from .models import DXFImportResult, ExcludedSource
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


def validate_independent_subjects(raw: object) -> frozenset[str]:
    """Validate the optional durable list of existing engineering subjects."""
    if (not isinstance(raw, Mapping) or set(raw) != {"format_version", "subjects"}
            or type(raw["format_version"]) is not int or raw["format_version"] != 1
            or not isinstance(raw["subjects"], list)):
        raise ValueError("獨立高程來源身分清單格式錯誤。")
    keys = raw["subjects"]
    for key in keys:
        if not isinstance(key, str) or ":" not in key:
            raise ValueError("獨立高程來源身分格式錯誤。")
        role, handles = key.split(":", 1)
        if (role not in ROLE_COLLECTIONS or not handles or any(not handle for handle in handles.split("|"))
                or canonical_source_identity(role, tuple(handles.split("|"))) != key):
            raise ValueError("獨立高程來源身分不合法。")
    if len(set(keys)) != len(keys):
        raise ValueError("獨立高程來源身分不可重複。")
    return frozenset(keys)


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
    if role == "waler":
        from .waler_identity import waler_subject_identity

        return waler_subject_identity(member)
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
    catalogue_only: bool = False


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
    active_identities = {subject.identity for subject in subjects if subject.identity}
    for role, member in result.source_member_catalogue:
        identity = elevation_identity(role, member)
        if role == "waler" and identity in result.waler_splits.hidden_subjects:
            continue
        if identity in active_identities:
            continue
        try:
            group, error = member_group(result, role, member), ""
        except ValueError as exc:
            group, error = None, str(exc)
        subjects.append(ElevationSubject(role, member.id, identity, group, error,
                                         canonical_source_identity(role, member.source_handles), True))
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
        self.source_bindings: dict[str, str] = {}
        if raw is None:
            return
        if (not isinstance(raw, Mapping)
                or set(raw) - {"format_version", "group_values_mm", "assignments", "source_bindings"}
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
        if "source_bindings" in raw:
            bindings = raw["source_bindings"]
            if (not isinstance(bindings, Mapping) or set(bindings) != {"format_version", "owners"}
                    or type(bindings["format_version"]) is not int or bindings["format_version"] != 1
                    or not isinstance(bindings["owners"], list)):
                raise ValueError("高程 source_bindings 格式錯誤。")
            for item in bindings["owners"]:
                if (not isinstance(item, Mapping)
                        or set(item) != {"identity", "owner_identity", "role", "group"}
                        or not all(isinstance(value, str) and value for value in item.values())):
                    raise ValueError("高程來源綁定格式錯誤。")
                identity, owner = item["identity"], item["owner_identity"]
                record = self.records.get(owner)
                try:
                    source_role = identity.split(":", 1)[0] if not identity.startswith("[") else json.loads(identity)[0].split(":", 1)[0]
                except (ValueError, IndexError, AttributeError, TypeError):
                    source_role = None
                if (identity in self.source_bindings or identity in self.records or record is None
                        or source_role != item["role"] or item["role"] != record.role or item["group"] != record.group):
                    raise ValueError("高程來源綁定引用錯誤或存在重複數值。")
                self.source_bindings[identity] = owner
            if set(self.source_bindings) & set(self.source_bindings.values()):
                raise ValueError("高程來源綁定不可形成鏈結或循環。")

    def reconcile(self, result: DXFImportResult, *, rebuilt: bool = False) -> None:
        """Bind only exact existing keys after manual replay; never guess."""
        from dataclasses import replace
        subjects = elevation_subjects(result)
        counts = Counter(s.identity for s in subjects if s.identity)
        self.collisions = {identity for identity, count in counts.items() if count > 1}
        # CornerBrace user facts survive an ambiguous physical-owner rebuild.
        # Other roles retain their existing collision semantics.
        for identity in self.collisions:
            record = self.records.get(identity)
            if record is None or record.role != 'corner_brace':
                self.records.pop(identity, None)
        observed = dict(result.source_elevation_bindings)
        if len(observed) != len(result.source_elevation_bindings):
            raise ValueError("高程來源綁定不唯一。")
        # A rejected intermediate candidate cannot own a live source subject.
        # Keep provenance only when its canonical subject or assignment exists.
        owners = {subject.identity for subject in subjects if subject.identity} | set(self.records)
        observed = {source: owner for source, owner in observed.items() if owner in owners}
        # Only producer bindings may move a body-sensitive CornerBrace record.
        # Inspect the complete mapping before mutating any assignment. A local
        # source_bindings dict is deliberately not an authorization source.
        live_counts = Counter(s.identity for s in subjects if not s.catalogue_only)
        transfers = [(source, owner) for source, owner in observed.items()
                     if source in self.records and self.records[source].role == 'corner_brace'
                     and source != owner]
        target_counts = Counter(owner for _, owner in transfers)
        for source, owner in transfers:
            record = self.records[source]
            targets = tuple(s for s in subjects if not s.catalogue_only and s.identity == owner)
            if (live_counts[owner] != 1 or target_counts[owner] != 1 or source in self.collisions
                    or owner in self.collisions or owner in self.records
                    or len(targets) != 1 or targets[0].source_identity != record.source_identity
                    or targets[0].role != record.role or targets[0].group != record.group or targets[0].error):
                observed.pop(source, None)
                self.collisions.update((source, owner))
                continue
            self.records[owner] = replace(record, identity=owner)
            self.records.pop(source)
        excluded = {source.identity for source in result.excluded_sources}
        dormant_bindings = {subject: owner for subject, owner in self.source_bindings.items()
                            if owner in self.records and self.records[owner].source_identity in excluded}
        self.source_bindings = {subject: owner for subject, owner in (dormant_bindings | observed).items()
                                if subject not in self.collisions and owner not in self.collisions}
        # The actual consolidation event owns these aliases. They never carry
        # a second active value alongside their canonical assignment.
        for identity, owner in self.source_bindings.items():
            alias_record, owner_record = self.records.get(identity), self.records.get(owner)
            if alias_record is not None:
                if owner_record is not None and alias_record != owner_record:
                    if (alias_record.value_mm != owner_record.value_mm
                            or alias_record.status != owner_record.status
                            or alias_record.role != owner_record.role or alias_record.group != owner_record.group):
                        raise ValueError("整合來源與正式構件的高程紀錄矛盾。")
                self.records.pop(identity)
        if rebuilt:
            self.session_values.clear()
        live = {s.identity: s for s in subjects if s.identity and s.identity not in self.collisions}
        for identity, record in tuple(self.records.items()):
            subject = live.get(identity)
            if subject is None:
                hidden_parent = identity in result.waler_splits.hidden_subjects
                dormant = record.source_identity in excluded or hidden_parent
                if record.role == 'corner_brace' and not dormant:
                    # No proof is not a new automatic owner. Preserve the whole
                    # original record, including active/review status and value.
                    self.collisions.add(identity)
                    self.collisions.update(s.identity for s in subjects
                        if s.role == 'corner_brace' and s.source_identity == record.source_identity
                        and s.identity and s.identity not in self.records)
                    if record.status == 'dormant':
                        self.records[identity] = replace(record, status='requires_review',
                            reason='來源已還原，但原角撐高程無唯一目前owner，請重新檢查。')
                    continue
                # Exclusion must not launder an unresolved decision into an
                # active value when the source is later restored.
                if dormant and record.status in {"requires_review", "disabled"}:
                    self.records[identity] = replace(record, status="requires_review",
                        reason=record.reason or "此來源須明確重設高程。")
                else:
                    self.records[identity] = replace(record, status="dormant" if dormant else "disabled",
                                                    reason=("切割期間保留父段高程" if hidden_parent else "來源已排除")
                                                    if dormant else "來源已不存在／無目前構件可對應")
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
        record = self.records.get(self.source_bindings.get(subject.identity, subject.identity))
        if record is None:
            return MemberElevation(None, True, "未設定中心高程。")
        active = record.status == "active" and record.group == subject.group
        return MemberElevation(record.value_mm if active else None, not active, record.reason)

    def prepare_source_restoration(self, excluded_sources: Sequence[ExcludedSource], *,
                                   hidden_subjects: frozenset[str] = frozenset()) -> None:
        """Project explicit restoration before recognition consumes elevations."""
        from dataclasses import replace
        excluded = {source.identity for source in excluded_sources}
        for identity, record in tuple(self.records.items()):
            if identity in hidden_subjects:
                continue
            if record.status != "dormant" or record.source_identity in excluded:
                continue
            latest = self.group_values_mm[record.group]
            conflict = latest is not None and latest != record.value_mm
            self.records[identity] = replace(record, status="requires_review" if conflict else "active",
                reason="排除期間組值已變更，請明確重設高程。" if conflict else "")

    def initialize_fresh_subjects(self, *, identities: frozenset[str] | None = None) -> None:
        """Initialize a brand-new import, never resume or recovery assignments.

        A missing replay key, invalid grouping or identity collision still needs
        the existing explicit user action; zero must not launder those states.
        """
        from bracing_optimizer.domain.member_elevation import DEFAULT_NEW_MEMBER_ELEVATION_MM
        for subject in self.subjects:
            if identities is not None and subject.identity not in identities:
                continue
            if (subject.identity and not subject.error and subject.identity not in self.collisions
                    and subject.identity not in self.records and subject.identity not in self.source_bindings):
                self.records[subject.identity] = ElevationRecord(
                    subject.identity, subject.role, subject.source_identity, subject.group,
                    DEFAULT_NEW_MEMBER_ELEVATION_MM,
                )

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
        if (subject.identity is None or sum(s.identity == subject.identity for s in self.subjects) != 1 or subject.error
                or subject.source_identity != old[0].source_identity or subject.group != old[0].group
                or subject.identity == old[0].identity or subject.identity in self.records):
            return
        member = next(m for m in result.corner_braces if m.id == new_member_id)
        if member.repair_provenance is None:
            return
        self.records.pop(old[0].identity, None)
        self.records[subject.identity] = replace(record, identity=subject.identity)
        # This existing explicit manual command, rather than automatic owner
        # inference, resolves exactly its old/new subject pair.
        self.collisions.discard(old[0].identity)
        self.collisions.discard(subject.identity)

    def unowned_corner_brace_records(self) -> frozenset[str]:
        """Preserved CornerBrace records that currently have no subject at all.

        They are kept for review rather than adopted; no current subject
        shares their identity, so they are not a two-member collision.
        """
        live = {s.identity for s in self.subjects}
        return frozenset(r.identity for r in self.records.values()
                         if r.role == 'corner_brace' and r.identity in self.collisions and r.identity not in live)

    def missing(self) -> tuple[tuple[str, str, str], ...]:
        missing = tuple((s.role, s.member_id, reading.reason) for s in self.subjects
                     if not s.catalogue_only and not (reading := self.reading(s.role, s.member_id)).is_set)
        unowned = self.unowned_corner_brace_records()
        return missing + tuple(('corner_brace', r.identity, '原角撐高程來源無唯一目前owner，請重新檢查。')
            for r in self.records.values() if r.identity in unowned)

    def _set(self, subject: ElevationSubject, value: int) -> bool:
        if subject.error or subject.identity in self.collisions:
            raise ValueError(self.reading(subject.role, subject.member_id).reason)
        before = self.reading(subject.role, subject.member_id)
        if before.value_mm == value and not before.requires_review:
            return False
        if subject.identity is None:
            self.session_values[subject.role, subject.member_id] = value
        else:
            if subject.identity in self.source_bindings:
                self._split_source(subject)
            self.records[subject.identity] = ElevationRecord(subject.identity, subject.role,
                subject.source_identity, subject.group, value)
        return before.value_mm != value or before.requires_review

    def _split_source(self, subject: ElevationSubject) -> None:
        """Only an explicit qualified-source command may partition ownership."""
        from dataclasses import replace
        owner = self.source_bindings[subject.identity]
        record = self.records.get(owner)
        if record is None or record.status != "active" or record.group != subject.group:
            raise ValueError("來源綁定尚待確認，不能分離未驗證高程。")
        if not subject.catalogue_only:
            raise ValueError("僅可明確分離合格來源候選。")
        owner_subjects = [s for s in self.subjects if s.identity == owner and not s.catalogue_only]
        if len(owner_subjects) != 1:
            raise ValueError("來源 owner 無法唯一對應。")
        owner_handles = set(record.source_identity.removeprefix(subject.role + ":").split("|"))
        selected_handles = set(subject.source_identity.removeprefix(subject.role + ":").split("|"))
        if selected_handles < owner_handles:
            remaining = canonical_source_identity(subject.role, tuple(owner_handles - selected_handles))
            # The partition is authorized by this command and the recorded
            # consolidation membership, never by a load-time subset lookup.
            self.records.pop(owner)
            self.records[remaining] = replace(record, identity=remaining, source_identity=remaining)
            self.source_bindings = {key: remaining if target == owner else target
                                    for key, target in self.source_bindings.items()
                                    if key != subject.identity and key != remaining}
        else:
            # HATCH suppression owns equivalent independent source evidence;
            # releasing it leaves the HATCH's own membership unchanged.
            self.source_bindings.pop(subject.identity)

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
            if subject.identity in self.source_bindings:
                continue
            if subject.group in parsed and self._set(subject, parsed[subject.group]):
                changed.append((subject.role, subject.member_id))
        self.group_values_mm.update(parsed)
        return ElevationChange(history_changed or bool(changed), tuple(changed))

    def to_data(self) -> dict[str, Any]:
        data = {"format_version": 1, "group_values_mm": dict(self.group_values_mm),
                "assignments": [asdict(record) for identity, record in sorted(self.records.items())
                                if identity not in self.collisions or record.role == 'corner_brace']}
        if self.source_bindings:
            data["source_bindings"] = {"format_version": 1, "owners": [
                {"identity": identity, "owner_identity": owner,
                 "role": self.records[owner].role, "group": self.records[owner].group}
                for identity, owner in sorted(self.source_bindings.items()) if owner in self.records
            ]}
        return data

    def has_data(self) -> bool:
        return bool(self.records or any(v is not None for v in self.group_values_mm.values()))
