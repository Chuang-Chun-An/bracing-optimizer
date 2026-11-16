"""Exact member-center elevations and the necessary same-plane condition."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re


MM_PER_METRE = 1000
DEFAULT_NEW_MEMBER_ELEVATION_MM = 0
ELEVATION_CONNECTION_RULE_VERSION = 1
_DECIMAL = re.compile(r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?\Z")


def validate_elevation_mm(value: object) -> int:
    if type(value) is not int:
        raise ValueError("中心高程必須以整數 mm 保存，不接受布林或浮點值。")
    return value


def parse_elevation_m(text: str) -> int | None:
    """Parse metres without rounding; blank is an individual-edit no-op."""
    if not isinstance(text, str):
        raise ValueError("請以數字輸入中心高程（m）。")
    text = text.strip()
    if not text:
        return None
    if not _DECIMAL.fullmatch(text):
        raise ValueError("中心高程須為有限數字（m）。")
    try:
        value = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError("中心高程須為有限數字（m）。") from exc
    sign, digits, exponent = value.as_tuple()
    coefficient = int("".join(map(str, digits)))
    exponent += 3
    if coefficient == 0:
        return 0
    if exponent < 0:
        divisor = 10 ** -exponent
        coefficient, remainder = divmod(coefficient, divisor)
        if remainder:
            raise ValueError("中心高程精度為 0.001 m，不能自動四捨五入。")
    else:
        coefficient *= 10 ** exponent
    return -coefficient if sign else coefficient


def format_elevation_m(value: int | None, *, unset: str = "未設定") -> str:
    if value is None:
        return unset
    value = validate_elevation_mm(value)
    metres, fraction = divmod(abs(value), MM_PER_METRE)
    return f"{'-' if value < 0 else ''}{metres}.{fraction:03d}"


@dataclass(frozen=True)
class MemberElevation:
    """A consumer-facing lookup; None is distinct from actual zero."""

    value_mm: int | None
    requires_review: bool = False
    reason: str = ""
    session_only: bool = False
    unit: str = "mm"

    @property
    def is_set(self) -> bool:
        return self.value_mm is not None and not self.requires_review


def same_member_elevation(first: MemberElevation, second: MemberElevation) -> bool:
    """A necessary condition only; consumers must still check their geometry.

    Missing or review-only readings never authorize a relationship, including
    two missing readings. Invalid persisted values are rejected rather than
    coerced by Python's numeric equality (where True == 1 == 1.0).
    """
    for reading in (first, second):
        if reading.unit != "mm":
            raise ValueError("中心高程比較必須使用整數 mm。")
        if reading.value_mm is not None:
            validate_elevation_mm(reading.value_mm)
    return first.is_set and second.is_set and first.value_mm == second.value_mm
