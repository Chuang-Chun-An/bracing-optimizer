from __future__ import annotations

from dataclasses import replace
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import ezdxf

from dxf_import.models import (
    DXFImportError,
    DXFImportResult,
    Brace,
    GeometryTolerances,
    Strut,
    StrutTerminalTopology,
    ValidationMessage,
    Waler,
)
from dxf_import.candidate_points import (
    add_cad_candidate_points,
    apply_candidate_point_selection,
)
from dxf_import.waler_engineering_line_repair import (
    WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES,
    formalize_waler_engineering_line,
    replace_waler_engineering_line_diagnostics,
)
from dxf_import.importer import DXFImporter
from dxf_import.validation import build_problem_records, build_review_items
import dxf_import.waler_engineering_line_repair as repair
from dxf_import.recognition import _Candidate, _apply_terminal_resolutions
from dxf_import.waler_contact_face import (
    CanonicalWalerContactLine, build_manual_member_terminal_evidence,
    build_brace_terminal_verdicts_from_contact_lines,
)


def _waler(**changes):
    values = dict(
        id="W14",
        start=(0.0, 0.0),
        end=(1000.0, 0.0),
        source_layer="WALER",
        source_handles=("58d",),
        source_entity_types=("LWPOLYLINE",),
        recognition_method="closed_outline_axis",
        centerline_computed=True,
        source_width=400.0,
        confidence=0.9,
        contact_face_state="provisional",
        source_width_state="unique",
    )
    values.update(changes)
    return Waler(**values)


def _result(waler=None, messages=()):
    return DXFImportResult(
        source_path="Y29.dxf",
        layer_names=("WALER",),
        selected_layers={"waler": ("WALER",)},
        layer_info=(),
        walers=(waler or _waler(),),
        struts=(),
        braces=(),
        entity_debug=(),
        messages=tuple(messages),
        source_entity_counts={},
    )


def _strut(**changes):
    values = dict(
        id="S1",
        start=(500.0, 0.0),
        end=(500.0, 1000.0),
        source_layer="STRUT",
        source_handles=("S-HANDLE",),
        source_entity_types=("LINE",),
        recognition_method="existing_centerline",
        centerline_computed=False,
        source_width=0.0,
        from_waler="W14",
        to_waler="",
        confidence=1.0,
        terminal_topology_authoritative=True,
        terminal_topology=(
            StrutTerminalTopology("start", ("58D",)),
        ),
    )
    values.update(changes)
    return Strut(**values)


def _connected_fixture(*, brace=False):
    member = _strut()
    if brace:
        member = Brace(
            id="B1", start=member.start, end=member.end, source_layer="BRACE",
            source_handles=("B-SOURCE",), source_entity_types=("LINE",),
            recognition_method="existing_centerline", centerline_computed=False,
            source_width=0.0, from_waler="W14", to_waler="", confidence=1.0,
        )
    other = _waler(id="W2", start=(0.0, 1000.0), end=(1000.0, 1000.0),
                   source_handles=("OTHER",), contact_face_state="formal")
    return replace(_result(), walers=(_waler(), other),
                   struts=() if brace else (member,), braces=(member,) if brace else ())


def _producer_failure(result, *, bim=False):
    """Use the actual recognition producer, including its BIM/Brace branches."""
    member = (result.struts or result.braces)[0]
    role = "strut" if result.struts else "brace"
    candidate = _Candidate(
        start=member.start, end=member.end, recognition_method="existing_centerline",
        centerline_computed=False, source_width=0.0, confidence=1.0,
        layer=role.upper(), handles=set(member.source_handles), entity_types={"LINE"},
        block_instances=[], source_keys=set(), warnings=[],
    )
    if bim:
        candidate.selected_waler_source_handles = tuple(w.source_handles for w in result.walers)
    facts = repair._member_facts(result)
    lines = tuple(CanonicalWalerContactLine(w.source_handles, (w.start, w.end))
                  for w in result.walers)
    topology = build_manual_member_terminal_evidence(facts, lines)
    verdicts = ()
    if role == "brace":
        # A previous contact outcome shortened this member below the existing
        # minimum; the new manual geometry will instead support its full span.
        previous_faces = tuple(CanonicalWalerContactLine(
            w.source_handles, ((0.0, y), (1000.0, y)),
        ) for w, y in zip(result.walers, (400.0, 450.0)))
        verdicts = build_brace_terminal_verdicts_from_contact_lines(facts, topology, previous_faces)
    messages = _apply_terminal_resolutions(
        {role: [candidate]}, (), topology.unique_evidence, GeometryTolerances(), verdicts,
    )
    return next(m for m in messages if m.code in {
        "WALER_CONTACT_FINALIZE_FAILED", "BIM_BLOCK_WALER_FINALIZE_FAILED",
    })


