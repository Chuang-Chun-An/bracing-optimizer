import copy
from dataclasses import replace
import unittest

from bracing_optimizer.application.auxiliary_design_members import (
    AuxiliaryDesignMember, AuxiliaryDesignMembers, auxiliary_members_from_data, validate_auxiliary_members,
)
from bracing_optimizer.application.engineering_constraints import AuxiliarySourceFact, EngineeringConstraintSources, validate_constraint_sources


class AuxiliaryDesignMemberTests(unittest.TestCase):
    def setUp(self):
        self.members = AuxiliaryDesignMembers((AuxiliaryDesignMember("stable-beam", "beam", "BM1", "beam:handle"),
            AuxiliaryDesignMember("stable-corner", "corner_brace", "CB1", "corner_brace:handle")))
        self.sources = EngineeringConstraintSources(sources=(
            AuxiliarySourceFact("beam:handle", "beam", None, ((0., 0.), (0., 1000.)), member_id="stable-beam"),
            AuxiliarySourceFact("corner_brace:handle", "corner_brace", None, ((0., 0.), (1000., 1000.)),
                                kind="corner", member_id="stable-corner")), format_version=2)

    def test_identity_has_no_geometry_or_service_zone_copies_and_roundtrips(self):
        self.assertEqual(auxiliary_members_from_data(self.members.to_data()), self.members)
        self.assertEqual(copy.deepcopy(self.members), self.members)
        validate_auxiliary_members(self.members, self.sources)
        self.assertEqual(set(self.members.to_data()["members"][0]), {"id", "role", "display_id", "source_key"})
        self.assertEqual(validate_constraint_sources(self.sources.to_data(), {}), self.sources)

    def test_duplicates_roles_and_source_references_reject(self):
        for make in (
            lambda: AuxiliaryDesignMember("id", "strut", "S1", "strut:handle"),
            lambda: AuxiliaryDesignMembers(self.members.members + (self.members.members[0],)),
            lambda: AuxiliaryDesignMembers(self.members.members + (AuxiliaryDesignMember("other", "beam", "B2", "beam:handle"),)),
            lambda: validate_auxiliary_members(self.members, None),
            lambda: validate_auxiliary_members(self.members, replace(self.sources, sources=self.sources.sources[:1])),
            lambda: validate_auxiliary_members(replace(self.members, members=(replace(self.members.members[0], role="corner_brace"),
                                                                             self.members.members[1])), self.sources),
            lambda: validate_auxiliary_members(replace(self.members, members=(replace(self.members.members[0], id="other"),
                                                                             self.members.members[1])), self.sources),
        ):
            with self.subTest(make=make), self.assertRaises(ValueError):
                make()

    def test_v2_sources_distinguish_unset_from_invalid_and_reject_duplicate_identity(self):
        for value in (True, 0.0, "0", float("inf")):
            data = self.sources.to_data()
            data["sources"][0]["elevation_mm"] = value
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_constraint_sources(data, {})
        data = self.sources.to_data()
        data["sources"][1]["member_id"] = "stable-beam"
        with self.assertRaises(ValueError):
            validate_constraint_sources(data, {})
