"""Immutable v2 design settings and identity-based effective design resolution.

This module owns configuration rules only. Membership in a particular Project
or source catalog is validated by the application at its transaction boundary.
"""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from dataclasses import dataclass, replace
from typing import Any, Literal

from .member_elevation import validate_elevation_mm
from .support_design import _fields, _text

MemberRole = Literal["waler", "strut", "brace", "corner_brace", "beam"]
ZoneRole = Literal["waler", "strut", "brace", "corner_brace"]
ZONE_ROLES: tuple[ZoneRole, ...] = ("waler", "strut", "brace", "corner_brace")
MEMBER_ROLES: tuple[MemberRole, ...] = (*ZONE_ROLES, "beam")
MATERIAL_USAGE_BY_ROLE: Mapping[MemberRole, str] = {
    "waler": "圍令", "strut": "支撐", "brace": "斜撐", "corner_brace": "角撐", "beam": "托梁",
}


def _role(value: object, *, zone_only: bool = False) -> None:
    if not isinstance(value, str) or value not in (ZONE_ROLES if zone_only else MEMBER_ROLES):
        raise ValueError(f"不支援的構件種類：{value}")


def _optional_id(value: object, field: str) -> str | None:
    return None if value is None else _text(value, field)


@dataclass(frozen=True)
class MemberForm:
    id: str
    role: MemberRole
    material_spec: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _text(self.id, "型式.id"))
        _role(self.role)
        object.__setattr__(self, "material_spec", _text(self.material_spec, "型式.material_spec", allow_empty=True))


@dataclass(frozen=True)
class ZoneForms(Mapping[str, str | None]):
    """Four immutable slots, including explicit empty slots in the wire format."""

    waler: str | None = None
    strut: str | None = None
    brace: str | None = None
    corner_brace: str | None = None

    def __post_init__(self) -> None:
        for role in ZONE_ROLES:
            object.__setattr__(self, role, _optional_id(getattr(self, role), f"form_ids.{role}"))

    def __getitem__(self, key: str) -> str | None:
        if key not in ZONE_ROLES:
            raise KeyError(key)
        return getattr(self, key)

    def __iter__(self) -> Iterator[str]:
        return iter(ZONE_ROLES)

    def __len__(self) -> int:
        return len(ZONE_ROLES)


@dataclass(frozen=True)
class MemberDesignZone:
    id: str
    name: str
    elevation_mm: int | None = None
    form_ids: ZoneForms = ZoneForms()

    def __post_init__(self) -> None:
        for field in ("id", "name"):
            object.__setattr__(self, field, _text(getattr(self, field), f"分區.{field}"))
        if self.elevation_mm is not None:
            validate_elevation_mm(self.elevation_mm)
        if not isinstance(self.form_ids, ZoneForms):
            raise ValueError("分區.form_ids 必須是不可變的四種類型式槽。")


@dataclass(frozen=True)
class MemberAssignment:
    role: ZoneRole
    member_id: str
    zone_id: str

    def __post_init__(self) -> None:
        _role(self.role, zone_only=True)
        for field in ("member_id", "zone_id"):
            object.__setattr__(self, field, _text(getattr(self, field), f"歸屬.{field}"))


@dataclass(frozen=True)
class BeamDesignSetting:
    member_id: str
    form_id: str | None = None
    elevation_mm: int | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "member_id", _text(self.member_id, "托梁.member_id"))
        object.__setattr__(self, "form_id", _optional_id(self.form_id, "托梁.form_id"))
        if self.elevation_mm is not None:
            validate_elevation_mm(self.elevation_mm)


