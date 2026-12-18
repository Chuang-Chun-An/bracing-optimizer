"""Stage E fixture evidence; no product diagnostic ordering policy.

Match complete producer-owned physical subjects across lifecycle operations.
Keep exact sequence assertions for repeated executions of the same operation.
No diagnostic is sorted, collapsed, dropped or paired by a display label.
"""
from dataclasses import dataclass, fields, is_dataclass
from pathlib import Path
import struct
import sys
from unittest.mock import patch

from dxf_import.models import ValidationMessage


def _freeze(value):
    if value is None or type(value) in (str, int, bool):
        return value
    if isinstance(value, float):
        return ("binary64", struct.pack(">d", value).hex())
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value):
        return (type(value).__name__, tuple((f.name, _freeze(getattr(value, f.name))) for f in fields(value)))
    if isinstance(value, dict):
        return tuple((str(k), _freeze(v)) for k, v in value.items())
    if isinstance(value, (tuple, list)):
        return tuple(_freeze(v) for v in value)
    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze(v) for v in value)
    raise TypeError(type(value))


def _physical(value):
    """Exact producer geometry and source scope, with representation IDs separate."""
    body = getattr(value, "corner_brace_body_evidence", None) or getattr(value, "body_geometry_evidence", None)
    if body is None and hasattr(value, "rail_tracks"):
        body = value
    body_support = None
    if body is not None:
        body_support = (body.group_key, body.source_handles, tuple(
            tuple((f.source_handle, _freeze(f.line)) for f in track.fragments)
            for track in body.rail_tracks))
    names = ("group_key", "root_handle", "key", "role", "layer", "source_layer", "source_handles", "handles",
             "start", "end", "world_start", "world_end", "path_points", "world_path", "selected_rail_lines")
    return (tuple((name, _freeze(getattr(value, name))) for name in names if hasattr(value, name)), body_support)


_OWNERS = {
    "_deduplicate_candidates": ("candidate", "duplicate"),
    "_corner_brace_candidates_from_group": ("group",),
    "_corner_brace_candidates_from_evidence": ("group",),
    "_corner_brace_admission_stop_message": ("admission", "body"),
    "_corner_brace_block_lines_skipped_message": ("group",),
    "_refine_corner_brace_axis_intersections": ("candidate",),
    "_characterize_waler_candidate_envelope": ("group", "candidate"),
    "associate_beam": ("component",),
    "connect_components_to_walers": ("member",),
    # Rebuilds the explain-only note on one Brace's own message; the Brace is
    # the producer-owned subject (explain-provisional-waler-brace-endpoints).
    "annotate_brace_elevation_blocks": ("brace",),
    "evaluate_corner_brace_connections": ("corner",),
    "activate_deferred_roots": ("deferred",),
    # The per-root activation was extracted for template trial/fallback. Its
    # actual deferred argument is the same producer-owned record; do not infer
    # it from message text or substitute a caller's role/handle variables.
    "_activate_deferred_root": ("deferred",),
    "route_loose_waler_lines": ("group", "candidate"),
    "_route_component_like_member_block_with": ("group",),
}


@dataclass(frozen=True)
class DiagnosticFact:
    message: ValidationMessage
    producer: str
    owner: tuple
    physical_subject: tuple
    arguments: tuple
    index: int

    @property
    def identity(self):
        # Raw member/display IDs, computed IDs, text and sequence index are
        # content checks, never authority for selecting a counterpart.
        return (self.message.code, self.message.role, self.producer, self.owner, self.physical_subject)

    @property
    def engineering_content(self):
        return (self.message, self.producer, self.owner, self.physical_subject, self.arguments)


