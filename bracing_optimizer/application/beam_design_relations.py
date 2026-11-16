"""Read-only Beam relationships derived from current source and Project facts."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from bracing_optimizer.domain.auxiliary_constraints import finite_perpendicular_contact
from bracing_optimizer.domain.member_design import MemberDesignSettings, resolve_member_design
from .engineering_constraint_projection import _axis, project_traced_constraints

if TYPE_CHECKING:
    from .project_data import ProjectDataModel


@dataclass(frozen=True)
class BeamDesignRelation:
    role: Literal["strut", "brace"]
    member_id: str
    zone_id: str | None
    zone_name: str
    beam_elevation_mm: int | None
    member_elevation_mm: int | None
    active: bool
    reason: str = ""


@dataclass(frozen=True)
class BeamDesignRelations:
    member_id: str
    display_id: str
    elevation_mm: int | None
    relations: tuple[BeamDesignRelation, ...] = ()
    reason: str = ""


def beam_design_relations(data: ProjectDataModel) -> tuple[BeamDesignRelations, ...]:
    """Never persist service zones or create constraints from Brace contacts."""
    if not isinstance(data.support_design_settings, MemberDesignSettings):
        return ()
    from .auxiliary_design_members import validate_auxiliary_members
    validate_auxiliary_members(data.auxiliary_design_members, data.engineering_constraint_sources)
    projection = project_traced_constraints(data)
    projected = projection.state
    if projected is None:
        return ()
    sources = {source.key: source for source in projected.sources}
    waler_ids = {str(row.get("WalerID", "")) for row in data.walers}
    summaries = []
    for member in data.auxiliary_design_members.members:
        if member.role != "beam":
            continue
        source = sources[member.source_key]
        relations = []
        for field in projected.fields:
            contributions = [item for item in field.contributions if item.kind == "dxf" and item.source_key == source.key]
            if field.field != "BeamPositions" or not contributions:
                continue
            design = resolve_member_design(data.support_design_settings, "strut", field.host_id)
            contribution = contributions[0]
            relations.append(BeamDesignRelation("strut", field.host_id, design.zone_id, design.zone_name,
                source.elevation_mm, design.elevation_mm, contribution.status == "active", contribution.reason))
        for row in data.braces:
            axis = _axis(row)
            if axis is None or not any(finite_perpendicular_contact(segment, axis) is not None
                                       for segment in zip(source.geometry, source.geometry[1:])):
                continue
            design = resolve_member_design(data.support_design_settings, "brace", str(row["BraceID"]))
            reason = source.disabled_reason
            if not reason and source.kind == 'bim_pair' and source.key not in projection.qualified_beam_sources:
                reason = 'BIM 托梁配對間距、中間柱或正式支撐接觸資格尚未通過。'
            if not reason and any(not row.get(field) or row[field] not in waler_ids for field in ("FromWaler", "ToWaler")):
                reason = "斜撐尚未建立正式端點連接。"
            if not reason and any(resolve_member_design(data.support_design_settings, "waler", str(row[field])).elevation_mm
                                  != design.elevation_mm for field in ("FromWaler", "ToWaler")):
                reason = "斜撐與指定端點圍令的中心高程不同或未設定。"
            if not reason:
                from .elevation_validation import relation_eligible
                if not relation_eligible(data, 'braces', row):
                    reason = '斜撐與指定端點圍令的有限幾何連接尚未通過。'
            if not reason and (source.elevation_mm is None or design.elevation_mm is None):
                reason = "托梁或斜撐中心高程尚未有效設定。"
            if not reason and source.elevation_mm != design.elevation_mm:
                reason = f"托梁高程 {source.elevation_mm} mm 與斜撐 {design.elevation_mm} mm 不同。"
            relations.append(BeamDesignRelation("brace", str(row["BraceID"]), design.zone_id, design.zone_name,
                source.elevation_mm, design.elevation_mm, not reason, reason))
        summaries.append(BeamDesignRelations(member.id, member.display_id, source.elevation_mm, tuple(relations),
                                             "" if relations else "目前沒有可追溯的支撐或斜撐接觸。"))
    return tuple(summaries)
