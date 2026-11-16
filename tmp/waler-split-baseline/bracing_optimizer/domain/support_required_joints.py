"""Required material joints, expressed in the support's nominal From frame."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from bisect import bisect_right
from typing import Literal

REQUIRED_JOINT_SLOT_COUNT = 3
JackSide = Literal["any", "inside", "outside"]
JACK_SIDES = ("any", "inside", "outside")


class RequiredJointInputError(ValueError):
    """Existing input rejection with optional original-slot facts."""

    def __init__(self, message: str, slot_indices: tuple[int, ...] = (),
                 subfield: str | None = None) -> None:
        super().__init__(message)
        self.slot_indices = slot_indices
        self.subfield = subfield


@dataclass(frozen=True)
class RequiredJointSetting:
    position: int | None = None
    jack_side: JackSide = "any"

    def __post_init__(self) -> None:
        if self.position is not None and (type(self.position) is not int or self.position <= 0):
            raise RequiredJointInputError("斷點位置必須是正整數 mm 或空白。", subfield="position")
        if self.jack_side not in JACK_SIDES or not isinstance(self.jack_side, str):
            raise RequiredJointInputError("斷點 Jack 側別必須是 any、inside 或 outside。", subfield="jack_side")
        if self.position is None and self.jack_side != "any":
            raise RequiredJointInputError("空白斷點的 Jack 側別必須是 any。", subfield="jack_side")


EMPTY_REQUIRED_JOINTS = tuple(RequiredJointSetting() for _ in range(REQUIRED_JOINT_SLOT_COUNT))


def validate_required_joints(
    settings: Sequence[RequiredJointSetting], *, total_length: int | None = None,
) -> tuple[RequiredJointSetting, ...]:
    if not isinstance(settings, (list, tuple)) or len(settings) != REQUIRED_JOINT_SLOT_COUNT:
        raise ValueError("RequiredJoints 必須完整包含三組斷點。")
    if any(not isinstance(item, RequiredJointSetting) for item in settings):
        raise ValueError("RequiredJoints 必須使用成對的斷點位置與 Jack 側別。")
    positions = [item.position for item in settings if item.position is not None]
    if len(positions) != len(set(positions)):
        slots = tuple(index for index, item in enumerate(settings)
                      if item.position is not None and positions.count(item.position) > 1)
        raise RequiredJointInputError("三組斷點的啟用位置不可重複。", slots, "position")
    if total_length is not None:
        if type(total_length) is not int or total_length <= 0:
            raise ValueError("斷點驗證需要正整數 nominal 支撐長度。")
        for slot, item in enumerate(settings, start=1):
            if item.position is not None and item.position >= total_length:
                raise RequiredJointInputError(f"斷點 {slot} 的位置 {item.position} 必須小於支撐長度 {total_length} mm。", (slot - 1,), "position")
    return tuple(settings)


def required_joints_from_data(value: object, *, total_length: int | None = None) -> tuple[RequiredJointSetting, ...]:
    if not isinstance(value, (list, tuple)) or len(value) != REQUIRED_JOINT_SLOT_COUNT:
        raise ValueError("RequiredJoints 必須是恰三筆物件的陣列。")
    result = []
    for slot, item in enumerate(value, start=1):
        if not isinstance(item, Mapping) or set(item) != {"position", "jack_side"}:
            raise RequiredJointInputError(f"斷點 {slot} 必須恰含 position 與 jack_side。", (slot - 1,))
        try:
            result.append(RequiredJointSetting(item["position"], item["jack_side"]))
        except ValueError as exc:
            raise RequiredJointInputError(f"斷點 {slot}：{exc}", (slot - 1,), getattr(exc, "subfield", None)) from exc
    return validate_required_joints(result, total_length=total_length)


def required_joints_to_data(settings: Sequence[RequiredJointSetting]) -> list[dict]:
    return [{"position": item.position, "jack_side": item.jack_side}
            for item in validate_required_joints(settings)]


def empty_required_joint_data() -> list[dict]:
    return required_joints_to_data(EMPTY_REQUIRED_JOINTS)


def local_jack_region(station: float, pile_centers: Sequence[int]) -> int:
    """The established local partition; a column belongs to its following region."""
    if station < 0:
        return -1
    return bisect_right(sorted(pile_centers), station) + 1


@dataclass(frozen=True)
class RequiredJointTargetConflict:
    """One inconsistent setting slot; targets retain their original multiplicity."""

    slot_index: int
    required_position: int
    side: JackSide
    cut_region: int
    existing_targets: tuple[tuple[int, int], ...]

    @property
    def message(self) -> str:
        label = "以內" if self.side == "inside" else "以外"
        direction = "後方" if self.side == "inside" else "前方"
        regions = "、".join(str(region) for _, region in self.existing_targets)
        all_label = "皆" if len(self.existing_targets) > 1 else ""
        return (
            f"斷點 {self.slot_index + 1}（{self.required_position} mm，第 {self.cut_region} 區）"
            f"設定{label}，但目標第 {regions} 區{all_label}位於斷點{direction}，設定衝突。"
        )


def validate_required_joint_target_directions(
    settings: Sequence[RequiredJointSetting], target_regions: Sequence[int],
    pile_centers: Sequence[int],
) -> tuple[RequiredJointTargetConflict, ...]:
    """Check setting intent only; actual piece legality remains independent."""
    settings = validate_required_joints(settings)
    if any(type(value) is not int for value in pile_centers):
        raise ValueError("斷點方向驗證需要正式整數 mm 柱位置。")
    if any(type(region) is not int or region <= 0 for region in target_regions):
        raise ValueError("斷點方向驗證需要合法的目標區域。")
    existing = tuple((index, region) for index, region in enumerate(target_regions)
                     if region <= len(pile_centers) + 1)
    if not existing:
        return ()
    conflicts = []
    for slot, setting in enumerate(settings):
        if setting.position is None or setting.jack_side == "any":
            continue
        cut_region = local_jack_region(setting.position, pile_centers)
        matches = any(region <= cut_region if setting.jack_side == "inside"
                      else region >= cut_region for _, region in existing)
        if not matches:
            conflicts.append(RequiredJointTargetConflict(
                slot, setting.position, setting.jack_side, cut_region, existing,
            ))
    return tuple(conflicts)


@dataclass(frozen=True)
class RequiredJointIssue:
    code: str
    message: str
    facts: dict


@dataclass(frozen=True)
class RequiredJointEvaluation:
    joint_issues: tuple[RequiredJointIssue, ...]
    side_issues: tuple[RequiredJointIssue, ...]
    facts: tuple[dict, ...]


def evaluate_required_joints(
    settings: Sequence[RequiredJointSetting], pieces: Sequence[tuple[str, int]],
    pile_centers: Sequence[int], total_length: int,
) -> RequiredJointEvaluation:
    """Exact internal boundaries and whole-Jack side checks, without UI/solver policy."""
    settings = validate_required_joints(settings, total_length=total_length)
    if any(type(length) is not int or length <= 0 for _, length in pieces):
        raise ValueError("必要接點只接受正規化後的整數 mm 構件。")
    if any(type(value) is not int for value in pile_centers):
        raise ValueError("必要接點需要正式整數 mm 柱位置。")
    station = 0
    boundaries = {}
    jacks = []
    for index, (kind, length) in enumerate(pieces):
        if index:
            boundaries[station] = (str(pieces[index-1][0]).lower(), str(kind).lower(), index-1, index)
        if str(kind).lower() == "jack":
            jacks.append((index, station, station + length, local_jack_region(station + length / 2, pile_centers)))
        station += length
    joint_issues, side_issues, facts = [], [], []
    for slot, setting in sorted(enumerate(settings), key=lambda item: (item[1].position is None, item[1].position or 0, item[0])):
        r = setting.position
        if r is None:
            continue
        cut_region = local_jack_region(r, pile_centers)
        common = {"required_position": r, "slot_index": slot}
        boundary = boundaries.get(r)
        if boundary is None:
            joint_issues.append(RequiredJointIssue("missing_required_joint", f"斷點 {slot+1}：缺少 {r} mm 材料接點", dict(common)))
        elif "steel" not in boundary[:2]:
            joint_issues.append(RequiredJointIssue("invalid_required_joint_kind", f"斷點 {slot+1}：{r} mm 接點至少一側須為鋼材", {
                **common, "left_kind": boundary[0], "right_kind": boundary[1],
                "left_piece_index": boundary[2], "right_piece_index": boundary[3],
            }))
        applicable = [item for item in jacks if item[3] == cut_region] if setting.jack_side != "any" else []
        if not applicable:
            facts.append({**common, "side": setting.jack_side, "cut_region": cut_region, "status": "not_applicable"})
        for index, start, end, region in applicable:
            valid = end <= r if setting.jack_side == "inside" else start >= r
            side_facts = {**common, "side": setting.jack_side, "cut_region": cut_region,
                          "actual_region": region, "piece_index": index, "start": start, "end": end}
            facts.append({**side_facts, "status": "pass" if valid else "fail"})
            if not valid:
                label = "以內（From 側）" if setting.jack_side == "inside" else "以外（To 側）"
                side_issues.append(RequiredJointIssue("invalid_required_joint_jack_side", f"斷點 {slot+1}：區 {region} 的 Jack 必須整支位於 {r} mm {label}", side_facts))
    return RequiredJointEvaluation(tuple(joint_issues), tuple(side_issues), tuple(facts))
