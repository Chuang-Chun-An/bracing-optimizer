from __future__ import annotations

import hashlib
import math
import unittest
from dataclasses import replace
from unittest.mock import patch

from dxf_import.elevation_context import ElevationContext
from dxf_import.importer import DXFImporter, Y1A_LAYER_MAPPING
from dxf_import.models import DXFImportError
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.source_exclusion import canonical_source_identity
from dxf_import.waler_identity import waler_subject_identity
from dxf_import.waler_split import (
    protected_corner_relation_evidence,
    staged_corner_relation_evidence,
    validate_split_distance,
)
from dxf_import.waler_split_replay import replay_waler_splits
from tests.sample_dxf_assets import Y1A_DXF_PATH
from tests.test_dxf_member_elevations import workflow
from tests.test_dxf_waler_contact_adjustment import _result as contact_result
from tests.test_dxf_waler_contact_face_recognition import _internal_layer_roles


def shared_source_corner_workflow():
    baseline = replace(
        contact_result(),
        source_fingerprint="FP",
        elevation_context=ElevationContext(fresh=True),
    )
    session = workflow(baseline)
    current = session.world_result
    first_corner = current.corner_braces[0]
    first_connection = current.corner_brace_connections[0]
    second_corner = replace(
        first_corner,
        id="CB2",
        start=(5500.0, 0.0),
        end=(5000.0, 500.25),
        world_start=(5500.0, 0.0),
        world_end=(5000.0, 500.25),
        local_start=(5500.0, 0.0),
        local_end=(5000.0, 500.25),
        reference_point=(5250.0, 250.125),
        world_reference_point=(5250.0, 250.125),
        local_reference_point=(5250.0, 250.125),
    )
    second_connection = replace(
        first_connection,
        corner_brace_id="CB2",
        baseline_waler_attachment=(5500.0, 0.0),
        baseline_strut_attachment=(5000.0, 500.25),
        strut_hole_station_mm=500.25,
        fixed_length_mm=math.dist((5500.0, 0.0), (5000.0, 500.25)),
        baseline_waler_station_mm=5500.0,
    )
    shared = replace(
        current,
        corner_braces=(first_corner, second_corner),
        corner_brace_connections=(first_connection, second_connection),
    )
    # Keep the already-reconciled shared elevation owner.  The fixture changes
    # only the committed CornerBrace relations under test.
    session.world_result = shared
    session.result = shared
    return session


