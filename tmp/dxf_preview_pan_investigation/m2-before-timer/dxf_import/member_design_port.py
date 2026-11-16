"""Validate the source side of the one-time, five-role design handoff."""

from __future__ import annotations

from dataclasses import replace

from bracing_optimizer.domain.member_design import MEMBER_ROLES, MemberDesignSettings, resolve_member_design
from .design_zones import design_entries, review_design_from_data
from .member_elevations import MemberElevations
from .validation import build_problem_records, build_review_items


def project_member_design_values(result, review_state):
    state = review_design_from_data(review_state.get("support_design_settings"))
    if not isinstance(state.settings, MemberDesignSettings):
        raise ValueError("Project 與 Review 的設計設定模式不一致。")
    if str(review_state.get("source_fingerprint", "")).strip().upper() != str(result.source_fingerprint).strip().upper():
        raise ValueError("Review 設計設定來源已變更，請重新檢查。")
    entries = design_entries(result, build_review_items(result, build_problem_records(result)), state)
    values = {role: {} for role in MEMBER_ROLES}
    elevations = MemberElevations(review_state.get("center_elevations"))
    elevations.reconcile(result, rebuilt=True)
    for entry in entries:
        if not entry.member_id:
            continue
        if not entry.eligible:
            raise ValueError(f"構件 {entry.member_id} 仍有來源或幾何阻擋，不能交接。")
        reading = elevations.reading(entry.role, entry.member_id)
        design = resolve_member_design(state.settings, entry.role, entry.key)
        if not reading.is_set or reading.session_only or design.elevation_mm is None or reading.value_mm != design.elevation_mm:
            raise ValueError(f"構件 {entry.member_id} 尚未具備有效的分區／托梁中心高程。")
        values[entry.role][entry.key] = entry.member_id
    # Only proven hidden parents and explicitly excluded sources stay in Review
    # history. They have no formal Project member in this conversion.
    excluded = {source.identity for source in result.excluded_sources}
    nonformal = set(result.waler_splits.hidden_subjects)
    nonformal.update(record.identity for record in elevations.records.values() if record.source_identity in excluded)
    assignments = []
    for assignment in state.settings.assignments:
        if assignment.member_id in nonformal:
            continue
        if assignment.member_id not in values[assignment.role]:
            raise ValueError(f"分區來源 {assignment.member_id} 仍待處理，請修正或移出。")
        assignments.append(assignment)
    beams = []
    for beam in state.settings.beam_settings:
        if beam.member_id in nonformal:
            continue
        if beam.member_id not in values["beam"]:
            raise ValueError(f"托梁來源 {beam.member_id} 仍待處理。")
        beams.append(beam)
    return replace(state.settings, assignments=tuple(assignments), beam_settings=tuple(beams)), values
