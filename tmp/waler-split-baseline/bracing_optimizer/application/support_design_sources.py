"""Read one retained source across containers without choosing another candidate."""

from __future__ import annotations

from collections.abc import Mapping


def source_key(item: Mapping) -> str | None:
    if "retained_design_source" not in item:
        return None
    source = item["retained_design_source"]
    if (item.get("type") != "support" or not isinstance(source, dict)
            or set(source) != {"format_version", "set_id"}
            or type(source["format_version"]) is not int or source["format_version"] != 1
            or not isinstance(source["set_id"], str) or not source["set_id"].strip()):
        raise ValueError("保留設計來源不合法。")
    return source["set_id"]
