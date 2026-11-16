"""Design settings use the same history/pending policy as engineering edits."""
from __future__ import annotations
import copy
from dataclasses import replace

from .history_input_changes import stage_history_input_change
from .project_data import ProjectDataModel
from .project_results import ProjectResultModel
from .result_validation import semantic_input, validation_proof
from bracing_optimizer.domain.member_design import MemberDesignSettings, ZoneForms


def _form_rename_comparison(before: ProjectDataModel, after: ProjectDataModel) -> ProjectDataModel | None:
    """Prove a complete ID/reference substitution, without weakening global signatures."""
    previous, current = before.support_design_settings, after.support_design_settings
    if previous is None or current is None or len(previous.forms) != len(current.forms):
        return None
    mapping = {old.id: new.id for old, new in zip(previous.forms, current.forms)}
    if all(old == new for old, new in mapping.items()):
        return None
    # Ordering is only a candidate bijection. Require the entire catalog and
    # engineering input to agree after that substitution, not just material names.
    if isinstance(previous, MemberDesignSettings) and isinstance(current, MemberDesignSettings):
        renamed = replace(previous,
            forms=tuple(replace(form, id=mapping[form.id]) for form in previous.forms),
            zones=tuple(replace(zone, form_ids=ZoneForms(**{role: mapping[form_id] if form_id is not None else None
                                                          for role, form_id in zone.form_ids.items()})) for zone in previous.zones),
            beam_settings=tuple(replace(beam, form_id=mapping[beam.form_id]) if beam.form_id is not None else beam
                                for beam in previous.beam_settings))
    elif type(previous) is type(current):
        renamed = replace(previous,
            forms=tuple(replace(form, id=mapping[form.id]) for form in previous.forms),
            zones=tuple(replace(zone, form_id=mapping[zone.form_id]) if zone.form_id is not None else zone
                        for zone in previous.zones))
    else:
        return None
    if renamed != current:
        return None
    aligned = copy.deepcopy(before)
    aligned.support_design_settings = renamed
    return aligned if semantic_input(aligned) == semantic_input(after) else None


def stage_design_result_changes(
    before: ProjectDataModel, after: ProjectDataModel, source: ProjectResultModel,
) -> tuple[ProjectResultModel, tuple[str, ...]]:
    comparison = _form_rename_comparison(before, after)
    if comparison is not None:
        source = copy.deepcopy(source)
        history = source.enable_history()
        validation = history.current_validation
        if validation.get("proof") == validation_proof(before, history):
            validation["proof"] = validation_proof(after, history)
            history.replace_validation(validation)
        elif (validation["combination"]["state"] != "pending"
              or any(value["state"] != "pending" for value in validation["plans"].values())):
            source.mark_validation_pending()
    staged, statuses, _removed = stage_history_input_change(before, after, source, comparison_before=comparison)
    return staged, statuses
