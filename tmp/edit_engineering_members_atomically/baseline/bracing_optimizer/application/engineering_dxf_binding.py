"""Stage known Project bindings without rewriting immutable DXF source IDs."""

import copy


def stage_engineering_dxf_binding(state, plan, *, binding_changed: bool):
    if not binding_changed and not plan.rename:
        return state
    staged = copy.deepcopy(state)
    if not isinstance(staged, dict):
        return staged
    if plan.rename:
        table, old, new = plan.rename
        converted = staged.get("converted", {})
        if isinstance(converted, dict) and table in ("struts", "braces"):
            records = converted.get(table, [])
            if not isinstance(records, list):
                raise ValueError(f"無法確認 DXF converted.{table} binding 格式")
            matches = [row for row in records if isinstance(row, dict)
                       and str(row.get("project_id", "")).strip().casefold() == old.casefold()]
            if len(matches) > 1:
                raise ValueError("DXF project_id binding 不唯一；改名未提交。")
            if old.casefold() != new.casefold() and any(
                isinstance(row, dict) and str(row.get("project_id", "")).strip().casefold() == new.casefold()
                for row in records
            ):
                raise ValueError("DXF project_id 目標引用衝突；改名未提交。")
            for row in matches:
                row["project_id"] = new
    if binding_changed:
        staged["project_binding_stale"] = True
        staged["project_binding_stale_reason"] = f"{plan.request.table} 工程資訊已修改"
    return staged