class SharedSourceCornerRelationTests(unittest.TestCase):
    def test_split_matches_shared_source_relations_by_full_evidence(self):
        session = shared_source_corner_workflow()
        facts = session.waler_split_baseline("W1")
        self.assertEqual(len(facts.required_corners), 2)
        self.assertEqual(len({relation.corner_source_identity for relation in facts.required_corners}), 1)
        self.assertEqual(len({relation.strut_identity for relation in facts.required_corners}), 1)
        self.assertEqual(len({relation.terminal_name for relation in facts.required_corners}), 1)
        self.assertEqual(len({relation.waler_subject for relation in facts.required_corners}), 1)
        self.assertEqual(
            {relation.attachment for relation in facts.required_corners},
            {(4500.0, 0.0), (5500.0, 0.0)},
        )
        self.assertEqual(
            {relation.strut_attachment for relation in facts.required_corners},
            {(5000.0, 500.0), (5000.0, 500.25)},
        )
        self.assertEqual(len({relation.fixed_length_mm for relation in facts.required_corners}), 2)
        self.assertEqual(len({relation.strut_hole_station_mm for relation in facts.required_corners}), 2)

        from dxf_import.waler_split_relations import rebuild_split_relations

        def reversed_connections(*args, **kwargs):
            stage, transfers = rebuild_split_relations(*args, **kwargs)
            return replace(
                stage,
                corner_brace_connections=tuple(reversed(stage.corner_brace_connections)),
            ), transfers

        with patch(
            "dxf_import.waler_split_transaction.rebuild_split_relations",
            side_effect=reversed_connections,
        ):
            plan = session.plan_waler_split("W1", 7000)
        session.commit_waler_split(plan)
        connections = {connection.baseline_waler_attachment: connection for connection in session.world_result.corner_brace_connections}
        self.assertEqual(set(connections), {(4500.0, 0.0), (5500.0, 0.0)})
        self.assertEqual({connection.waler_id for connection in connections.values()}, {"W1A"})
        child = next(waler for waler in session.world_result.walers if waler.id == "W1A")
        self.assertIn(waler_subject_identity(child), plan.post.child_subjects)

    def test_missing_duplicate_wrong_child_and_changed_facts_fail_without_side_effects(self):
        from dxf_import.waler_split_relations import rebuild_split_relations

        def alter(stage, case):
            connections = list(stage.corner_brace_connections)
            target_index = next(
                index
                for index, connection in enumerate(connections)
                if connection.baseline_waler_attachment == (4500.0, 0.0)
            )
            target = connections[target_index]
            if case == "missing":
                del connections[target_index]
            elif case == "duplicate":
                connections.append(replace(target, corner_brace_id="CB2"))
            elif case == "wrong_child":
                connections[target_index] = replace(target, waler_id="W1B")
            elif case == "waler_attachment":
                connections[target_index] = replace(target, baseline_waler_attachment=(4500.25, 0.0))
            elif case == "strut_attachment":
                connections[target_index] = replace(target, baseline_strut_attachment=(5000.0, 500.000001))
            elif case == "fixed_length":
                connections[target_index] = replace(target, fixed_length_mm=target.fixed_length_mm + 1.0)
            elif case == "hole_station":
                connections[target_index] = replace(target, strut_hole_station_mm=target.strut_hole_station_mm + 0.000001)
            else:
                raise AssertionError(case)
            return replace(stage, corner_brace_connections=tuple(connections))

        for case in (
            "missing",
            "duplicate",
            "wrong_child",
            "waler_attachment",
            "strut_attachment",
            "fixed_length",
            "hole_station",
        ):
            with self.subTest(case=case):
                session = shared_source_corner_workflow()
                before_snapshot = session.snapshot
                before_state = session.serialize_review_state()

                def altered_rebuild(*args, **kwargs):
                    stage, transfers = rebuild_split_relations(*args, **kwargs)
                    return alter(stage, case), transfers

                with patch(
                    "dxf_import.waler_split_transaction.rebuild_split_relations",
                    side_effect=altered_rebuild,
                ), self.assertRaises(DXFImportError):
                    session.plan_waler_split("W1", 7000)
                self.assertEqual(session.snapshot, before_snapshot)
                self.assertEqual(session.serialize_review_state(), before_state)

    def test_split_cancel_and_same_fingerprint_replay_share_preservation_semantics(self):
        session = shared_source_corner_workflow()
        baseline = session.world_result
        session.commit_waler_split(session.plan_waler_split("W1", 7000))
        self.assertEqual(
            {(connection.corner_brace_id, connection.waler_id) for connection in session.world_result.corner_brace_connections},
            {("CB1", "W1A"), ("CB2", "W1A")},
        )

        replayed = replay_waler_splits(
            baseline,
            session.waler_splits,
            session._elevation_state(),
            session.importer.tolerances,
        )
        self.assertEqual([operation.status for operation in replayed.waler_splits.operations], ["active"])
        self.assertEqual(
            {(connection.corner_brace_id, connection.waler_id) for connection in replayed.corner_brace_connections},
            {("CB1", "W1A"), ("CB2", "W1A")},
        )

        changed_connection = replace(
            baseline.corner_brace_connections[0],
            fixed_length_mm=baseline.corner_brace_connections[0].fixed_length_mm + 1.0,
        )
        changed_baseline = replace(
            baseline,
            corner_brace_connections=(changed_connection, *baseline.corner_brace_connections[1:]),
        )
        rejected = replay_waler_splits(
            changed_baseline,
            session.waler_splits,
            session._elevation_state(),
            session.importer.tolerances,
        )
        self.assertEqual([operation.status for operation in rejected.waler_splits.operations], ["requires_review"])
        self.assertFalse(any(waler.split_subject is not None for waler in rejected.walers))

        session.commit_cancel_last_waler_split(session.plan_cancel_last_waler_split())
        restored = tuple(
            waler for waler in session.world_result.walers
            if waler_subject_identity(waler) == "waler:H-W1"
        )
        self.assertEqual(len(restored), 1)
        self.assertIsNone(restored[0].split_subject)
        self.assertEqual(
            {connection.baseline_waler_attachment for connection in session.world_result.corner_brace_connections},
            {(4500.0, 0.0), (5500.0, 0.0)},
        )


