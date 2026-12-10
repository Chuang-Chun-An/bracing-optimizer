"""Material flange-width parsing and non-blocking design comparison."""

from __future__ import annotations

from dataclasses import dataclass
import math
import re
from typing import Any, Literal

WIDTH_WARNING_TOLERANCE_MM = 1.0
# Compatibility name retained for callers that still describe this as a
# support-only comparison.
SUPPORT_DESIGN_WIDTH_WARNING_TOLERANCE_MM = WIDTH_WARNING_TOLERANCE_MM
_H_SECTION_PATTERN = re.compile(
    r"(?i)\bH\s*[-_]?\s*(\d+(?:\.\d+)?)\s*[x×*]\s*(\d+(?:\.\d+)?)"
)


def section_plan_width_mm(material_spec: Any) -> float | None:
    """Return B from HxB; this is independent of the original drawing width."""
    match = _H_SECTION_PATTERN.search(str(material_spec or "").strip())
    if match is None:
        return None
    width = float(match.group(2))
    return width if math.isfinite(width) and width > 0 else None


def _positive_width(value: Any) -> float | None:
    if isinstance(value, bool):
        return None
    try:
        width = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return width if math.isfinite(width) and width > 0 else None


@dataclass(frozen=True)
class WidthComparison:
    source_width: float | None
    design_width: float | None
    absolute_difference: float | None
    status: Literal["match", "mismatch", "not_comparable"]


def compare_widths(source_width: Any, comparison_width: Any) -> WidthComparison:
    """Compare two positive widths with the shared non-blocking tolerance."""

    source = _positive_width(source_width)
    comparison = _positive_width(comparison_width)
    if source is None or comparison is None:
        return WidthComparison(source, comparison, None, "not_comparable")
    difference = abs(source - comparison)
    return WidthComparison(
        source,
        comparison,
        difference,
        "mismatch" if difference > WIDTH_WARNING_TOLERANCE_MM else "match",
    )


def compare_support_width(source_width: Any, material_spec: str) -> WidthComparison:
    """Compatibility wrapper comparing a drawing width with an H-section B."""

    return compare_widths(source_width, section_plan_width_mm(material_spec))
