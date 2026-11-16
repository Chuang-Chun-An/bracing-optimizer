"""Stage the unified retain/pending effects of accepted engineering input."""
from __future__ import annotations

import copy
from .engineering_input_editing import PreparedEngineeringEdit
from .history_input_changes import stage_history_input_change


def stage_result_changes(plan, source):
    if not plan.changed:
        return PreparedEngineeringEdit(plan, copy.deepcopy(source), (), ())
    before = plan.original_before if plan.original_before is not None else plan.aligned_before
    staged, statuses, removed = stage_history_input_change(before, plan.project_data, source,
        rename=plan.rename, comparison_before=plan.aligned_before)
    baseline = tuple((key, record.revision, record.calculation_json, record.pieces)
                     for key, record in source.plan_records.items() if any(key == entry[0] for entry in removed))
    return PreparedEngineeringEdit(plan, staged, removed, statuses, baseline)