@unittest.skipUnless(Y1A_DXF_PATH.is_file(), "Y1A DXF test asset unavailable")
class Y1AWalerSplitCornerRelationRegressionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.source_hash = hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest()
        importer = DXFImporter(Y1A_DXF_PATH).read()
        cls.session = DXFReviewWorkflow(importer, Y1A_DXF_PATH)
        cls.session.recognize(_internal_layer_roles(importer, Y1A_LAYER_MAPPING))

    def test_w2_28000_preserves_all_shared_source_corner_relations(self):
        facts = self.session.waler_split_baseline("W2")
        self.assertEqual(len(facts.required_corners), 26)
        self.assertEqual(
            validate_split_distance(facts, 28000, self.session.importer.tolerances.minimum_component_length_mm),
            28000,
        )
        self.assertGreaterEqual(
            min(abs(point.reference.station_mm - 28000) for point in facts.forbidden_points),
            300,
        )

        plan = self.session.plan_waler_split("W2", 28000)
        stage = plan.prepared.world_result
        self.assertEqual(
            {waler.id for waler in stage.walers if waler.split_subject is not None},
            {"W2A", "W2B"},
        )
        corners = {
            member.id: canonical_source_identity("corner_brace", member.source_handles)
            for member in stage.corner_braces
        }
        struts = {
            member.id: canonical_source_identity("strut", member.source_handles)
            for member in stage.struts
        }
        walers = {member.id: member for member in stage.walers}
        current_counts = []
        exact_counts = []
        matched_ids = []
        for relation in facts.required_corners:
            current = tuple(
                connection
                for connection in stage.corner_brace_connections
                if corners.get(connection.corner_brace_id) == relation.corner_source_identity
                and struts.get(connection.strut_id) == relation.strut_identity
            )
            expected = protected_corner_relation_evidence(relation)
            exact = tuple(
                connection
                for connection in current
                if staged_corner_relation_evidence(
                    connection,
                    corner_source_identity=corners[connection.corner_brace_id],
                    strut_identity=struts[connection.strut_id],
                ) == expected
            )
            mappings = tuple(
                transfer
                for transfer in plan.post.transfers
                if transfer.member_identity == relation.strut_identity
                and transfer.terminal_name == relation.terminal_name
                and transfer.old_subject == relation.waler_subject
            )
            self.assertEqual(len(mappings), 1)
            self.assertEqual(len(exact), 1)
            self.assertEqual(waler_subject_identity(walers[exact[0].waler_id]), mappings[0].new_subject)
            current_counts.append(len(current))
            exact_counts.append(len(exact))
            matched_ids.append(exact[0].corner_brace_id)

        self.assertEqual(set(current_counts), {2})
        self.assertEqual(set(exact_counts), {1})
        self.assertEqual(len(matched_ids), 26)
        targets = {
            connection.corner_brace_id: connection.waler_id
            for connection in stage.corner_brace_connections
            if connection.corner_brace_id in {"CB27", "CB28"}
        }
        self.assertEqual(targets, {"CB27": "W2A", "CB28": "W2A"})
        self.assertEqual(hashlib.sha256(Y1A_DXF_PATH.read_bytes()).hexdigest(), self.source_hash)


if __name__ == "__main__":
    unittest.main()
