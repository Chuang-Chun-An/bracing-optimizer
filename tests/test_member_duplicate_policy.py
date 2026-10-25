import math
import unittest

from bracing_optimizer.domain.member_duplicates import lines_duplicate, MemberDuplicatePolicy
from dxf_import.geometry import _angle_difference_deg, _distance, _line_separation, _projection_overlap_ratio, _length


class MemberDuplicatePolicyTests(unittest.TestCase):
    def test_shared_comparator_preserves_original_finite_geometry_boundaries(self):
        policy=MemberDuplicatePolicy()
        def original(first,second):
            if _angle_difference_deg(first,second)>policy.parallel_angle_tolerance_deg:
                return False
            direct=max(_distance(first[0],second[0]),_distance(first[1],second[1]))
            reverse=max(_distance(first[0],second[1]),_distance(first[1],second[0]))
            return min(direct,reverse)<=policy.duplicate_tolerance_mm or (
                _line_separation(first,second)<=policy.duplicate_tolerance_mm
                and _projection_overlap_ratio(first,second)>=.95
                and abs(_length(*first)-_length(*second))<=max(policy.endpoint_tolerance_mm,
                    max(_length(*first),_length(*second))*.05))
        for angle in (0,1.999999,2,2.000001,30,135):
            direction=(math.cos(math.radians(angle)),math.sin(math.radians(angle)))
            first=((1e9,-1e9),(1e9+10000*direction[0],-1e9+10000*direction[1]))
            for offset in (49.9999999,50,50.0000001):
                for shift in (0,49.9999999,50,50.0000001,500):
                    second=tuple((point[0]-offset*direction[1]+shift*direction[0],
                                  point[1]+offset*direction[0]+shift*direction[1]) for point in first)
                    with self.subTest(angle=angle,offset=offset,shift=shift):
                        self.assertEqual(lines_duplicate(first,second),original(first,second))
                        self.assertEqual(lines_duplicate(first,second[::-1]),original(first,second[::-1]))