@dataclass(frozen=True)
class MemberDesignSettings:
    forms: tuple[MemberForm, ...] = ()
    zones: tuple[MemberDesignZone, ...] = ()
    assignments: tuple[MemberAssignment, ...] = ()
    beam_settings: tuple[BeamDesignSetting, ...] = ()

    def __post_init__(self) -> None:
        for field, kind in (("forms", MemberForm), ("zones", MemberDesignZone),
                            ("assignments", MemberAssignment), ("beam_settings", BeamDesignSetting)):
            values = getattr(self, field)
            if not isinstance(values, tuple) or any(not isinstance(item, kind) for item in values):
                raise ValueError(f"{field} 必須是不可變的設定序列。")
        for label, values in (("型式", [f.id for f in self.forms]), ("分區", [z.id for z in self.zones]),
                              ("分區名稱", [z.name.casefold() for z in self.zones]),
                              ("構件歸屬", [(a.role, a.member_id) for a in self.assignments]),
                              ("托梁", [b.member_id for b in self.beam_settings])):
            if len(set(values)) != len(values):
                raise ValueError(f"{label}識別碼重複。")
        forms = {form.id: form for form in self.forms}
        for zone in self.zones:
            for role, form_id in zone.form_ids.items():
                self._validate_form(forms, form_id, role)
        zone_ids = {zone.id for zone in self.zones}
        for assignment in self.assignments:
            if assignment.zone_id not in zone_ids:
                raise ValueError(f"構件 {assignment.member_id} 引用未知分區：{assignment.zone_id}")
        for beam in self.beam_settings:
            self._validate_form(forms, beam.form_id, "beam")
        # Membership is a set of typed references, not a UI row ordering.
        object.__setattr__(self, "assignments", tuple(sorted(self.assignments, key=lambda a: (a.role, a.member_id))))
        object.__setattr__(self, "beam_settings", tuple(sorted(self.beam_settings, key=lambda b: b.member_id)))

    @staticmethod
    def _validate_form(forms: Mapping[str, MemberForm], form_id: str | None, role: str) -> None:
        if form_id is None:
            return
        if form_id not in forms:
            raise ValueError(f"引用未知型式：{form_id}")
        if forms[form_id].role != role:
            raise ValueError(f"型式 {form_id} 的構件種類不符：{role}")

    def to_data(self) -> dict[str, Any]:
        return {
            "format_version": 2,
            "forms": [{"id": f.id, "role": f.role, "material_spec": f.material_spec} for f in self.forms],
            "zones": [{"id": z.id, "name": z.name, "elevation_mm": z.elevation_mm,
                       "form_ids": dict(z.form_ids)} for z in self.zones],
            "assignments": [{"role": a.role, "member_id": a.member_id, "zone_id": a.zone_id}
                            for a in self.assignments],
            "beam_settings": [{"member_id": b.member_id, "form_id": b.form_id, "elevation_mm": b.elevation_mm}
                              for b in self.beam_settings],
        }


def member_settings_from_data(value: object) -> MemberDesignSettings:
    data = _fields(value, {"format_version", "forms", "zones", "assignments", "beam_settings"},
                   "support_design_settings")
    if type(data["format_version"]) is not int or data["format_version"] != 2:
        raise ValueError("不支援的 support_design_settings format_version。")
    for field in ("forms", "zones", "assignments", "beam_settings"):
        if not isinstance(data[field], list):
            raise ValueError(f"support_design_settings.{field} 必須是陣列。")
    forms = tuple(MemberForm(**_fields(item, {"id", "role", "material_spec"}, f"forms[{i}]"))
                  for i, item in enumerate(data["forms"]))
    zones = []
    for i, item in enumerate(data["zones"]):
        zone = dict(_fields(item, {"id", "name", "elevation_mm", "form_ids"}, f"zones[{i}]"))
        zone["form_ids"] = ZoneForms(**_fields(zone["form_ids"], set(ZONE_ROLES), f"zones[{i}].form_ids"))
        zones.append(MemberDesignZone(**zone))
    assignments = tuple(MemberAssignment(**_fields(item, {"role", "member_id", "zone_id"}, f"assignments[{i}]"))
                        for i, item in enumerate(data["assignments"]))
    beams = tuple(BeamDesignSetting(**_fields(item, {"member_id", "form_id", "elevation_mm"}, f"beam_settings[{i}]"))
                  for i, item in enumerate(data["beam_settings"]))
    return MemberDesignSettings(forms, tuple(zones), assignments, beams)


@dataclass(frozen=True)
class ResolvedMemberDesign:
    role: MemberRole
    member_id: str
    zone_id: str | None = None
    zone_name: str = ""
    form_id: str | None = None
    material_spec: str = ""
    elevation_mm: int | None = None

    @property
    def readiness_reason(self) -> str:
        if self.role != "beam" and self.zone_id is None:
            return "尚未指定設計分區"
        if self.elevation_mm is None:
            return "尚未設定中心高程"
        if self.form_id is None:
            return f"尚未指定{MATERIAL_USAGE_BY_ROLE[self.role]}型式"
        return ""


