"""Known schema 3/4/5 Waler rows gain only the new empty group field."""
from __future__ import annotations

from collections.abc import Mapping
import copy

from .project_data import TABLE_COLUMNS


def adapt_legacy_waler_groups(payload: Mapping) -> dict:
    prepared = copy.deepcopy(dict(payload))
    if type(prepared.get("schema_version")) is not int or prepared["schema_version"] not in (3, 4, 5):
        return prepared
    input_data = prepared.get("input_data")
    rows = input_data.get("walers") if isinstance(input_data, Mapping) else None
    if not isinstance(rows, list):
        return prepared
    original_fields = set(TABLE_COLUMNS["walers"]) - {"SharedLayoutGroup"}
    result = prepared.get("result")
    records = result.get("plan_records", {}) if isinstance(result, Mapping) else {}
    modern_pair = isinstance(records, Mapping) and any(
        isinstance(record, Mapping) and isinstance(record.get("calculation"), Mapping)
        and "shared_layout_candidate" in record["calculation"] for record in records.values())
    review = prepared.get("dxf_import_state")
    modern_pair = modern_pair or isinstance(review, Mapping) and "double_waler_state" in review
    if modern_pair and any(isinstance(row, Mapping) and "SharedLayoutGroup" not in row for row in rows):
        raise ValueError("含新版雙圍令資料的專案缺少正式分組欄位，不能以較舊版本號修補或降版。")
    for row in rows:
        if isinstance(row, dict) and set(row) == original_fields:
            row["SharedLayoutGroup"] = ""
    return prepared
