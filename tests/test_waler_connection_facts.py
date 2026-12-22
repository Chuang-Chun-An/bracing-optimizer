from dataclasses import replace
import unittest

from bracing_optimizer.application.engineering_constraints import (
    AuxiliarySourceFact, ConstraintContribution, ConstraintFieldFact, EngineeringConstraintSources,
)
from bracing_optimizer.application.waler_connection_facts import build_waler_connection_facts
from tests.elevation_fixtures import same_plane_project


def manual_project():
    return same_plane_project(walers=[
        {"WalerID": "W1", "StartX": 0, "StartY": 0, "EndX": 20000, "EndY": 0},
        {"WalerID": "W2", "StartX": 0, "StartY": 10000, "EndX": 20000, "EndY": 10000},
    ], struts=[{"StrutID": "S1", "FromWaler": "W1", "ToWaler": "W2",
                "StartX": 5000, "StartY": 0, "EndX": 5000, "EndY": 10000}])


class WalerConnectionFactsTests(unittest.TestCase):
    def test_inactive_alternative_fields_are_not_extra_pending_attachments(self):
        data = manual_project()
        source = AuxiliarySourceFact('corner_brace:C1', 'corner_brace', -12000,
            ((5000., 0.), (6000., 1000.)), kind='corner')
        active = ConstraintContribution('dxf', source.key, status='active', values=(1000.,))
        diagnostic = replace(active, status='inactive', values=())
        data.engineering_constraint_sources = EngineeringConstraintSources((source,), (
            ConstraintFieldFact('strut', 'S1', 'FromBraceToWalerEndLen', 0., (active,)),
            ConstraintFieldFact('strut', 'S1', 'FromBraceToWalerStartLen', 0., (diagnostic,)),
            ConstraintFieldFact('strut', 'S1', 'ToBraceToWalerStartLen', 0., (diagnostic,)),
            ConstraintFieldFact('strut', 'S1', 'ToBraceToWalerEndLen', 0., (diagnostic,))))
        facts = build_waler_connection_facts(data)
        self.assertEqual(len([r for r in facts['W1'].references if r.role == 'corner_brace']), 1)
        self.assertFalse(facts['W1'].pending)
        self.assertFalse(any(r.role == 'corner_brace' for r in facts['W2'].references))

    def test_manual_project_uses_current_formal_references_without_dxf_or_forbidden_points(self):
        data = manual_project()
        facts = build_waler_connection_facts(data)
        self.assertTrue(all(fact.has_connections and not fact.pending for fact in facts.values()))
        self.assertEqual(facts["W1"].references[0].role, "strut")
        data.struts[0]["FromWaler"] = ""
        self.assertFalse(build_waler_connection_facts(data)["W1"].has_connections)

    def test_ineligible_known_relation_is_pending_not_zero(self):
        data = manual_project()
        data.struts[0]["StartY"] = 999
        fact = build_waler_connection_facts(data)["W1"]
        self.assertTrue(fact.pending)
        self.assertFalse(fact.has_connections)

    def test_brace_uses_atomic_relation_eligibility(self):
        data = manual_project()
        data.replace_table("braces", [{"BraceID": "B1", "FromWaler": "W1", "ToWaler": "W2",
                                     "StartX": 1000, "StartY": 0, "EndX": 6000, "EndY": 9999}])
        self.assertTrue(any(reference.role == "brace" and reference.pending
                            for reference in build_waler_connection_facts(data)["W1"].references))

    def test_corner_provenance_counts_even_when_no_forbidden_station_generated(self):
        data = manual_project()
        source = AuxiliarySourceFact("corner_brace:C1", "corner_brace", -12000,
                                    ((5000., 0.), (6000., 1000.)), kind="corner",
                                    target_strut_id="S1", target_waler_id="W1")
        contribution = ConstraintContribution("source", source.key, status="active", values=())
        record = ConstraintFieldFact("strut", "S1", "FromBraceToWalerEndLen", 0., (contribution,))
        data.engineering_constraint_sources = EngineeringConstraintSources((source,), (record,))
        fact = build_waler_connection_facts(data)["W1"]
        self.assertTrue(any(reference.role == "corner_brace" and not reference.pending for reference in fact.references))
        data.engineering_constraint_sources = replace(data.engineering_constraint_sources, fields=())
        self.assertTrue(build_waler_connection_facts(data)["W1"].pending)

    def test_unresolved_corner_target_stays_pending(self):
        data = manual_project()
        source = AuxiliarySourceFact("corner_brace:C1", "corner_brace", -12000,
                                    ((5000., 0.), (6000., 1000.)), kind="corner",
                                    target_strut_id="S1", target_waler_id="W1", disabled_reason="source changed")
        data.engineering_constraint_sources = EngineeringConstraintSources((source,), ())
        self.assertTrue(build_waler_connection_facts(data)["W1"].pending)


if __name__ == "__main__":
    unittest.main()