def resolve_member_design(settings: MemberDesignSettings, role: MemberRole, member_id: str) -> ResolvedMemberDesign:
    """Resolve exclusively from v2 authority; an absent assignment stays unset."""
    _role(role)
    member_id = _text(member_id, "構件識別碼")
    zone_id, zone_name, form_id, elevation = None, "", None, None
    if role == "beam":
        beam = next((b for b in settings.beam_settings if b.member_id == member_id), None)
        if beam is not None:
            form_id, elevation = beam.form_id, beam.elevation_mm
    else:
        assignment = next((a for a in settings.assignments if (a.role, a.member_id) == (role, member_id)), None)
        if assignment is not None:
            zone = next(z for z in settings.zones if z.id == assignment.zone_id)
            zone_id, zone_name = zone.id, zone.name
            form_id, elevation = zone.form_ids[role], zone.elevation_mm
    material = next((f.material_spec for f in settings.forms if f.id == form_id), "")
    return ResolvedMemberDesign(role, member_id, zone_id, zone_name, form_id, material, elevation)


def resolve_zone_design(settings: MemberDesignSettings, role: ZoneRole, zone_id: str | None) -> ResolvedMemberDesign:
    """Preview a selected zone's slot without changing any member assignment."""
    _role(role, zone_only=True)
    if zone_id is None:
        return ResolvedMemberDesign(role, "")
    zone = next((zone for zone in settings.zones if zone.id == zone_id), None)
    if zone is None:
        raise ValueError(f"未知設計分區：{zone_id}")
    form_id = zone.form_ids[role]
    material = next((form.material_spec for form in settings.forms if form.id == form_id), "")
    return ResolvedMemberDesign(role, "", zone.id, zone.name, form_id, material, zone.elevation_mm)


def rename_member_form(settings: MemberDesignSettings, old_id: str, new_id: str) -> MemberDesignSettings:
    old_id, new_id = _text(old_id, "原型式識別碼"), _text(new_id, "型式識別碼")
    if not any(f.id == old_id for f in settings.forms):
        raise ValueError(f"未知型式識別碼：{old_id}")
    if old_id == new_id:
        return settings
    if any(f.id == new_id for f in settings.forms):
        raise ValueError(f"型式識別碼重複：{new_id}")
    return replace(settings,
        forms=tuple(replace(f, id=new_id) if f.id == old_id else f for f in settings.forms),
        zones=tuple(replace(z, form_ids=ZoneForms(**{r: new_id if f == old_id else f
                                                   for r, f in z.form_ids.items()})) for z in settings.zones),
        beam_settings=tuple(replace(b, form_id=new_id) if b.form_id == old_id else b for b in settings.beam_settings))


def delete_member_form(settings: MemberDesignSettings, form_id: str) -> MemberDesignSettings:
    form_id = _text(form_id, "型式識別碼")
    if not any(f.id == form_id for f in settings.forms):
        raise ValueError(f"未知型式識別碼：{form_id}")
    if any(form_id in z.form_ids.values() for z in settings.zones) or any(b.form_id == form_id for b in settings.beam_settings):
        raise ValueError(f"型式 {form_id} 仍被引用，不能刪除。")
    return replace(settings, forms=tuple(f for f in settings.forms if f.id != form_id))


def change_member_form(settings: MemberDesignSettings, form_id: str, *, material_spec: str) -> MemberDesignSettings:
    """A form's role is fixed. Only its material can be changed in place."""
    form_id = _text(form_id, "型式識別碼")
    form = next((f for f in settings.forms if f.id == form_id), None)
    if form is None:
        raise ValueError(f"未知型式識別碼：{form_id}")
    updated = replace(form, material_spec=material_spec)
    return settings if updated == form else replace(settings, forms=tuple(updated if f.id == form_id else f for f in settings.forms))


def assign_member_zone(settings: MemberDesignSettings, role: ZoneRole, member_id: str,
                       zone_id: str | None) -> MemberDesignSettings:
    """Move exactly one explicitly selected member; shared partners never follow."""
    _role(role, zone_only=True)
    member_id = _text(member_id, "構件識別碼")
    updated = MemberAssignment(role, member_id, zone_id) if zone_id is not None else None
    assignments = []
    found = False
    for item in settings.assignments:
        if (item.role, item.member_id) == (role, member_id):
            found = True
            if updated is not None:
                assignments.append(updated)
        else:
            assignments.append(item)
    if not found and updated is not None:
        assignments.append(updated)
    return replace(settings, assignments=tuple(assignments))