class DiagnosticRecorder:
    """One fixture operation scope; observe constructors without changing records."""

    def __enter__(self):
        self._records = {}
        original = ValidationMessage.__init__

        def observe(instance, *args, **kwargs):
            message = instance
            original(message, *args, **kwargs)
            frame = sys._getframe(1)
            while frame is not None and not frame.f_globals.get("__name__", "").startswith("dxf_import."):
                frame = frame.f_back
            if frame is None:
                return
            module, function = frame.f_globals["__name__"], frame.f_code.co_name
            if module == 'dxf_import.corner_brace_activation' and function == 'project_candidates':
                source = frame.f_locals.get('message')
                previous = self._records.get(id(source))
                if previous is not None and previous[0] is source:
                    if (message.code, message.role, message.source_handles) != (source.code, source.role, source.source_handles):
                        raise AssertionError('Consumer projection changed the engineering owner')
                    # The original producer/source object is explicit in the
                    # projection call. Preserve that evidence; the new text is
                    # still compared in full, without parsing a display label.
                    self._records[id(message)] = (message, *previous[1:])
                    return
                # A consumer cannot supply missing producer evidence merely
                # because a role variable is in its local scope.
                return
            subject = tuple((name, _physical(frame.f_locals[name])) for name in _OWNERS.get(function, ())
                            if name in frame.f_locals and is_dataclass(frame.f_locals[name]))
            if not subject:
                # Root/layer diagnostics with no formal member still have
                # explicit producer-owned role and layer; None is not proof.
                subject = tuple((name, _freeze(frame.f_locals[name])) for name in ("role", "layer")
                                if name in frame.f_locals and isinstance(frame.f_locals[name], str))
            wanted = ("id", "signature", "source_keys", "selected_track_ids", "supporting_line_ids",
                      "canonical_direction", "canonical_normal", "midline", "rail_separation_mm",
                      "from_waler", "to_waler", "relationship_assessment", "corner_brace_relationship_assessments")
            if function == "_corner_brace_admission_stop_message":
                admission = frame.f_locals["admission"]
                admission_fields = (
                    "group_key", "source_handles", "relationships", "finite_intersections",
                    "expected_span_mm", "expected_slenderness_ratio", "per_end_extensions_mm",
                    "visible_intervals", "visible_lengths_mm", "visible_threshold_mm", "admitted",
                    "rejection_reasons",
                )
                arguments = (("admission", tuple(
                    (key, _freeze(getattr(admission, key))) for key in admission_fields
                )),)
            else:
                arguments = tuple((name, tuple((key, _freeze(getattr(frame.f_locals[name], key))) for key in wanted
                                                if hasattr(frame.f_locals[name], key)))
                                  for name in _OWNERS.get(function, ()) if name in frame.f_locals)
            owner = (message.role, tuple(message.source_handles))
            self._records[id(message)] = (message, module + "." + function, owner, subject, arguments)

        self._patch = patch.object(ValidationMessage, "__init__", observe)
        self._patch.start()
        return self

    def capture(self, result):
        facts = []
        for index, message in enumerate(result.messages):
            row = self._records.get(id(message))
            if row is None or row[0] is not message or not row[3]:
                producer = row[1] if row is not None and row[0] is message else "<unobserved>"
                raise AssertionError(
                    "Diagnostic lacks an observed structured producer subject: "
                    f"index={index}, code={message.code!r}, role={message.role!r}, "
                    f"source_handles={message.source_handles!r}, producer={producer!r}"
                )
            facts.append(DiagnosticFact(*row, index))
        return tuple(facts)

    def __exit__(self, *exc):
        self._patch.stop()
        self._records.clear()


def assert_same_engineering_diagnostics(before, after):
    """Bijective physical proof comparison, including every occurrence's payload."""
    def index(facts):
        output = {}
        for fact in facts:
            if fact.identity in output:
                raise AssertionError("Nonunique diagnostic subject; refusing ordinal/first-match pairing")
            output[fact.identity] = fact
        return output
    old, new = index(before), index(after)
    if old.keys() != new.keys():
        removed = tuple(sorted(old.keys() - new.keys(), key=repr))
        added = tuple(sorted(new.keys() - old.keys(), key=repr))
        raise AssertionError(
            "Diagnostic subject added, removed, or moved to another owner; "
            f"removed={removed!r}; added={added!r}"
        )
    pairs = []
    for key, fact in old.items():
        other = new[key]
        if fact.engineering_content != other.engineering_content:
            raise AssertionError(
                "Diagnostic engineering content/owner/handles/references changed; "
                f"before={fact.engineering_content!r}; after={other.engineering_content!r}"
            )
        pairs.append((fact.index, other.index))
    return tuple(pairs)


def assert_same_diagnostic_sequence(before, after):
    """Same operation + same inputs: keep complete deterministic ordering coverage."""
    if before != after:
        raise AssertionError("Repeated operation changed exact diagnostic sequence or content")
