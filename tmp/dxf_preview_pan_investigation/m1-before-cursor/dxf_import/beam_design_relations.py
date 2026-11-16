"""Read-only current and geometrically locatable pending Beam relationships."""

from bracing_optimizer.domain.member_design import MATERIAL_USAGE_BY_ROLE, resolve_member_design
from bracing_optimizer.domain.member_elevation import format_elevation_m
from .candidate_points import associate_components_to_struts, connect_components_to_walers
from .member_elevations import elevation_identity


def review_beam_relations(workflow) -> dict[str, tuple[str, ...]]:
    result = workflow.world_result
    if result is None:
        return {}
    struts, braces, _messages = connect_components_to_walers(result.struts, result.braces, result.walers, workflow.importer.tolerances)
    _struts, _columns, potential_beams, _associations, _messages = associate_components_to_struts(
        struts, result.columns, result.beams, workflow.importer.tolerances, braces=braces,
        double_support_candidates=result.double_support_candidates, elevation_context=None)
    active_beams = {beam.id: beam for beam in result.beams}
    by_id = {(role, member.id): member for role, members in (('strut', result.struts), ('brace', result.braces)) for member in members}
    output = {}
    for beam in potential_beams:
        key = elevation_identity('beam', beam)
        if key is None:
            continue
        active = active_beams[beam.id]
        current = {('strut', crossing.strut_id) for crossing in active.crossings} | {('brace', contact.brace_id) for contact in active.brace_contacts}
        possible = {('strut', crossing.strut_id) for crossing in beam.crossings} | {('brace', contact.brace_id) for contact in beam.brace_contacts}
        own = resolve_member_design(workflow.support_design_state.settings, 'beam', key)
        lines = []
        for role, identifier in sorted(current | possible):
            member = by_id.get((role, identifier))
            source = elevation_identity(role, member) if member else None
            if source is None:
                continue
            design = resolve_member_design(workflow.support_design_state.settings, role, source)
            valid = (role, identifier) in current
            reason = '' if valid else '中心高程未一致，或目前幾何／配對／來源資格尚未通過'
            lines.append(f"{'有效' if valid else '待處理'}｜{MATERIAL_USAGE_BY_ROLE[role]} {identifier}／{design.zone_name or '未分區'}｜"
                         f"托梁 {format_elevation_m(own.elevation_mm)} m／對象 {format_elevation_m(design.elevation_mm)} m" + (f'｜{reason}' if reason else ''))
        output[key] = tuple(lines)
    return output
