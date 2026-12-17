"""Automatic Brace reconnection through the recognition terminal rules.

Change unify-brace-reconnect-rule (user decision 2026-12-17): a formal
reconnection of an automatic Brace (``selection_source`` ``auto`` or the
connection-failed ``unresolved``) uses the same terminal evidence as first
recognition.  Each formal Waler's physical envelope is rebuilt from its
current contact line, width and recognised centre line; the endpoint rules
themselves are the recognition core in ``waler_contact_face`` and are not
duplicated here.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Callable, Sequence

from .geometry import Point, _ordered_line
from .models import Brace, GeometryTolerances, Waler
from .waler_contact_face import (
    BraceTerminalStatus,
    CanonicalWalerContactLine,
    MemberGeometryFacts,
    TerminalIdentityState,
    WalerEnvelopeFacts,
    build_brace_terminal_verdicts_from_contact_lines,
    build_member_terminal_evidence,
)
from .waler_identity import waler_reference_identity, waler_subject_identity

AUTOMATIC_BRACE_SOURCES = frozenset({"auto", "unresolved"})
_AXIS_CANDIDATE = "recognized_axis"
# A contact line farther than this from "centre line ± width/2" was moved
# after recognition (for example by an adopted width); its envelope is then
# not rebuilt and the formal line alone is measured.
FACE_CONSISTENCY_TOLERANCE_MM = 1.0


def is_automatic_brace(brace: Brace) -> bool:
    return brace.selection_source in AUTOMATIC_BRACE_SOURCES


def _waler_line(waler: Waler) -> tuple[Point, Point]:
    return (waler.world_start or waler.start, waler.world_end or waler.end)


def _offset(line: tuple[Point, Point], normal: Point, distance: float) -> tuple[Point, Point]:
    return tuple((x + normal[0] * distance, y + normal[1] * distance) for x, y in line)  # type: ignore[return-value]


def _far_side_normal(line: tuple[Point, Point], centre: tuple[Point, Point]) -> Point | None:
    """Unit normal of ``line`` pointing towards the recognised centre line."""
    (x1, y1), (x2, y2) = line
    length = math.hypot(x2 - x1, y2 - y1)
    if length <= 0.0:
        return None
    normal = (-(y2 - y1) / length, (x2 - x1) / length)
    mid = ((centre[0][0] + centre[1][0]) / 2.0, (centre[0][1] + centre[1][1]) / 2.0)
    side = (mid[0] - x1) * normal[0] + (mid[1] - y1) * normal[1]
    if abs(side) <= 0.0:
        return None
    return normal if side > 0 else (-normal[0], -normal[1])


def _is_body_face(line: tuple[Point, Point], centre: tuple[Point, Point], normal: Point, width: float) -> bool:
    """The contact line must be one face of the recognised body (centre ± width/2)."""
    offsets = [(x - line[0][0]) * normal[0] + (y - line[0][1]) * normal[1] for x, y in centre]
    return all(abs(offset - width / 2.0) <= FACE_CONSISTENCY_TOLERANCE_MM for offset in offsets)


def formal_waler_envelope_facts(walers: Sequence[Waler]) -> tuple[WalerEnvelopeFacts, ...]:
    """Rebuild recognition envelopes from current formal Waler data.

    * double Walers keep their proven physical faces (as the double-Waler
      contact refresh does);
    * an automatic Waler with a unique width and one recognised centre line
      gets two faces: its current contact line and that line moved by the
      width towards the centre line;
    * anything else (manual repair, provisional line, unknown width) is
      measured against its formal line only.
    """
    facts = []
    for waler in walers:
        line = _waler_line(waler)
        identity = waler_subject_identity(waler)
        metadata = waler.double_waler
        if metadata is not None and waler.engineering_line_authority != "manual_repair":
            facts.append(WalerEnvelopeFacts(identity, waler.source_handles, metadata.source_axis,
                                            metadata.outer_faces, waler.source_width, metadata.outer_faces,
                                            split_subject=waler.split_subject, double_waler=metadata))
            continue
        centres = [(item.world_start, item.world_end) for item in waler.line_candidates
                   if item.source == _AXIS_CANDIDATE]
        normal = (_far_side_normal(line, centres[0])
                  if (len(centres) == 1 and waler.source_width_state == "unique" and waler.source_width > 0.0
                      and waler.engineering_line_authority == "automatic")
                  else None)
        if normal is not None and not _is_body_face(line, centres[0], normal, waler.source_width):
            normal = None
        if normal is None:
            facts.append(WalerEnvelopeFacts(identity, waler.source_handles, line, (line,), 0.0, (line,),
                                            split_subject=waler.split_subject, double_waler=metadata))
            continue
        faces = (line, _offset(line, normal, waler.source_width))
        centre = _offset(line, normal, waler.source_width / 2.0)
        facts.append(WalerEnvelopeFacts(identity, waler.source_handles, centre, faces, waler.source_width, faces,
                                        split_subject=waler.split_subject, double_waler=metadata))
    return tuple(facts)


@dataclass(frozen=True)
class AutomaticBraceEndpoint:
    """One uniquely related endpoint, named in the Brace's own orientation."""

    endpoint_name: str
    waler_id: str
    relation_kind: str  # "direct" or "axis_extension"
    waler_source_handles: tuple[str, ...]


