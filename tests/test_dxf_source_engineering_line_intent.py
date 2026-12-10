import unittest

from dxf_import.models import DXFImportResult, SourceManualOverride
from dxf_import.source_exclusion import (
    manual_override_from_mapping,
    replay_manual_overrides,
)


def canonical_row(role="strut", **changes):
    row = {
        "role": role,
        "source_handles": ["b", "A", "a"],
        "geometry_selection_source": "cad_manual",
        "world_start": [0.0, 0.0],
        "world_end": [1000.0, 0.0],
        "source_engineering_line_adopted": True,
    }
    row.update(changes)
    return row


class SourceEngineeringLineIntentTests(unittest.TestCase):
    def test_model_accepts_three_roles_and_normalizes_exact_source(self):
        for role in ("waler", "strut", "brace"):
            with self.subTest(role=role):
                override = manual_override_from_mapping(canonical_row(role))
                self.assertIsNotNone(override)
                self.assertEqual(override.role, role)
                self.assertEqual(override.source_handles, ("A", "B"))
                self.assertIs(override.source_engineering_line_adopted, True)

    def test_model_rejects_non_boolean_or_incomplete_adopted_intent(self):
        with self.assertRaises(ValueError):
            SourceManualOverride(
                "strut", ("A",), geometry_selection_source="cad_manual",
                world_start=(0.0, 0.0), world_end=(1.0, 0.0),
                source_engineering_line_adopted=1,
            )
        invalid_rows = (
            canonical_row(source_engineering_line_adopted=1),
            canonical_row(world_end=None),
            canonical_row(role="column"),
            canonical_row(source_handles=[]),
            canonical_row(geometry_selection_source=""),
        )
        for row in invalid_rows:
            with self.subTest(row=row):
                self.assertIsNone(manual_override_from_mapping(row))

    def test_legacy_waler_normalizes_once_and_conflict_has_no_winner(self):
        legacy = canonical_row("waler")
        legacy.pop("source_engineering_line_adopted")
        legacy["waler_engineering_line_formalized"] = True
        normalized = manual_override_from_mapping(legacy)
        self.assertIsNotNone(normalized)
        self.assertIs(normalized.source_engineering_line_adopted, True)
        self.assertTrue(normalized.waler_engineering_line_formalized)

        same = canonical_row("waler", waler_engineering_line_formalized=True)
        self.assertIsNotNone(manual_override_from_mapping(same))
        conflict = canonical_row("waler", waler_engineering_line_formalized=False)
        self.assertIsNone(manual_override_from_mapping(conflict))
        non_waler_legacy = canonical_row("strut", waler_engineering_line_formalized=True)
        non_waler_legacy.pop("source_engineering_line_adopted")
        normalized = manual_override_from_mapping(non_waler_legacy)
        self.assertIsNotNone(normalized)
        self.assertIsNone(normalized.source_engineering_line_adopted)
        self.assertFalse(normalized.waler_engineering_line_formalized)

    def test_generic_manual_geometry_does_not_become_source_create(self):
        row = canonical_row("strut")
        row.pop("source_engineering_line_adopted")
        override = manual_override_from_mapping(row)
        self.assertIsNotNone(override)
        self.assertIsNone(override.source_engineering_line_adopted)

        current = DXFImportResult(
            source_path="drawing.dxf",
            layer_names=(),
            selected_layers={},
            layer_info=(),
            walers=(),
            struts=(),
            braces=(),
            entity_debug=(),
            messages=(),
            source_entity_counts={},
            source_fingerprint="FACE",
        )
        replayed, report = replay_manual_overrides(current, (override,))
        self.assertEqual(replayed.struts, ())
        self.assertTrue(report.needs_review)


if __name__ == "__main__":
    unittest.main()
