"""Build neutral settings-dialog inputs from current Project facts."""

import copy

from bracing_optimizer.domain.member_design import MATERIAL_USAGE_BY_ROLE, resolve_member_design
from bracing_optimizer.domain.member_elevation import format_elevation_m
from bracing_optimizer.application.beam_design_relations import beam_design_relations
from bracing_optimizer.application.support_design_settings import source_width_for_strut
from .dialogs.support_design_settings_dialog import DesignDialogBeam, DesignDialogContext, DesignDialogMember


def project_design_dialog_context(data, dxf_state=None) -> DesignDialogContext:
    data.validate_support_design_settings()
    members = []
    for role, rows, field in (("waler", data.walers, "WalerID"), ("strut", data.struts, "StrutID"), ("brace", data.braces, "BraceID")):
        for row in rows:
            identifier = str(row.get(field, "") or "").strip()
            if not identifier:
                continue
            design = resolve_member_design(data.support_design_settings, role, identifier)
            members.append(DesignDialogMember(f"{role}:{identifier}", identifier, design.zone_id,
                source_width=source_width_for_strut(dxf_state, identifier) if role == 'strut' else None,
                shared_group=str(row.get('SharedLayoutGroup', '') or ''), role=role, member_id=identifier))
    for member in data.auxiliary_design_members.members:
        if member.role == 'corner_brace':
            design = resolve_member_design(data.support_design_settings, member.role, member.id)
            members.append(DesignDialogMember('corner_brace:' + member.id, member.display_id, design.zone_id,
                                             role=member.role, member_id=member.id))
    beams = []
    for beam in beam_design_relations(data):
        relations = tuple(f"{'有效' if r.active else '待處理'}｜{MATERIAL_USAGE_BY_ROLE[r.role]} {r.member_id}／"
            f"{r.zone_name or '未分區'}｜托梁 {format_elevation_m(r.beam_elevation_mm)} m／"
            f"對象 {format_elevation_m(r.member_elevation_mm)} m" + (f"｜{r.reason}" if r.reason else '') for r in beam.relations)
        beams.append(DesignDialogBeam(beam.member_id, beam.display_id, relations, reason=beam.reason))
    options = {role: tuple(str(row.get('Spec', '')).strip() for row in data.material_specs
                           if row.get('Usage') == usage and str(row.get('Spec', '')).strip())
               for role, usage in MATERIAL_USAGE_BY_ROLE.items()}
    def preview(settings):
        from bracing_optimizer.application.member_design_projection import apply_design_projection
        staged = copy.deepcopy(data)
        apply_design_projection(staged, settings)
        output = {}
        for beam in beam_design_relations(staged):
            output[beam.member_id] = tuple(f"{'有效' if r.active else '待處理'}｜{MATERIAL_USAGE_BY_ROLE[r.role]} {r.member_id}／"
                f"{r.zone_name or '未分區'}｜托梁 {format_elevation_m(r.beam_elevation_mm)} m／對象 {format_elevation_m(r.member_elevation_mm)} m"
                + (f'｜{r.reason}' if r.reason else '') for r in beam.relations)
        return output
    return DesignDialogContext(data.support_design_settings, tuple(members), options, '目前工程', tuple(beams), beam_relations_preview=preview)
