"""Immutable support design catalog shared by Project and DXF Review."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Any, TYPE_CHECKING

if TYPE_CHECKING:
    from .member_design import MemberDesignSettings


def _text(value: Any, field: str, *, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{field} 必須是{'可留白的' if allow_empty else '非空白'}字串。")
    return value.strip()


def _fields(value: Any, names: set[str], path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or set(value) != names:
        raise ValueError(f"{path} 欄位必須為 {', '.join(sorted(names))}。")
    return value


@dataclass(frozen=True)
class SupportForm:
    id: str
    name: str
    material_spec: str = ""

    def __post_init__(self) -> None:
        for field in ("id", "name", "material_spec"):
            object.__setattr__(self, field, _text(getattr(self, field), f"型式.{field}",
                                                allow_empty=field == "material_spec"))


@dataclass(frozen=True)
class DesignZone:
    id: str
    name: str
    form_id: str | None = None

    def __post_init__(self) -> None:
        for field in ("id", "name"):
            object.__setattr__(self, field, _text(getattr(self, field), f"分區.{field}"))
        if self.form_id is not None:
            object.__setattr__(self, "form_id", _text(self.form_id, "分區.form_id"))


@dataclass(frozen=True)
class SupportDesignSettings:
    forms: tuple[SupportForm, ...] = ()
    zones: tuple[DesignZone, ...] = ()

    def __post_init__(self) -> None:
        for field, kind in (("forms", SupportForm), ("zones", DesignZone)):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(item, kind) for item in values):
                raise ValueError(f"{field} 必須是不可變的設定序列。")
            if len({item.id for item in values}) != len(values):
                raise ValueError(f"{field} 識別碼重複。")
        if len({zone.name.casefold() for zone in self.zones}) != len(self.zones):
            raise ValueError("設計分區名稱不可重複。")
        form_ids = {form.id for form in self.forms}
        for zone in self.zones:
            if zone.form_id is not None and zone.form_id not in form_ids:
                raise ValueError(f"分區 {zone.name} 引用未知型式：{zone.form_id}")

    def to_data(self) -> dict[str, Any]:
        return {"format_version": 1,
                "forms": [{"id": f.id, "name": f.name, "material_spec": f.material_spec}
                          for f in self.forms],
                "zones": [{"id": z.id, "name": z.name, "form_id": z.form_id}
                          for z in self.zones]}


def rename_support_form(
    settings: SupportDesignSettings | MemberDesignSettings, old_id: str, new_id: str,
) -> SupportDesignSettings | MemberDesignSettings:
    """Rename one explicit form and all its references as one immutable value."""
    from .member_design import MemberDesignSettings, rename_member_form
    if isinstance(settings, MemberDesignSettings):
        return rename_member_form(settings, old_id, new_id)
    old_id = _text(old_id, "原型式識別碼")
    new_id = _text(new_id, "型式識別碼")
    if not any(form.id == old_id for form in settings.forms):
        raise ValueError(f"未知型式識別碼：{old_id}")
    if old_id == new_id:
        return settings
    if any(form.id == new_id for form in settings.forms):
        raise ValueError(f"型式識別碼重複：{new_id}")
    return replace(settings,
        forms=tuple(replace(form, id=new_id) if form.id == old_id else form for form in settings.forms),
        zones=tuple(replace(zone, form_id=new_id) if zone.form_id == old_id else zone for zone in settings.zones))


def settings_from_data(value: Any) -> SupportDesignSettings | MemberDesignSettings:
    """Validate a present block; only callers decide whether a block is absent."""
    if isinstance(value, Mapping) and type(value.get("format_version")) is int and value["format_version"] == 2:
        from .member_design import member_settings_from_data
        return member_settings_from_data(value)
    data = _fields(value, {"format_version", "forms", "zones"}, "support_design_settings")
    if type(data["format_version"]) is not int or data["format_version"] != 1:
        raise ValueError("不支援的 support_design_settings format_version。")
    for field in ("forms", "zones"):
        if not isinstance(data[field], list):
            raise ValueError(f"support_design_settings.{field} 必須是陣列。")
    forms = tuple(SupportForm(**_fields(item, {"id", "name", "material_spec"}, f"forms[{i}]"))
                  for i, item in enumerate(data["forms"]))
    zones = tuple(DesignZone(**_fields(item, {"id", "name", "form_id"}, f"zones[{i}]"))
                  for i, item in enumerate(data["zones"]))
    return SupportDesignSettings(forms, zones)


@dataclass(frozen=True)
class ResolvedSupportDesign:
    zone_id: str | None = None
    zone_name: str = ""
    form_id: str | None = None
    form_name: str = ""
    material_spec: str = ""

    @property
    def readiness_reason(self) -> str:
        if self.zone_id is None:
            return "尚未指定設計分區"
        if self.form_id is None:
            return f"設計分區 {self.zone_name} 尚未指定支撐型式"
        return ""


def resolve_design(settings: SupportDesignSettings, zoning: str) -> ResolvedSupportDesign:
    name = _text(zoning, "Zoning", allow_empty=True)
    if not name:
        return ResolvedSupportDesign()
    zone = next((item for item in settings.zones if item.name == name), None)
    if zone is None:
        raise ValueError(f"未知設計分區：{name}")
    if zone.form_id is None:
        return ResolvedSupportDesign(zone.id, zone.name)
    form = next(item for item in settings.forms if item.id == zone.form_id)
    return ResolvedSupportDesign(zone.id, zone.name, form.id, form.name, form.material_spec)
