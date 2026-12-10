import copy
from dataclasses import FrozenInstanceError
import math
import unittest

from bracing_optimizer.application.project_data import ProjectDataModel, TABLE_COLUMNS
from bracing_optimizer.application.support_design_settings import validate_settings_projection
from bracing_optimizer.domain.support_design import (
    DesignZone, SupportDesignSettings, SupportForm, resolve_design, settings_from_data,
)
from bracing_optimizer.domain.section_width import (
    compare_support_width,
    compare_widths,
    section_plan_width_mm,
)


class SupportDesignSettingsTests(unittest.TestCase):
    def setUp(self):
        self.settings = SupportDesignSettings(
            (SupportForm("T01", "型式一", "H400x200"), SupportForm("T02", "型式一")),
            (DesignZone("Z01", "A區", "T01"), DesignZone("Z02", "B區", "T01"),
             DesignZone("Z03", "C區", "T02"), DesignZone("Z04", "D區")),
        )
        self.specs = [{"Usage": "支撐", "Spec": "H400x200"}]

    def test_multiple_zones_share_one_form_but_duplicate_form_names_stay_distinct(self):
        a = resolve_design(self.settings, "A區")
        b = resolve_design(self.settings, "B區")
        c = resolve_design(self.settings, "C區")
        self.assertEqual(a.form_id, b.form_id)
        self.assertEqual(a.material_spec, "H400x200")
        self.assertEqual(a.form_name, c.form_name)
        self.assertNotEqual(a.form_id, c.form_id)
        self.assertEqual(c.material_spec, "")
        self.assertEqual(c.readiness_reason, "")

    def test_unzoned_unselected_and_blank_material_are_different_readiness_states(self):
        self.assertTrue(resolve_design(self.settings, "").readiness_reason)
        self.assertTrue(resolve_design(self.settings, "D區").readiness_reason)
        self.assertFalse(resolve_design(self.settings, "C區").readiness_reason)
        with self.assertRaisesRegex(ValueError, "未知設計分區"):
            resolve_design(self.settings, "不存在")

    def test_zone_uniqueness_uses_trim_and_casefold(self):
        with self.assertRaisesRegex(ValueError, "重複"):
            SupportDesignSettings(zones=(DesignZone("Z1", " A區 "), DesignZone("Z2", "a區")))

    def test_unknown_reference_and_empty_reference_are_not_unselected(self):
        for value in ("T99", ""):
            with self.subTest(reference=value), self.assertRaises(ValueError):
                SupportDesignSettings(zones=(DesignZone("Z1", "A", value),))
        self.assertIsNone(SupportDesignSettings(zones=(DesignZone("Z1", "A"),)).zones[0].form_id)

    def test_catalog_ids_and_names_must_be_valid(self):
        for make in (
            lambda: SupportForm("", "T"), lambda: SupportForm("T1", " "),
            lambda: DesignZone("", "A"), lambda: DesignZone("Z1", ""),
            lambda: SupportDesignSettings(forms=(SupportForm("T1", "a"), SupportForm("T1", "b"))),
            lambda: SupportDesignSettings(zones=(DesignZone("Z1", "a"), DesignZone("Z1", "b"))),
        ):
            with self.subTest(make=make), self.assertRaises(ValueError):
                make()

    def test_serialization_is_independent_and_immutable(self):
        raw = self.settings.to_data()
        restored = settings_from_data(raw)
        raw["forms"][0]["material_spec"] = "other"
        raw["zones"].clear()
        self.assertEqual(restored, self.settings)
        with self.assertRaises(FrozenInstanceError):
            restored.forms[0].name = "other"
        with self.assertRaises(ValueError):
            SupportDesignSettings(forms=list(restored.forms))

    def test_present_invalid_block_never_falls_back_to_legacy(self):
        for value in (None, {}, [], {**self.settings.to_data(), "format_version": True},
                      {**self.settings.to_data(), "format_version": 2},
                      {**self.settings.to_data(), "format_version": 1.0},
                      {**self.settings.to_data(), "forms": None},
                      {**self.settings.to_data(), "extra": []}):
            with self.subTest(value=value), self.assertRaises(ValueError):
                settings_from_data(value)

    def test_projection_accepts_blank_when_unzoned_or_unselected(self):
        rows = [{"StrutID": "S1", "Zoning": "", "material_spec": ""},
                {"StrutID": "S2", "Zoning": "D區", "material_spec": ""},
                {"StrutID": "S3", "Zoning": "C區", "material_spec": ""}]
        validate_settings_projection(self.settings, rows, self.specs)

    def test_projection_does_not_silently_repair_rows(self):
        rows = [{"StrutID": "S1", "Zoning": "A區", "material_spec": ""}]
        original = copy.deepcopy(rows)
        with self.assertRaisesRegex(ValueError, "S1.*材料投影"):
            validate_settings_projection(self.settings, rows, self.specs)
        self.assertEqual(rows, original)
        with self.assertRaisesRegex(ValueError, "未知支撐材料"):
            validate_settings_projection(self.settings, [], [{"Usage": "圍令", "Spec": "H400x200"}])

    def test_new_project_and_loaded_legacy_are_explicitly_different(self):
        new = ProjectDataModel.new_project()
        legacy = ProjectDataModel.from_case_data({"struts": [{"StrutID": "S1", "Zoning": "自由",
                                                              "material_spec": "legacy"}]})
        from bracing_optimizer.domain.member_design import MemberDesignSettings
        self.assertEqual(new.support_design_settings, MemberDesignSettings())
        self.assertIsNone(legacy.support_design_settings)
        self.assertEqual(legacy.struts[0]["material_spec"], "legacy")
        self.assertEqual(legacy.struts[0]["Zoning"], "自由")
        legacy.validate_support_design_settings()

    def test_clone_and_table_replacement_keep_mode_without_shared_rows(self):
        project = ProjectDataModel.new_project()
        project.replace_table("struts", [{"StrutID": "S1"}])
        cloned = copy.deepcopy(project)
        cloned.struts[0]["StartX"] = 123.
        self.assertNotEqual(project.struts[0]["StartX"], cloned.struts[0]["StartX"])
        cloned.validate_support_design_settings()
        self.assertEqual(cloned.support_design_settings, project.support_design_settings)
        self.assertIsNone(copy.deepcopy(ProjectDataModel()).support_design_settings)

    def test_input_row_contract_does_not_gain_settings_or_membership_copies(self):
        project = ProjectDataModel(struts=[{"StrutID": "S1", "Zoning": "A區", "material_spec": "H400x200"}],
                                   material_specs=self.specs, support_design_settings=self.settings.to_data())
        case = project.to_case_data()
        self.assertEqual(set(case), {"walers", "struts", "braces", "inventory", "material_specs"})
        self.assertEqual(set(case["struts"][0]), set(TABLE_COLUMNS["struts"]))
        self.assertNotIn("member_ids", str(project.support_design_settings.to_data()))
        with self.assertRaises(ValueError):
            ProjectDataModel(struts=[{"Zoning": "A區"}], material_specs=self.specs,
                             support_design_settings=self.settings)


