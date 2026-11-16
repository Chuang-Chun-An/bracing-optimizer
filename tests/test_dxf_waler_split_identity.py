from __future__ import annotations

import json
import unittest
from dataclasses import replace

from dxf_import.models import ValidationMessage
from dxf_import.review_confirmation import (
    confirm_review_item, review_confirmation_identity, review_confirmation_signature,
    review_item_is_confirmed,
)
from dxf_import.review_workflow import DXFReviewWorkflow
from dxf_import.validation import build_review_items
from dxf_import.waler_identity import WalerSubjectKey, waler_subject_identity
from tests.test_dxf_review_confirmation import _result


class WalerSplitIdentityTests(unittest.TestCase):
    def children(self):
        result = _result()
        first = replace(result.walers[0], id="W1A", split_subject=WalerSubjectKey.fresh("waler:HW"))
        second = replace(first, id="W1B", split_subject=WalerSubjectKey.fresh("waler:HW"))
        return replace(result, walers=(first, second), struts=(), braces=())

    def test_real_handles_shared_but_subjects_unique_and_order_independent(self):
        result = self.children()
        first, second = result.walers
        self.assertEqual(first.source_handles, second.source_handles)
        self.assertNotEqual(waler_subject_identity(first), waler_subject_identity(second))
        self.assertEqual(waler_subject_identity(first), waler_subject_identity(replace(first, id="W99")))
        encoded = json.loads(json.dumps(first.split_subject.identity))
        self.assertEqual(first.split_subject, WalerSubjectKey.parse(encoded))
        items = build_review_items(replace(result, walers=tuple(reversed(result.walers))))
        self.assertEqual({DXFReviewWorkflow.review_item_identity(i) for i in items if i.role == "waler"},
                         {waler_subject_identity(first), waler_subject_identity(second)})

    def test_confirm_one_child_never_confirms_sibling(self):
        result = self.children()
        first, second = [i for i in build_review_items(result) if i.role == "waler"]
        confirmations = confirm_review_item(result, first, {})
        self.assertTrue(review_item_is_confirmed(result, first, confirmations))
        self.assertFalse(review_item_is_confirmed(result, second, confirmations))
        renamed = replace(result, walers=(replace(result.walers[0], id="W99"), result.walers[1]))
        item = next(i for i in build_review_items(renamed) if i.member_id == "W99")
        self.assertEqual(review_confirmation_signature(result, first), review_confirmation_signature(renamed, item))

    def test_uncut_identity_and_invalid_metadata(self):
        result = _result()
        item = next(i for i in build_review_items(result) if i.role == "waler")
        self.assertEqual(review_confirmation_identity(item), "waler:HW")
        with self.assertRaises(ValueError):
            replace(result.walers[0], split_subject=WalerSubjectKey.fresh("waler:OTHER"))
        for identity in ('["waler:HW","split","x"]', '["waler:HW","other","x"]', 'waler:HW', '{}'):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                WalerSubjectKey.parse(identity)

    def test_source_problem_applies_to_both_children(self):
        result = replace(self.children(), messages=(ValidationMessage(
            "error", "ROOT_INTEGRITY", "source problem", role="waler", source_handles=("HW",)),))
        items = [i for i in build_review_items(result) if i.role == "waler"]
        self.assertEqual([i.highest_severity for i in items], ["error", "error"])


if __name__ == "__main__":
    unittest.main()