@dataclass(frozen=True)
class AutomaticBraceAmbiguity:
    endpoint_name: str
    relation_kind: str
    waler_ids: tuple[str, ...]  # nearest first


@dataclass(frozen=True)
class AutomaticBraceResolution:
    """One Brace's atomic result in the Brace's own start/end orientation."""

    endpoints: tuple[AutomaticBraceEndpoint, ...]
    ambiguities: tuple[AutomaticBraceAmbiguity, ...]
    reason_codes: tuple[str, ...]
    start: Point | None = None
    end: Point | None = None

    @property
    def is_resolved(self) -> bool:
        return self.start is not None and self.end is not None

    def endpoint(self, endpoint_name: str) -> AutomaticBraceEndpoint | None:
        return next((item for item in self.endpoints if item.endpoint_name == endpoint_name), None)


def resolve_automatic_brace(
    brace: Brace,
    walers: Sequence[Waler],
    facts: Sequence[WalerEnvelopeFacts],
    tolerances: GeometryTolerances,
    compatible: Callable[[Waler], bool] | None = None,
) -> AutomaticBraceResolution:
    """Run the recognition terminal core for one Brace against formal Walers.

    ``facts`` come from :func:`formal_waler_envelope_facts` over the same
    ``walers``; ``compatible`` restricts both evidence and contact lines to
    same-elevation Walers, as the current reconnection does.
    """
    by_identity = {waler_subject_identity(waler): waler for waler in walers}
    allowed = {identity for identity, waler in by_identity.items() if compatible is None or compatible(waler)}
    start, end = (brace.world_start or brace.start), (brace.world_end or brace.end)
    member = MemberGeometryFacts("brace", brace.source_handles, (start, end), allow_axis_extension=True)
    topology = build_member_terminal_evidence(
        (member,), tuple(fact for fact in facts if fact.component_key in allowed), tolerances)
    # As recognition (build_brace_terminal_verdicts): only formal contact
    # faces may end a Brace; a provisional face keeps it unresolved.
    lines = tuple(CanonicalWalerContactLine(waler.source_handles, _waler_line(waler), waler.split_subject,
                                            waler.double_waler)
                  for identity, waler in by_identity.items()
                  if identity in allowed and waler.contact_face_state == "formal")
    [verdict] = build_brace_terminal_verdicts_from_contact_lines((member,), topology, lines, tolerances)
    # The core orders the axis; map its terminal names back to this Brace.
    flipped = _ordered_line(start, end)[0] != start
    rename = {"start": "end", "end": "start"} if flipped else {"start": "start", "end": "end"}
    endpoints = []
    for item in topology.unique_evidence:
        waler = by_identity.get(waler_reference_identity(item.waler_source_handles, item.waler_subject))
        if waler is not None:
            endpoints.append(AutomaticBraceEndpoint(rename[item.terminal_name], waler.id, item.relation_kind,
                                                    waler.source_handles))
    # Competing children of one split or double Waler share root handles;
    # their identity comes from the competing evidence, nearest first.
    competing: dict[tuple[str, tuple[str, ...]], list[str]] = {}
    for item in topology.evidence:
        if item.identity_state is TerminalIdentityState.COMPETING:
            waler = by_identity.get(waler_reference_identity(item.waler_source_handles, item.waler_subject))
            if waler is not None:
                competing.setdefault((item.terminal_name, item.waler_source_handles), []).append(waler.id)
    ambiguities = []
    for issue in topology.issues:
        if issue.code not in {"AMBIGUOUS_WALER_CONNECTION", "AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION"}:
            continue
        remaining = {key: list(value) for key, value in competing.items() if key[0] == issue.terminal_name}
        ids = []
        for handles in issue.competing_waler_source_handles:
            pool = remaining.get((issue.terminal_name, tuple(handles)), [])
            ids.append(pool.pop(0) if pool else "/".join(handles))
        ambiguities.append(AutomaticBraceAmbiguity(
            rename[issue.terminal_name],
            "axis_extension" if issue.code == "AMBIGUOUS_BRACE_AXIS_WALER_CONNECTION" else "direct",
            tuple(ids)))
    formal_start = formal_end = None
    if verdict.status is BraceTerminalStatus.RESOLVED:
        points = {rename[name]: point for name, point in verdict.terminal_points}
        formal_start, formal_end = points["start"], points["end"]
    return AutomaticBraceResolution(
        tuple(sorted(endpoints, key=lambda item: item.endpoint_name != "start")),
        tuple(sorted(ambiguities, key=lambda item: item.endpoint_name != "start")),
        verdict.reason_codes, formal_start, formal_end)


__all__ = [
    "AUTOMATIC_BRACE_SOURCES",
    "AutomaticBraceAmbiguity",
    "AutomaticBraceEndpoint",
    "AutomaticBraceResolution",
    "formal_waler_envelope_facts",
    "is_automatic_brace",
    "resolve_automatic_brace",
]