class SupportWidthComparisonTests(unittest.TestCase):
    def test_width_is_b_and_dxf_entry_still_delegates(self):
        from dxf_import.material_recognition import section_plan_width_mm as dxf_width
        for label in ("H400x200", "H400×200", "H-400*200x10x10"):
            with self.subTest(label=label):
                self.assertEqual(section_plan_width_mm(label), 200.)
                self.assertEqual(dxf_width(label), 200.)

    def test_one_mm_is_inclusive_and_raw_difference_is_used(self):
        self.assertEqual(compare_support_width(349., "H400x350").status, "match")
        difference = compare_support_width(348.9, "H400x350")
        self.assertEqual(difference.status, "mismatch")
        self.assertAlmostEqual(difference.absolute_difference, 1.1)
        self.assertEqual(compare_support_width(351., "H400x350").status, "match")
        self.assertEqual(compare_support_width(351.0001, "H400x350").status, "mismatch")

    def test_generic_width_comparison_uses_the_same_boundary(self):
        self.assertEqual(compare_widths(349.0, 350.0).status, "match")
        comparison = compare_widths(348.9, 350.0)
        self.assertEqual(comparison.status, "mismatch")
        self.assertAlmostEqual(comparison.absolute_difference, 1.1)

    def test_generic_width_comparison_rejects_non_positive_or_non_finite_values(self):
        for value in (None, "", 0, -1, math.nan, math.inf, True):
            with self.subTest(value=value):
                self.assertEqual(compare_widths(value, 350.0).status, "not_comparable")
                self.assertEqual(compare_widths(350.0, value).status, "not_comparable")

    def test_missing_or_invalid_width_is_not_comparable(self):
        for value in (None, "", 0, -1, math.nan, math.inf, True):
            with self.subTest(value=value):
                result = compare_support_width(value, "H400x350")
                self.assertEqual(result.status, "not_comparable")
                self.assertIsNone(result.absolute_difference)
        for material in ("", "RC", "H400x0", "H400x" + "9" * 1000):
            with self.subTest(material=material):
                self.assertEqual(compare_support_width(350, material).status, "not_comparable")


if __name__ == "__main__":
    unittest.main()
