"""Pure DXF source-usage and display projections (not engineering rules)."""

from __future__ import annotations

from typing import Iterable, Mapping


USAGE_LABELS = {
    "waler": "圍令（第一層）",
    "waler_secondary": "圍令（第二層）",
    "strut": "支撐",
    "brace": "斜撐",
    "column": "中間柱",
    "beam": "托梁",
    "corner_brace": "角撐",
    "continuous_wall": "連續壁",
    "auxiliary": "輔助線",
    "ignore": "忽略",
}
WALER_USAGES = ("waler", "waler_secondary")
PREVIEW_DISPLAY_ITEMS = tuple(key for key in USAGE_LABELS if key != "ignore")
ENGINEERING_DISPLAY_ITEMS = frozenset(
    {"waler", "waler_secondary", "strut", "brace", "column", "beam", "corner_brace"}
)

_LAYER_USAGE_KEYWORDS = (
    ("圍令", "waler"),
    ("支撐", "strut"),
    ("斜撐", "brace"),
    ("角撐", "corner_brace"),
    ("中間柱", "column"),
    ("中間樁", "column"),
    ("托梁", "beam"),
    ("托樑", "beam"),
    ("壓梁", "beam"),
    ("壓樑", "beam"),
    ("連續壁", "continuous_wall"),
    ("軸線", "auxiliary"),
    ("輔助線", "auxiliary"),
)


def _infer_layer_usage(
    layer_name: str, keywords: Iterable[tuple[str, str]],
) -> str | None:
    """Resolve literal matches after validating the complete keyword policy."""
    seen: dict[str, str] = {}
    best_rank: tuple[int, int] | None = None
    best_usage: str | None = None
    for keyword, usage in keywords:
        if not keyword or usage not in USAGE_LABELS:
            raise ValueError(f"Invalid layer keyword policy: {keyword!r} -> {usage!r}")
        if keyword in seen and seen[keyword] != usage:
            raise ValueError(f"Layer keyword policy conflict: {keyword!r}")
        seen[keyword] = usage
        start = layer_name.find(keyword)
        if start < 0:
            continue
        rank = (start, -len(keyword))
        if best_rank is None or rank < best_rank:
            best_rank = rank
            best_usage = usage
    return best_usage


def infer_layer_usage(layer_name: str) -> str | None:
    """Suggest an initial usage from the leftmost literal Chinese keyword."""
    return _infer_layer_usage(layer_name, _LAYER_USAGE_KEYWORDS)


def engineering_role(usage: str) -> str:
    """Validate a source usage before projecting to the existing semantic role."""
    if usage not in USAGE_LABELS:
        raise ValueError(f"不支援的圖層用途：{usage}")
    return "waler" if usage in WALER_USAGES else usage


def waler_groups(
    classification: Mapping[str, str],
    source_layers: Iterable[str],
    *,
    legacy_waler: bool = False,
) -> frozenset[int]:
    """Look up all groups; only proven Waler sources with no map use legacy 1."""
    if not classification:
        return frozenset({1}) if legacy_waler else frozenset()
    return frozenset(
        WALER_USAGES.index(usage) + 1
        for layer in source_layers
        if (usage := classification.get(layer)) in WALER_USAGES
    )


def display_key(role: str, source_layer: str, classification: Mapping[str, str]) -> str:
    """Project source usage to a display key without changing canonical role."""
    if role != "waler":
        return role
    groups = waler_groups(classification, (source_layer,), legacy_waler=True)
    return WALER_USAGES[next(iter(groups)) - 1] if groups else "ignore"


def waler_group_label(groups: Iterable[int]) -> str:
    values = frozenset(groups)
    if values == {1, 2}:
        return "圍令（第一層／第二層；涉及多組）"
    return "、".join(USAGE_LABELS[WALER_USAGES[group - 1]] for group in sorted(values))
