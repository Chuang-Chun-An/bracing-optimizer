"""Materialize a proven source decomposition without changing source grouping."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from .double_waler_models import DoubleWalerMember
from .double_waler_recognition import DoubleWalerOutcome, recognize_double_waler
from .models import GeometryTolerances, ValidationMessage
from .recognition import _Candidate, _GeometryGroup
from .waler_contact_face import WalerEnvelopeFacts
from .waler_loose_line_recognition import LooseLineSource


@dataclass(frozen=True)
class DoubleWalerRoute:
    outcome: DoubleWalerOutcome
    candidates: tuple[_Candidate, ...] = ()
    messages: tuple[ValidationMessage, ...] = ()


def prepare_double_waler_group(
    group: _GeometryGroup,
    tolerances: GeometryTolerances,
    usage: str,
    *,
    protected: bool = False,
    reliable_single: bool = False,
    known_members: tuple[DoubleWalerMember, ...] = (),
) -> DoubleWalerRoute:
    """The caller has already proved this exact root/assembly is eligible."""
    handles = tuple(sorted(group.handles))
    known = tuple(member for member in known_members if member.parent_handles == handles and member.usage == usage)
    if (protected and len(known) != 2) or reliable_single or usage not in {"waler", "waler_secondary"}:
        return DoubleWalerRoute(DoubleWalerOutcome(False))
    sources = tuple(LooseLineSource(
        f"{group.key}:{index}", segment, handles, group.layer, usage, group.key,
    ) for index, segment in enumerate(segment for primitive in group.primitives
                                    for segment in primitive.segments()))
    outcome = recognize_double_waler(sources, tolerances)
    if not outcome.accepted:
        return DoubleWalerRoute(outcome)
    # Geometry, real parent and usage determine the assembly, never W*/order.
    signature = (handles, usage, tuple((child.axis, child.outer_faces) for child in outcome.children))
    assembly = hashlib.sha256(json.dumps(signature, separators=(",", ":")).encode()).hexdigest()
    if protected and {member.assembly_key for member in known} != {assembly}:
        return DoubleWalerRoute(DoubleWalerOutcome(True, outcome.width_mm,
            problem_code="DOUBLE_WALER_SOURCE_REQUIRES_REVIEW", reason="Saved source components no longer match."))
    candidates = []
    for slot, child in enumerate(outcome.children):
        member = DoubleWalerMember(assembly, handles, slot, child.axis, child.outer_faces, usage)
        fact = WalerEnvelopeFacts(
            member.subject.identity, handles, child.axis, child.outer_faces,
            child.source_width, tuple(source.line for source in sources
                                      if source.key in child.source_keys),
            provenance_kind="double_waler_symmetry", split_subject=member.subject, double_waler=member,
        )
        candidates.append(_Candidate(
            *child.axis, "double_waler_symmetry", True, child.source_width, 0.9,
            group.layer, set(group.handles), set(group.entity_types), list(group.block_instances),
            {group.key}, [], boundary_lines=child.outer_faces, recognized_axis=child.axis,
            waler_envelope_facts=(fact,), waler_source_width_state="unique",
            split_subject=member.subject, double_waler=member,
        ))
    message = ValidationMessage(
        "info", "DOUBLE_WALER_RECOGNIZED",
        f"來源組寬 {outcome.width_mm:.12g} mm 已辨識兩支圍令；"
        f"各寬 {outcome.children[0].source_width:.12g}／{outcome.children[1].source_width:.12g} mm，"
        f"間隙 {outcome.gap_mm:.12g} mm。", "waler", handles,
    )
    return DoubleWalerRoute(outcome, tuple(candidates), (message,))


def has_reliable_single_authority(candidate: _Candidate | None) -> bool:
    if candidate is None or len(candidate.waler_envelope_facts) != 1:
        return False
    fact = candidate.waler_envelope_facts[0]
    return (candidate.recognition_method in {"closed_outline_axis", "mline_center_path"}
            and fact.has_physical_envelope and not fact.virtual_closures)
