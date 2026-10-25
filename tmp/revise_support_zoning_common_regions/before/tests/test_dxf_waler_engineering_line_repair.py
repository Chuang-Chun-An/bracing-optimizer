from __future__ import annotations

from dataclasses import replace
import math
import unittest

from dxf_import.models import (
    DXFImportError,
    DXFImportResult,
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


class WalerEngineeringLineRepairTests(unittest.TestCase):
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
