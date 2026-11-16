"""Pure schema 4 result migration, before any persistence side effect."""
import copy


def migrate_result_payload(payload):
    from .project_data import ProjectDataModel
    from .project_results import ProjectResultModel
    from .support_design_settings import settings_from_data
    from .result_validation import ensure_validation_fresh
    from .history_input_changes import owners
    from .result_history import ResultHistory
    result = copy.deepcopy(dict(payload))
    data = ProjectDataModel.from_case_data(
        result["input_data"], member_elevations=result.get("member_elevations"),
        engineering_constraint_sources=result.get("engineering_constraint_sources"),
        support_design_settings=settings_from_data(result["support_design_settings"])
            if "support_design_settings" in result else None,
        auxiliary_design_members=result.get("auxiliary_design_members"))
    model = ProjectResultModel.from_payload(result.get("result"))
    model.enable_history()
    ResultHistory.from_data(model._history.to_data(), owners=owners(data))
    ensure_validation_fresh(data, model)
    result["result"] = model.to_payload([])
    return result
