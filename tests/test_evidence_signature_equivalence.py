"""The fast operation-evidence digest equals hashing ``repr(_frozen(value))``."""

from __future__ import annotations

from dataclasses import dataclass, field, is_dataclass
from enum import Enum, IntEnum
import hashlib
from types import MappingProxyType
from typing import NamedTuple
import unittest

import tests.test_double_waler_state as source_fixtures
from dxf_import.models import NOT_OPERATION_EVIDENCE
from dxf_import.pair_settings_transaction import _owned_payload
from dxf_import.waler_pair_permission_context import _frozen, evidence_signature


def reference_signature(value: object) -> str:
    return hashlib.sha256(repr(_frozen(value)).encode("utf-8")).hexdigest()


class Color(Enum):
    RED = "red"
    BLUE = ("b", 2)


class Edge(Enum):
    LIST = [1, 2]
    TUPLE = (1, 2)
    DICT = {"b": 1, "a": 2}
    BYTES = b"x"
    NAN = float("nan")


class Level(IntEnum):
    LOW = 1


class Pair(NamedTuple):
    first: object
    second: object


class Label(str):
    def __repr__(self) -> str:
        return f"Label({str.__repr__(self)})"


@dataclass(frozen=True)
class Leaf:
    name: str
    value: float
    cache: object = field(default=None, metadata={NOT_OPERATION_EVIDENCE: True})


@dataclass
class Node:
    leaves: tuple
    lookup: dict
    tags: frozenset


BOUNDARY_VALUES = (
    None, True, False, 0, -7, 2**70, 0.1, -0.0, 1e-300, "", "a'b\"c\n中文",
    (), (1,), ((),), [], [1, [2, (3,)]], {}, {"b": 1, "a": 2, 3: "x"},
    {("k", 1): {"z": (), "y": [1.5]}}, set(), {3, 1, 2}, frozenset({"b", "a"}),
    Color.RED, Color.BLUE, Edge.LIST, Edge.TUPLE, Edge.DICT, Edge.BYTES, Edge.NAN, Level.LOW, Pair(1, (2,)), Label("x"), {Label("k"): Label("v")},
    MappingProxyType({"m": 1}),
    Leaf("w", 1.25, cache=object()),
    Node((Leaf("a", 0.5), Leaf("b", -1.0)), {"k": Leaf("c", 2.0), "j": None},
         frozenset({("p", 1), ("q", 2)})),
)


class EvidenceSignatureEquivalenceTests(unittest.TestCase):
    def test_boundary_values_match_reference(self):
        for value in BOUNDARY_VALUES:
            with self.subTest(value=repr(value)[:60]):
                self.assertEqual(evidence_signature(value), reference_signature(value))
        self.assertEqual(evidence_signature(BOUNDARY_VALUES), reference_signature(BOUNDARY_VALUES))

    def test_enum_raw_value_is_not_normalized(self):
        # A list-valued and a tuple-valued member must stay distinguishable.
        self.assertNotEqual(evidence_signature(Edge.LIST), evidence_signature(Edge.TUPLE))
        self.assertEqual(evidence_signature(Edge.NAN), reference_signature(Edge.NAN))

    def test_excluded_field_does_not_enter_digest(self):
        self.assertEqual(
            evidence_signature(Leaf("w", 1.0, cache=1)), evidence_signature(Leaf("w", 1.0, cache=2)),
        )
        self.assertNotEqual(evidence_signature(Leaf("w", 1.0)), evidence_signature(Leaf("w", 1.0000000000000002)))

    def test_errors_match_reference(self):
        for value in (float("nan"), float("inf"), (1, float("-inf")), {"k": float("nan")}):
            with self.subTest(value=repr(value)):
                with self.assertRaisesRegex(ValueError, "^Nonfinite operation evidence$"):
                    _frozen(value)
                with self.assertRaisesRegex(ValueError, "^Nonfinite operation evidence$"):
                    evidence_signature(value)
        for value in (object(), (1, b"bytes"), {"k": 1j}):
            with self.subTest(value=repr(value)):
                with self.assertRaises(ValueError) as reference:
                    _frozen(value)
                with self.assertRaises(ValueError) as fast:
                    evidence_signature(value)
                self.assertEqual(str(fast.exception), str(reference.exception))
        # A dataclass type (not an instance) fails the same way in both.
        with self.assertRaises(AttributeError) as reference:
            _frozen(Leaf)
        with self.assertRaises(AttributeError) as fast:
            evidence_signature(Leaf)
        self.assertEqual(str(fast.exception), str(reference.exception))

    def test_live_review_workflow_state_matches_reference(self):
        fixture = source_fixtures.DoubleWalerParentLifecycleTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        workflow = fixture.workflow
        values = {key: (value.__dict__ if hasattr(value, "__dict__") and not is_dataclass(value) else value)
                  for key, value in _owned_payload(workflow).items()}
        payload = (values, str(workflow.file_path), workflow.importer.source_fingerprint,
                   workflow.importer.layer_names, workflow.importer.tolerances)

        self.assertEqual(evidence_signature(payload), reference_signature(payload))
        self.assertEqual(evidence_signature(workflow.world_result), reference_signature(workflow.world_result))


if __name__ == "__main__":
    unittest.main()
