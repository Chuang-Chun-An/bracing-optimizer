"""Importer adapter for proven loose-LINE outcomes; no material or UI rules."""
from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from typing import Mapping, Sequence

from .elevation_context import ElevationContext
from .geometry import _length
from .models import GeometryTolerances, ValidationMessage
from .recognition import _Candidate, _GeometryGroup
from .waler_contact_face import WalerEnvelopeFacts
from .waler_loose_line_recognition import LooseLineSource, recognize_loose_walers


@dataclass(frozen=True)
class LooseLineRoute:
    candidates: tuple[tuple[_GeometryGroup, _Candidate], ...]
    messages: tuple[ValidationMessage, ...]
    debug_details: Mapping[str, str]


def is_top_level_waler_line(group: _GeometryGroup) -> bool:
    return (group.root_entity_type == "LINE" and not group.block_instances
            and len(group.primitives) == 1 and group.primitives[0].entity_type == "LINE")


def route_loose_waler_lines(
    groups: Sequence[_GeometryGroup],
    tolerances: GeometryTolerances,
    context: ElevationContext,
    usage: str,
    *,
    intrinsic_scopes: Mapping[str, str],
    blocked_keys: frozenset[str] = frozenset(),
) -> LooseLineRoute:
    """Retain exact source identity and convert only resolved engineering facts."""
    by_key = {group.key: group for group in groups}

    def compatible(first: _GeometryGroup, second: _GeometryGroup) -> bool:
        owner = context.assembly_owner("waler", first.handles)
        return ((owner is not None and owner == context.assembly_owner("waler", second.handles))
                or context.can_consolidate("waler", first, second))

    sources = tuple(LooseLineSource(
        group.key, tuple(group.primitives[0].points[:2]), tuple(sorted(group.handles)),
        group.layer, usage, intrinsic_scopes.get(group.key, ""),
        allowed_with=frozenset(other.key for other in groups
                               if compatible(group, other)),
    ) for group in groups if group.key not in blocked_keys and len(group.primitives[0].points) >= 2)
    outcome = recognize_loose_walers(sources, tolerances)
    messages = []
    candidates = []
    for source in sources:
        if _length(*source.line) <= 1e-9:
            messages.append(ValidationMessage("critical", "ZERO_LENGTH_COMPONENT", "來源幾何全部為零長度。",
                                             "waler", source.handles))
    for winner in outcome.walers:
        members = tuple(by_key[key] for key in winner.source_keys)
        handles = set().union(*(group.handles for group in members))
        group = _GeometryGroup(
            "+".join(winner.source_keys), "waler", members[0].layer,
            [primitive for member in members for primitive in member.primitives],
            handles, {"LINE"}, [], root_entity_type="LINE", constituent_groups=members,
        )
        frame = winner.pair.frame
        assert frame is not None and winner.pair.width_mm is not None
        # The axis is provisional only. Finalization still selects a physical rail.
        offset = winner.symmetry.axis_offset_mm
        axis = frame.point(frame.start, offset), frame.point(frame.end, offset)
        fact = WalerEnvelopeFacts(
            group.key, tuple(sorted(handles)), axis, winner.outer_rails,
            winner.pair.width_mm,
            tuple(source.line for source in sources if source.key in winner.source_keys),
            provenance_kind=winner.method,
        )
        candidate = _Candidate(
            *axis, winner.method, True, fact.source_width, 0.9, group.layer,
            handles, {"LINE"}, [], set(winner.source_keys), [],
            boundary_lines=fact.outer_faces, recognized_axis=axis,
            waler_envelope_facts=(fact,), waler_source_width_state="unique",
            elevation_sources=tuple(key for member in members
                                    if (key := context.identity("waler", member))),
        )
        candidates.append((group, candidate))
        messages.append(ValidationMessage(
            "info", "WALER_LOOSE_SYMMETRY" if winner.method == "loose_line_symmetry" else "WALER_LOOSE_WIDEST",
            f"散線圍令已選定外緣；寬度 {fact.source_width:.12g} mm；"
            f"maximum matching={winner.symmetry.matched_pair_count}，"
            f"軸上線={len(winner.symmetry.axis_indices)}，支持數={winner.symmetry.support_count}。",
            "waler", fact.source_handles,
        ))
    for problem in outcome.problems:
        handles = tuple(sorted({handle for key in problem.source_keys for handle in by_key[key].handles}))
        reason_labels = {
            "source_integration": "來源／高程不相容",
            "minimum_length": "未達最小構件長度", "zero_length": "零長度",
            "direction": "方向不相容", "endpoint_alignment": "起點或終點投影差超過 5 mm",
            "spacing_variation": "全長間距變化超過 1 mm", "reasonable_width": "外緣寬度不在 250～467 mm",
            "crossing": "外緣相交", "no_common_interval": "無正長共同區間",
            "No second outer rail.": "缺少第二側外緣",
            "Maximum-cardinality matchings have different supported geometric line sets.": "最大匹配產生不同支持線集合",
            "Equally supported axes.": "不同對稱軸有相同最高支持數",
            "Equal widest pairs have different engineering geometry.": "同寬最外緣有多個競爭位置",
            "Source-direct detail evidence belongs to multiple components.": "細部來源同時歸屬多個構件",
        }
        reason = "、".join(reason_labels.get(item, item) for item in problem.reason.split(", "))
        if problem.code == "WALER_LOOSE_UNPAIRED_SOURCE":
            # This source remains unresolved when unrelated sources are removed.
            # Pair-specific rejection measurements live in debug, not a summary
            # assembled from every unrelated LINE in the layer.
            reason = "未找到同來源資格、寬 250～467 mm、兩端差 ≤5 mm、全長間距變化 ≤1 mm 的唯一第二側外緣"
        messages.append(ValidationMessage("error", problem.code,
                                         f"圍令散線尚無唯一合法外緣：{reason}", "waler", handles))
    missing = blocked_keys | {group.key for group in groups if len(group.primitives[0].points) < 2}
    for key in sorted(missing):
        messages.append(ValidationMessage("error", "WALER_LOOSE_SOURCE_AUTHORITY_UNRESOLVED",
                                         "完整來源的既有拓撲／高程權限尚未唯一，禁止以局部散線繞過。",
                                         "waler", tuple(sorted(by_key[key].handles))))
    # Existing source-level failure channel keeps these errors locatable without W* placeholders.
    for key in sorted(set(outcome.unassigned_source_keys) | missing):
        messages.append(ValidationMessage("error", "WALER_RECOGNITION_FAILED",
                                         "此 LINE 尚未歸屬合法圍令；請排除來源或修改 DXF。",
                                         "waler", tuple(sorted(by_key[key].handles))))

    def serial(value):
        if isinstance(value, (set, frozenset)):
            return sorted(value)
        raise TypeError(type(value).__name__)

    # Keep full precision, graph edges and ownership in the existing debug channel.
    details = {}
    for source in sources:
        evidence = {
            "policy": "waler_loose_line_v1", "source_key": source.key,
            "measurements": [asdict(pair) for pair in outcome.measurements
                             if source.key in {pair.first.key, pair.second.key}],
            "hypotheses": [asdict(hypothesis) for hypothesis in outcome.hypotheses
                           if source.key == hypothesis.pair.first.key],
            "competitions": outcome.competition_sets,
            "outcomes": [asdict(winner) for winner in outcome.walers if source.key in winner.source_keys],
            "remaining": outcome.unassigned_source_keys,
        }
        detail = json.dumps(evidence, ensure_ascii=False, default=serial, separators=(",", ":"))
        for handle in source.handles:
            details[handle] = detail
    return LooseLineRoute(tuple(candidates), tuple(messages), details)
