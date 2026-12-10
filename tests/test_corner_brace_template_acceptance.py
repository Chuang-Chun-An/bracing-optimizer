"""Approved geometric budgets are verification limits, not source tolerance."""
import math
import unittest
from tests.corner_brace_template_acceptance import within_template_budget


class TemplateAcceptanceTests(unittest.TestCase):
    def test_each_limit_below_equal_and_one_ulp_above(self):
        original = dict(width_mm=0.,axis_lateral_mm=0.,formal_span_mm=0.,
                        contacts_mm=[0.,0.],body_span_mm=0.,relationship_identities_equal=True)
        for field, limit in (('width_mm',.5),('axis_lateral_mm',.5),('formal_span_mm',.5),
                             ('waler_contact',.5),('strut_contact',.5),('body_span_mm',12.)):
            for value, expected in ((math.nextafter(limit,0.),True),(limit,True),
                                    (math.nextafter(limit,math.inf),False)):
                with self.subTest(field=field,value=value):
                    row = {**original,'contacts_mm':[0.,0.]}
                    if field.endswith('_contact'):
                        row['contacts_mm'][0 if field=='waler_contact' else 1] = value
                    else:
                        row[field] = value
                    self.assertEqual(within_template_budget(row),expected)

    def test_missing_relationship_or_nonfinite_measurement_cannot_pass(self):
        row = dict(width_mm=0.,axis_lateral_mm=0.,formal_span_mm=0.,contacts_mm=[0.,0.],
                   body_span_mm=12.,relationship_identities_equal=True)
        for change in ({'contacts_mm':None},{'relationship_identities_equal':False},
                       {'width_mm':math.nan},{'body_span_mm':math.inf},{'formal_span_mm':None}):
            with self.subTest(change=change):
                self.assertFalse(within_template_budget({**row,**change}))