def _adopt(result, **kwargs):
    return formalize_waler_engineering_line(
        result, ("58D",), (0.0, 0.0), (1000.0, 0.0),
        input_kind=kwargs.pop("input_kind", "manual_candidate_points"), **kwargs,
    )


def _write_natural_dxf(source: Path) -> None:
    doc = ezdxf.new("R2010")
    for layer in ("WALER", "STRUT"):
        doc.layers.add(layer)
    space = doc.modelspace()
    for y in (0, 3000, -3000):
        space.add_lwpolyline(
            [(0, y), (4000, y), (4000, y + 350), (0, y + 350)],
            close=True, dxfattribs={"layer": "WALER"},
        )
    for start, end in (
        ((1000, 175), (1000, 3175)), ((2000, -2825), (2000, 175)),
    ):
        space.add_line(start, end, dxfattribs={"layer": "STRUT"})
    doc.saveas(source)


class WalerEngineeringLineRepairTests(unittest.TestCase):
    def test_producer_strut_bim_and_brace_failures_are_replaced(self):
        for brace, bim in ((False, False), (False, True), (True, False)):
            with self.subTest(brace=brace, bim=bim):
                original = _connected_fixture(brace=brace)
                old = _producer_failure(original, bim=bim)
                original = replace(original, messages=(old,))
                rebuilt = _adopt(original)
                self.assertNotIn(old, rebuilt.messages)
                self.assertTrue(rebuilt.can_import)
                member = (rebuilt.struts or rebuilt.braces)[0]
                self.assertEqual((member.from_waler, member.to_waler), ("W14", "W2"))

    def test_complete_invalid_replaces_old_reason_and_keeps_manual_waler(self):
        for condition in ("provisional", "missing", "competition", "short"):
            with self.subTest(condition=condition):
                original = _connected_fixture()
                old = _producer_failure(original)
                target, other = original.walers
                if condition == "provisional":
                    other = replace(other, contact_face_state="provisional")
                elif condition == "missing":
                    other = replace(other, start=(0.0, 2000.0), end=(1000.0, 2000.0),
                                    world_start=(0.0, 2000.0), world_end=(1000.0, 2000.0))
                elif condition == "short":
                    other = replace(other, start=(0.0, 50.0), end=(1000.0, 50.0),
                                    world_start=(0.0, 50.0), world_end=(1000.0, 50.0))
                    original = replace(original, struts=(_strut(end=(500.0, 50.0)),))
                walers = (target, other)
                if condition == "competition":
                    walers += (replace(target, id="W3", source_handles=("COMPETITOR",),
                                       contact_face_state="formal"),)
                original = replace(original, walers=walers, messages=(old,))
                rebuilt = _adopt(original)
                self.assertNotIn(old, rebuilt.messages)
                self.assertFalse(rebuilt.can_import)
                self.assertEqual(rebuilt.walers[0].engineering_line_authority, "manual_repair")
                self.assertTrue(any(m.severity == "error" and m.role == "strut"
                                    for m in rebuilt.messages))
                if condition in {"provisional", "short"}:
                    self.assertEqual((rebuilt.struts[0].from_waler, rebuilt.struts[0].to_waler),
                                     ("W14", "W2"))
                if condition == "provisional":
                    self.assertIn("WALER_CONTACT_FACE_UNRESOLVED", {m.code for m in rebuilt.messages})

    def test_nonreplaceable_finalization_messages_preserve_every_field(self):
        original = _connected_fixture()
        old = _producer_failure(original)
        second = _strut(id="S2", start=(600.0, 0.0), end=(600.0, 1000.0),
                        source_handles=("S2-HANDLE",))
        cases = (
            replace(old, role="waler", source_handles=("58D",)),
            replace(old, role="", source_handles=()),
            replace(old, code="UNKNOWN_FINALIZATION_FAMILY"),
            replace(old, source_handles=()),
            replace(old, source_handles=("UNRELATED",)),
            replace(old, source_handles=("S-HANDLE", "S2-HANDLE")),
            replace(old, source_handles=("S-HANDLE", "UNKNOWN-CONTEXT")),
            replace(old, member_ids=("UNRELATED-DISPLAY-ID",)),
        )
        for message in cases:
            with self.subTest(message=message):
                rebuilt = _adopt(replace(original, struts=(original.struts[0], second),
                                         messages=(old, message)))
                self.assertNotIn(old, rebuilt.messages)
                self.assertTrue(any(m is message for m in rebuilt.messages))
                self.assertFalse(rebuilt.can_import)

    def test_full_normalized_source_and_known_context_required(self):
        original = _connected_fixture()
        member = replace(original.struts[0], source_handles=("PART-A", "PART-B"))
        complete = ValidationMessage("error", "WALER_CONTACT_FINALIZE_FAILED", "legacy",
                                     "strut", (" part-b ", "part-a", "58d"))
        partial = replace(complete, source_handles=("PART-A",), member_ids=("S1",))
        rebuilt = _adopt(replace(original, struts=(member,), messages=(complete, partial)))
        self.assertNotIn(complete, rebuilt.messages)
        self.assertTrue(any(m is partial for m in rebuilt.messages))

    def test_missing_assessment_never_authorizes_partial_result(self):
        original = _connected_fixture()
        old = _producer_failure(original)
        members = tuple(_strut(id=f"S{i}", start=(x, 0.0), end=(x, 1000.0),
                               source_handles=(f"MEMBER-{i}",))
                        for i, x in enumerate((300.0, 500.0, 700.0), 1))
        original = replace(original, struts=members, messages=tuple(
            replace(old, source_handles=member.source_handles) for member in members
        ))
        third_failure = original.messages[2]
        assess = repair._assess_current_member
        seen = []
        def incomplete(*args):
            if args[1].id == "S3":
                return None
            outcome = assess(*args)
            seen.append(outcome.key)
            return outcome
        with patch.object(repair, "_assess_current_member", side_effect=incomplete):
            with self.assertRaises(DXFImportError):
                _adopt(original)
        self.assertEqual(len(seen), 2)
        self.assertEqual(original.walers[0].contact_face_state, "provisional")
        self.assertIs(original.messages[2], third_failure)

    def test_current_identity_collision_and_incomplete_brace_verdict_reject(self):
        original = _connected_fixture()
        with self.assertRaises(DXFImportError):
            _adopt(replace(original, struts=(original.struts[0],
                                            replace(original.struts[0], id="S2"))))
        original = _connected_fixture(brace=True)
        with patch.object(repair, "build_brace_terminal_verdicts_from_contact_lines", return_value=()):
            with self.assertRaises(DXFImportError):
                _adopt(original)

    def test_brace_current_failure_reason_is_not_replaced_by_generic_ids(self):
        original = _connected_fixture(brace=True)
        old = _producer_failure(original)
        original = replace(original, messages=(old,), walers=(original.walers[0],
                            replace(original.walers[1], contact_face_state="provisional")))
        rebuilt = _adopt(original)
        self.assertNotIn(old, rebuilt.messages)
        self.assertIn("WALER_CONTACT_FACE_UNRESOLVED", {m.code for m in rebuilt.messages})
        self.assertFalse(rebuilt.can_import)

    def test_elevation_incompatible_terminal_remains_blocking(self):
        from dxf_import.elevation_context import ElevationContext
        from dxf_import.member_elevations import MemberElevations
        original = _connected_fixture()
        old = _producer_failure(original)
        elevations = MemberElevations()
        elevations.reconcile(original)
        elevations.set_individual("waler", "W2", "1.0")
        original = replace(original, messages=(old,), elevation_context=ElevationContext(
            records=tuple(elevations.records.values()), fresh=True,
        ))
        rebuilt = _adopt(original)
        self.assertNotIn(old, rebuilt.messages)
        self.assertFalse(rebuilt.can_import)
        self.assertEqual(rebuilt.struts[0].to_waler, "")
        self.assertIn("STRUT_ONE_END_NOT_CONNECTED", {m.code for m in rebuilt.messages})

    def test_formal_finite_line_outside_member_does_not_clear_current_blocker(self):
        original = _connected_fixture()
        old = _producer_failure(original)
        rebuilt = formalize_waler_engineering_line(
            replace(original, messages=(old,)), ("58D",), (0.0, 0.0), (150.0, 0.0),
            input_kind="cad_manual",
        )
        self.assertNotIn(old, rebuilt.messages)
        self.assertFalse(rebuilt.can_import)
        self.assertEqual(rebuilt.struts[0].from_waler, "")

    def test_inconsistent_brace_verdict_is_integrity_failure(self):
        original = _connected_fixture(brace=True)
        build = repair.build_brace_terminal_verdicts_from_contact_lines
        def partial(*args):
            return tuple(replace(v, terminal_points=()) for v in build(*args))
        with patch.object(repair, "build_brace_terminal_verdicts_from_contact_lines", side_effect=partial):
            with self.assertRaises(DXFImportError):
                _adopt(original)

    def test_natural_dxf_finalization_errors_follow_current_connections(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "formalization.dxf"
            _write_natural_dxf(source)
            original = DXFImporter(source).read().convert(
                layer_roles={"WALER": "waler", "STRUT": "strut"}
            )
        target = next(w for w in original.walers if w.contact_face_state == "provisional")
        old = tuple(m for m in original.messages if m.role == "strut"
                    and m.code == "WALER_CONTACT_FINALIZE_FAILED")
        self.assertEqual(len(old), 2)
        for message in old:
            self.assertEqual(sum(s.source_handles == message.source_handles
                                 for s in original.struts), 1)
        rebuilt = formalize_waler_engineering_line(
            original, target.source_handles, (0.0, 175.0), (4000.0, 175.0),
            input_kind="manual_candidate_points",
        )
        formal = {w.id for w in rebuilt.walers if w.has_formal_contact_face}
        for member in rebuilt.struts:
            self.assertIn(member.from_waler, formal)
            self.assertIn(member.to_waler, formal)
            self.assertNotEqual(member.from_waler, member.to_waler)
            self.assertTrue(member.terminal_topology_authoritative)
            self.assertEqual(len(member.terminal_topology), 2)
            self.assertTrue(all(not row.reason_code for row in member.terminal_topology))
        self.assertTrue(any(
            (a.world_start, a.world_end, a.from_waler, a.to_waler)
            != (b.world_start, b.world_end, b.from_waler, b.to_waler)
            for a, b in zip(original.struts, rebuilt.struts)
        ))
        self.assertFalse(any(m in rebuilt.messages for m in old))
        records = build_problem_records(rebuilt)
        items = build_review_items(rebuilt, records)
        self.assertFalse(any(r.code == "WALER_CONTACT_FINALIZE_FAILED" for r in records))
        self.assertTrue(items)
        self.assertTrue(rebuilt.can_import)
        adopted = next(w for w in rebuilt.walers if w.id == target.id)
        self.assertEqual(adopted.engineering_line_authority, "manual_repair")
        review = next(r for r in rebuilt.waler_contact_reviews if r.waler_id == target.id)
        self.assertIsNone(review.support_normal_world)
        from dxf_import.waler_contact_adjustment import plan_waler_contact_adjustment
        adjustment = plan_waler_contact_adjustment(
            rebuilt, target.id, original_backfill_mm=0, adopted_backfill_mm=50,
            original_waler_width_mm=350, adopted_waler_width_mm=350,
        )
        self.assertFalse(adjustment.can_apply)
        self.assertIn("WALER_SUPPORT_SIDE_UNKNOWN", {m.code for m in adjustment.messages})

    def test_generic_candidate_apply_reconnects_ids_but_keeps_stale_structured_topology(self):
        stale = (
            StrutTerminalTopology(
                "start",
                reason_code="AMBIGUOUS_WALER_CONNECTION",
                competing_waler_source_handles=(("OLD-A",), ("OLD-B",)),
            ),
        )
        original = replace(
            _result(),
            struts=(_strut(terminal_topology=stale),),
        )
        staged, start_id, end_id = add_cad_candidate_points(
            original,
            "W14",
            (0.0, 100.0),
            (1000.0, 100.0),
        )

        selected = apply_candidate_point_selection(
            staged,
            "W14",
            start_id,
            end_id,
        )

        self.assertEqual(selected.struts[0].from_waler, "W14")
        self.assertEqual(selected.struts[0].terminal_topology, stale)
        self.assertTrue(selected.struts[0].terminal_topology_authoritative)

    def test_manual_formalization_rebuilds_affected_topology_and_preserves_unrelated(self):
        stale = (
            StrutTerminalTopology(
                "start",
                reason_code="AMBIGUOUS_WALER_CONNECTION",
                competing_waler_source_handles=(("OLD-A",), ("OLD-B",)),
            ),
        )
        unrelated_topology = (StrutTerminalTopology("end", ("UNRELATED",)),)
        affected = _strut(terminal_topology=stale)
        unrelated = _strut(
            id="S2",
            start=(2000.0, 500.0),
            end=(2000.0, 1500.0),
            source_handles=("S2-HANDLE",),
            from_waler="",
            terminal_topology=unrelated_topology,
        )
        original = replace(_result(), struts=(affected, unrelated))

        rebuilt = formalize_waler_engineering_line(
            original,
            ("58D",),
            (0.0, 100.0),
            (1000.0, 100.0),
            input_kind="cad_manual",
        )

        self.assertEqual(rebuilt.struts[0].world_start, (500.0, 100.0))
        self.assertEqual(
            rebuilt.struts[0].terminal_topology,
            (StrutTerminalTopology("start", ("58D",)),),
        )
        self.assertEqual(rebuilt.struts[1].terminal_topology, unrelated_topology)
        self.assertTrue(rebuilt.struts[1].terminal_topology_authoritative)

    def test_candidate_and_cad_lines_share_formalization_semantics(self):
        outcomes = {}
        for input_kind in ("manual_candidate_points", "cad_manual"):
            with self.subTest(input_kind=input_kind):
                staged = formalize_waler_engineering_line(
                    replace(_result(), struts=(_strut(),)),
                    ("58D",),
                    (20.0, 30.0),
                    (1020.0, 30.0),
                    input_kind=input_kind,
                    selected_candidate_id="line_1",
                )

                repaired = staged.walers[0]
                self.assertEqual(repaired.world_start, (20.0, 30.0))
                self.assertEqual(repaired.world_end, (1020.0, 30.0))
                self.assertEqual(repaired.contact_face_state, "formal")
                self.assertEqual(repaired.engineering_line_authority, "manual_repair")
                self.assertEqual(repaired.selection_source, input_kind)
                self.assertEqual(
                    staged.waler_contact_reviews[0].baseline_contact_start,
                    (20.0, 30.0),
                )
                outcomes[input_kind] = staged

        candidate = outcomes["manual_candidate_points"]
        cad = outcomes["cad_manual"]
        self.assertEqual(candidate.struts[0].terminal_topology, cad.struts[0].terminal_topology)
        self.assertEqual(
            (candidate.struts[0].from_waler, candidate.struts[0].to_waler),
            (cad.struts[0].from_waler, cad.struts[0].to_waler),
        )
        self.assertEqual(
            {
                message.code
                for message in candidate.messages
                if message.code not in {"MANUAL_POINT_SELECTION", "CAD_MANUAL_LINE_SELECTION"}
            },
            {
                message.code
                for message in cad.messages
                if message.code not in {"MANUAL_POINT_SELECTION", "CAD_MANUAL_LINE_SELECTION"}
            },
        )
        self.assertEqual(candidate.can_import, cad.can_import)
        self.assertEqual(
            candidate.waler_contact_reviews[0].support_normal_world,
            cad.waler_contact_reviews[0].support_normal_world,
        )

    def test_line_need_not_match_envelope_or_differ_from_provisional_axis(self):
        staged = formalize_waler_engineering_line(
            _result(),
            ("58D",),
            (0.0, 0.0),
            (1000.0, 0.0),
            input_kind="manual_candidate_points",
        )

        self.assertEqual(staged.walers[0].world_start, (0.0, 0.0))
        self.assertEqual(staged.walers[0].engineering_line_authority, "manual_repair")

    def test_manual_formal_waler_can_be_atomically_replaced(self):
        first = formalize_waler_engineering_line(
            _result(),
            ("58D",),
            (0.0, 50.0),
            (1000.0, 50.0),
            input_kind="cad_manual",
        )
        second = formalize_waler_engineering_line(
            first,
            ("58d",),
            (0.0, 75.0),
            (1000.0, 75.0),
            input_kind="cad_manual",
        )

        self.assertEqual(second.walers[0].world_start, (0.0, 75.0))
        self.assertEqual(len(second.walers), 1)

    def test_ineligible_or_invalid_input_leaves_original_unchanged(self):
        original = _result(
            _waler(contact_face_state="formal", engineering_line_authority="automatic")
        )
        for start, end in (
            ((0.0, 0.0), (1000.0, 0.0)),
            ((math.nan, 0.0), (1000.0, 0.0)),
        ):
            with self.subTest(start=start):
                with self.assertRaises(DXFImportError):
                    formalize_waler_engineering_line(
                        original,
                        ("58D",),
                        start,
                        end,
                        input_kind="cad_manual",
                    )
                self.assertEqual(original.walers[0].engineering_line_authority, "automatic")

    def test_only_exact_identity_allowlisted_diagnostics_are_removed(self):
        messages = [
            ValidationMessage("error", code, code, "waler", ("58d",))
            for code in WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES
        ]
        preserved = (
            ValidationMessage(
                "error",
                next(iter(WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES)),
                "owner plus display-only candidate must not exact-match",
                "waler",
                ("58D", "CANDIDATE"),
            ),
            ValidationMessage(
                "error", "WALER_ENVELOPE_AMBIGUOUS", "composite", "waler", ("58D", "AA")
            ),
            ValidationMessage(
                "error", "WALER_CONTACT_FACE_UNRESOLVED", "other", "waler", ("59A",)
            ),
            ValidationMessage(
                "warning", "WALER_SOURCE_OVERLAP", "overlap", "waler", ("58D",)
            ),
            ValidationMessage(
                "error", "WALER_OVERLAP_COMPETITION", "competition", "waler", ("58D",)
            ),
            ValidationMessage(
                "error", "AMBIGUOUS_WALER_CONNECTION", "connection", "strut", ("58D",)
            ),
        )

        surviving_messages = replace_waler_engineering_line_diagnostics(
            (*messages, *preserved),
            ("58D",),
        )

        surviving = {(item.code, item.message) for item in surviving_messages}
        for item in preserved:
            self.assertIn((item.code, item.message), surviving)
        self.assertFalse(
            any(
                item.code in WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES
                and item.message == item.code
                for item in surviving_messages
            )
        )

    def test_unique_active_waler_subject_disposes_composite_context_for_all_four_codes(self):
        context = ("58D", "S-HANDLE", "B-HANDLE")
        messages = tuple(
            ValidationMessage("error", code, code, "waler", context, ("W14", "S1"))
            for code in WALER_REPAIR_REPLACED_DIAGNOSTIC_CODES
        )
        member_role = ValidationMessage(
            "error",
            "WALER_CONTACT_FACE_UNRESOLVED",
            "member producer",
            "strut",
            context,
            ("S1",),
        )
        other_waler = _waler(id="W15", source_handles=("B-HANDLE",))

        disposed = replace_waler_engineering_line_diagnostics(
            (*messages, member_role),
            ("58D",),
            (_waler(),),
        )
        ambiguous_subject = replace_waler_engineering_line_diagnostics(
            messages,
            ("58D",),
            (_waler(), other_waler),
        )

        self.assertEqual(disposed, (member_role,))
        self.assertEqual(ambiguous_subject, messages)

    def test_surviving_message_fields_are_byte_for_byte_unchanged(self):
        message = ValidationMessage(
            "critical",
            "WALER_CONTACT_FACE_UNRESOLVED",
            "member cause must survive",
            "brace",
            ("58D", "B-HANDLE"),
            ("B7", "W14"),
        )

        result = replace_waler_engineering_line_diagnostics(
            (message,),
            ("58D",),
            (_waler(),),
        )

        self.assertIs(result[0], message)

    def test_current_terminal_ambiguity_commits_manual_line_and_remains_blocking(self):
        competing = _waler(
            id="W15",
            start=(0.0, 100.0),
            end=(1000.0, 100.0),
            world_start=(0.0, 100.0),
            world_end=(1000.0, 100.0),
            source_handles=("OTHER-WALER",),
            contact_face_state="formal",
            engineering_line_authority="automatic",
        )
        overlap = ValidationMessage(
            "error",
            "WALER_OVERLAP_COMPETITION",
            "current overlap remains",
            "waler",
            ("58D", "OTHER-WALER", "S-HANDLE"),
        )
        original = replace(
            _result(messages=(overlap,)),
            walers=(_waler(), competing),
            struts=(_strut(),),
        )

        staged = formalize_waler_engineering_line(
            original,
            ("58D",),
            (0.0, 100.0),
            (1000.0, 100.0),
            input_kind="cad_manual",
        )

        self.assertEqual(staged.walers[0].engineering_line_authority, "manual_repair")
        self.assertFalse(staged.can_import)
        self.assertIn(
            "AMBIGUOUS_WALER_CONNECTION",
            {message.code for message in staged.messages},
        )
        self.assertIn(overlap, staged.messages)
        self.assertEqual(staged.struts[0].from_waler, "")
        self.assertTrue(staged.struts[0].terminal_topology_authoritative)

    def test_affected_member_terminal_message_is_rebuilt_from_current_facts(self):
        stale_member = ValidationMessage(
            "error",
            "WALER_CONTACT_FACE_UNRESOLVED",
            "old selected identity did not intersect provisional axis",
            "strut",
            ("S-HANDLE", "58D"),
        )
        original = replace(
            _result(messages=(stale_member,)),
            struts=(_strut(),),
        )

        staged = formalize_waler_engineering_line(
            original,
            ("58D",),
            (0.0, 100.0),
            (1000.0, 100.0),
            input_kind="cad_manual",
        )

        self.assertNotIn(stale_member, staged.messages)
        self.assertEqual(staged.struts[0].from_waler, "W14")
        self.assertNotIn(
            "WALER_CONTACT_FACE_UNRESOLVED",
            {message.code for message in staged.messages if message.role == "strut"},
        )

    def test_nonunique_width_clears_only_auto_material(self):
        for material_source, expected in (
            ("auto_width", ("", "")),
            ("manual", ("H400", "manual")),
        ):
            with self.subTest(material_source=material_source):
                staged = formalize_waler_engineering_line(
                    _result(
                        _waler(
                            source_width=0.0,
                            source_width_state="ambiguous",
                            material_spec="H400",
                            material_spec_source=material_source,
                        )
                    ),
                    ("58D",),
                    (0.0, 50.0),
                    (1000.0, 50.0),
                    input_kind="cad_manual",
                )
                self.assertEqual(
                    (
                        staged.walers[0].material_spec,
                        staged.walers[0].material_spec_source,
                    ),
                    expected,
                )


if __name__ == "__main__":
    unittest.main()
