"""Structural source-child validation; saving never reruns recognition."""
from __future__ import annotations

from collections import Counter
from collections.abc import Mapping

from .double_waler_models import DoubleWalerMember, DoubleWalerState
from .waler_identity import WalerSubjectKey
from .waler_pair_models import WalerPairSettings, parse_waler_pair_settings, serialize_waler_pair_settings


WALER_SETTINGS_REVIEW_KEY = 'double_waler_settings_requires_review'


def pending_waler_settings(review_state: Mapping) -> WalerPairSettings:
    """Changed-content records retain the complete original block until edited."""
    if WALER_SETTINGS_REVIEW_KEY not in review_state:
        return WalerPairSettings()
    return parse_waler_pair_settings({'double_waler_settings': review_state[WALER_SETTINGS_REVIEW_KEY]})


def write_waler_settings(state: dict, settings: WalerPairSettings, pending: WalerPairSettings) -> None:
    """Write owned intentions only; never bind sources during serialization."""
    for key, value in (('double_waler_settings', settings), (WALER_SETTINGS_REVIEW_KEY, pending)):
        if value != WalerPairSettings():
            state[key] = serialize_waler_pair_settings(value)
        else:
            state.pop(key, None)


def validate_waler_settings_payload(review_state: Mapping) -> None:
    """Accept quarantined JSON losslessly; structural issues lock Review edits."""
    parse_waler_pair_settings(review_state)
    pending_waler_settings(review_state)


def validate_double_waler_references(review_state: Mapping) -> DoubleWalerState:
    validate_waler_settings_payload(review_state)
    raw = review_state.get("double_waler_state")
    if "double_waler_state" in review_state and raw is None:
        raise ValueError("double_waler_state 不可為 null。")
    state = DoubleWalerState.from_dict(raw)
    known = {member.subject: member for member in state.members}
    converted = review_state.get("converted", {})
    members = converted.get("walers", ()) if isinstance(converted, Mapping) else ()
    counts = Counter()
    subjects = set()
    for record in members:
        if not isinstance(record, Mapping):
            continue
        metadata = record.get("double_waler")
        subject = record.get("split_subject")
        try:
            subject = WalerSubjectKey(**subject) if isinstance(subject, Mapping) else subject
        except TypeError as exc:
            raise ValueError("雙圍令子構件身分格式錯誤。") from exc
        if metadata is None:
            if isinstance(subject, WalerSubjectKey) and subject in known:
                raise ValueError("雙圍令子構件缺少自己的來源證明。")
            continue
        metadata = DoubleWalerMember.from_dict(metadata)
        if (not isinstance(subject, WalerSubjectKey) or known.get(subject) != metadata
                or subject != metadata.subject or tuple(sorted(record.get("source_handles", ()))) != metadata.parent_handles):
            raise ValueError("雙圍令子構件與 parent／assembly／subject 來源不一致。")
        if subject in subjects:
            raise ValueError("保存的雙圍令子構件身分碰撞。")
        subjects.add(subject)
        counts[metadata.assembly_key] += 1
    if any(count != 2 for count in counts.values()):
        raise ValueError("保存的雙圍令只能同時保留兩支或同時停用兩支。")
    return state
