from __future__ import annotations

import copy
import json
import unittest
from dataclasses import replace
from uuid import uuid4

from dxf_import.waler_identity import WalerSubjectKey
from dxf_import.waler_split_state import (
    WalerNodeInput, WalerRootEvidence, WalerSplitOperation, WalerSplitState,
)


def split_state() -> WalerSplitState:
    root = "waler:H1"
    children = (WalerSubjectKey.fresh(root), WalerSubjectKey.fresh(root))
    return WalerSplitState(
        operations=(WalerSplitOperation(str(uuid4()), "FP", root, root,
                    tuple(c.node_id for c in children), 8000.0, root, root),),
        roots=(WalerRootEvidence(root, "FP", (0, 0), (20000, 0), "WALER"),),
        node_inputs=(WalerNodeInput(root, (0, 0), (20000, 0)),
                     WalerNodeInput(children[0].identity, (0, 0), (8000, 0)),
                     WalerNodeInput(children[1].identity, (8000, 0), (20000, 0))),
    )


class WalerSplitStateTests(unittest.TestCase):
    def test_optional_legacy_and_json_roundtrip(self):
        self.assertEqual(WalerSplitState.from_dict(None), WalerSplitState())
        state = split_state()
        self.assertEqual(WalerSplitState.from_dict(json.loads(json.dumps(state.to_dict()))), state)
        self.assertEqual(state.active_subjects, frozenset(state.operations[0].children))

    def test_invalid_version_and_numbers_never_default_to_empty(self):
        for version in (True, 2, 1.0, "1", None):
            data = split_state().to_dict()
            data["format_version"] = version
            with self.subTest(version=version), self.assertRaises(ValueError):
                WalerSplitState.from_dict(data)
        for number in (True, float("nan"), float("inf"), -1, 0, 20000):
            data = split_state().to_dict()
            data["operations"][0]["distance_mm"] = number
            with self.subTest(number=number), self.assertRaises(ValueError):
                WalerSplitState.from_dict(data)

    def test_lineage_rejects_duplicates_unknown_parents_wrong_root_and_fingerprint(self):
        original = json.loads(json.dumps(split_state().to_dict()))
        for field, value in (("target_subject", "waler:OTHER"),
                             ("source_fingerprint", "OTHER"),
                             ("root_source_key", "waler:OTHER"),
                             ("parent_input_ref", "wrong"),
                             ("parent_elevation_ref", "wrong")):
            data = copy.deepcopy(original)
            data["operations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                WalerSplitState.from_dict(data)
        data = copy.deepcopy(original)
        data["operations"].append(copy.deepcopy(data["operations"][0]))
        with self.assertRaises(ValueError):
            WalerSplitState.from_dict(data)
        data = copy.deepcopy(original)
        data["operations"][0]["child_node_ids"] = [data["operations"][0]["child_node_ids"][0]] * 2
        with self.assertRaises(ValueError):
            WalerSplitState.from_dict(data)

    def test_recut_only_prefix_leaf_with_fresh_nodes(self):
        state = split_state()
        operation = state.operations[0]
        parent = operation.children[1]
        children = (WalerSubjectKey.fresh(operation.root_source_key), WalerSubjectKey.fresh(operation.root_source_key))
        next_op = replace(operation, operation_id=str(uuid4()), target_subject=parent,
                          parent_input_ref=parent, parent_elevation_ref=parent,
                          distance_mm=5000, child_node_ids=tuple(c.node_id for c in children))
        nested = replace(state, operations=(*state.operations, next_op), node_inputs=(
            *state.node_inputs, WalerNodeInput(children[0].identity, (8000, 0), (13000, 0)),
            WalerNodeInput(children[1].identity, (13000, 0), (20000, 0))))
        self.assertEqual(len(nested.active_subjects), 3)
        with self.assertRaises(ValueError):
            replace(nested, operations=(*nested.operations, replace(next_op, operation_id=str(uuid4()))))


if __name__ == "__main__":
    unittest.main()
