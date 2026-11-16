import copy
from dataclasses import FrozenInstanceError, replace
import unittest

from bracing_optimizer.domain.member_design import (
    BeamDesignSetting, MemberAssignment, MemberDesignSettings, MemberDesignZone,
    MemberForm, ZoneForms, change_member_form, delete_member_form, resolve_member_design,
)
from bracing_optimizer.domain.member_elevation import parse_elevation_m
from bracing_optimizer.domain.support_design import rename_support_form, settings_from_data


class MemberDesignSettingsTests(unittest.TestCase):
    def setUp(self):
        self.settings = MemberDesignSettings(
            forms=tuple(MemberForm(role, role, role + "材料")
                        for role in ("waler", "strut", "brace", "corner_brace", "beam")),
            zones=(MemberDesignZone("A", "A區", -3500, ZoneForms("waler", "strut", "brace", "corner_brace")),
                   MemberDesignZone("B", "B區", -6500, ZoneForms(strut="strut")),
                   MemberDesignZone("C", "未完成")),
            assignments=tuple(MemberAssignment(role, "1", "A")
                              for role in ("waler", "strut", "brace", "corner_brace"))
                        + (MemberAssignment("strut", "2", "B"),),
            beam_settings=(BeamDesignSetting("1", "beam", -3500),),
        )

    def test_codec_is_strict_independent_and_deeply_immutable(self):
        raw = self.settings.to_data()
        restored = settings_from_data(raw)
        self.assertEqual(restored, self.settings)
        self.assertEqual(copy.deepcopy(restored), self.settings)
        raw["zones"][0]["form_ids"]["waler"] = None
        self.assertEqual(restored.zones[0].form_ids["waler"], "waler")
        with self.assertRaises(FrozenInstanceError):
            restored.zones[0].form_ids.waler = "other"
        for key in ("forms", "zones", "assignments", "beam_settings"):
            bad = self.settings.to_data()
            bad.pop(key)
            with self.subTest(key=key), self.assertRaises(ValueError):
                settings_from_data(bad)
        for bad in (True, 2.0, 3, None):
            with self.subTest(version=bad), self.assertRaises(ValueError):
                settings_from_data({**self.settings.to_data(), "format_version": bad})

    def test_role_materials_and_zone_elevation_share_no_member_id_namespace(self):
        for role in ("waler", "strut", "brace", "corner_brace"):
            resolved = resolve_member_design(self.settings, role, "1")
            self.assertEqual((resolved.material_spec, resolved.elevation_mm), (role + "材料", -3500))
            self.assertEqual(resolved.zone_id, "A")
            self.assertFalse(resolved.readiness_reason)
        beam = resolve_member_design(self.settings, "beam", "1")
        self.assertEqual((beam.zone_id, beam.elevation_mm, beam.material_spec), (None, -3500, "beam材料"))

    def test_shared_form_retains_independent_zone_elevations(self):
        a = resolve_member_design(self.settings, "strut", "1")
        b = resolve_member_design(self.settings, "strut", "2")
        self.assertEqual(a.form_id, b.form_id)
        self.assertEqual(a.material_spec, b.material_spec)
        self.assertEqual((a.elevation_mm, b.elevation_mm), (-3500, -6500))

    def test_incomplete_design_and_blank_material_are_distinct(self):
        settings = MemberDesignSettings(
            forms=(MemberForm("S", "strut"),),
            zones=(MemberDesignZone("A", "A", 0, ZoneForms(strut="S")), MemberDesignZone("B", "B", 0)),
            assignments=(MemberAssignment("strut", "S1", "A"), MemberAssignment("strut", "S2", "B")),
            beam_settings=(BeamDesignSetting("beam"),),
        )
        self.assertFalse(resolve_member_design(settings, "strut", "S1").readiness_reason)
        self.assertIn("型式", resolve_member_design(settings, "strut", "S2").readiness_reason)
        self.assertIn("分區", resolve_member_design(settings, "strut", "S3").readiness_reason)
        self.assertIsNone(resolve_member_design(settings, "strut", "S3").elevation_mm)
        self.assertIsNone(resolve_member_design(settings, "beam", "beam").elevation_mm)
        self.assertEqual(settings_from_data(settings.to_data()), settings)

    def test_elevation_validation_has_exact_existing_mm_policy(self):
        for value in (-3500, 0, 1200, None):
            self.assertEqual(MemberDesignZone("Z", "Z", value).elevation_mm, value)
            self.assertEqual(BeamDesignSetting("B", elevation_mm=value).elevation_mm, value)
        for value in (True, False, 1.0, "0", float("nan"), float("inf")):
            for create in (lambda: MemberDesignZone("Z", "Z", value),
                           lambda: BeamDesignSetting("B", elevation_mm=value)):
                with self.subTest(value=value), self.assertRaises(ValueError):
                    create()
        self.assertEqual(parse_elevation_m("-3.500"), -3500)
        for text in ("0.0001", "NaN", "inf"):
            with self.assertRaises(ValueError):
                parse_elevation_m(text)

    def test_wrong_role_duplicates_and_dangling_references_reject_whole_value(self):
        for make in (
            lambda: replace(self.settings, assignments=self.settings.assignments + (MemberAssignment("strut", "1", "B"),)),
            lambda: MemberAssignment("beam", "1", "A"),
            lambda: replace(self.settings, forms=self.settings.forms + (MemberForm("strut", "beam"),)),
            lambda: replace(self.settings, zones=self.settings.zones + (MemberDesignZone("D", " a區 "),)),
            lambda: replace(self.settings, assignments=(MemberAssignment("strut", "1", "missing"),)),
            lambda: replace(self.settings, zones=(MemberDesignZone("A", "A", form_ids=ZoneForms(waler="strut")),)),
            lambda: replace(self.settings, zones=(MemberDesignZone("A", "A", form_ids=ZoneForms(waler="missing")),)),
            lambda: replace(self.settings, beam_settings=(BeamDesignSetting("1", "strut"),)),
            lambda: replace(self.settings, beam_settings=(BeamDesignSetting("1"), BeamDesignSetting("1"))),
            lambda: MemberDesignSettings(forms=[]),
        ):
            with self.subTest(make=make), self.assertRaises(ValueError):
                make()
        self.assertEqual(self.settings.zones[0].form_ids.waler, "waler")

    def test_rename_is_atomic_for_all_slots_and_beams_and_roundtrip_is_no_change(self):
        for form in self.settings.forms:
            renamed = rename_support_form(self.settings, form.id, " new-id ")
            self.assertEqual(renamed.forms[self.settings.forms.index(form)].id, "new-id")
            if form.role == "beam":
                self.assertEqual(renamed.beam_settings[0].form_id, "new-id")
            else:
                self.assertEqual(renamed.zones[0].form_ids[form.role], "new-id")
            self.assertEqual(rename_support_form(renamed, "new-id", form.id), self.settings)
            self.assertIs(rename_support_form(self.settings, form.id, form.id), self.settings)
        for new_id in ("", "waler"):
            with self.assertRaises(ValueError):
                rename_support_form(self.settings, "strut", new_id)

    def test_referenced_form_delete_and_role_change_are_protected(self):
        for form in self.settings.forms:
            with self.assertRaisesRegex(ValueError, "仍被引用"):
                delete_member_form(self.settings, form.id)
        settings = replace(self.settings, forms=self.settings.forms + (MemberForm("unused", "strut"),))
        self.assertEqual(delete_member_form(settings, "unused"), self.settings)
        with self.assertRaises(ValueError):
            replace(self.settings, forms=tuple(replace(f, role="waler") if f.id == "strut" else f for f in self.settings.forms))
        self.assertIs(change_member_form(self.settings, "strut", material_spec="strut材料"), self.settings)
        self.assertEqual(change_member_form(self.settings, "strut", material_spec="新材料").forms[1].material_spec, "新材料")
