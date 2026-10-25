"""Design settings use the same history/pending policy as engineering edits."""
from __future__ import annotations
from .history_input_changes import stage_history_input_change


def stage_design_result_changes(before, after, source):
    staged, statuses, _removed = stage_history_input_change(before, after, source)
    return staged, statuses
