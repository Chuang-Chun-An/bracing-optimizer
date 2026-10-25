import unittest

from bracing_optimizer.domain.member_elevation import (
    MemberElevation, format_elevation_m, parse_elevation_m, validate_elevation_mm,
    same_member_elevation,
)


class MemberElevationTests(unittest.TestCase):
    def test_same_plane_requires_exact_valid_integer_mm(self):
        for value in (0, -3500, 3500):
            self.assertTrue(same_member_elevation(MemberElevation(value), MemberElevation(value)))
            self.assertFalse(same_member_elevation(MemberElevation(value), MemberElevation(value + 1)))
            self.assertFalse(same_member_elevation(MemberElevation(value, requires_review=True), MemberElevation(value)))
        self.assertFalse(same_member_elevation(MemberElevation(None), MemberElevation(None)))
        self.assertFalse(same_member_elevation(MemberElevation(None), MemberElevation(0)))
        for invalid in (True, False, 0.0, "0"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                same_member_elevation(MemberElevation(invalid), MemberElevation(0))
        with self.assertRaises(ValueError):
            same_member_elevation(MemberElevation(0, unit="m"), MemberElevation(0))
    def test_exact_units_zero_unset_and_trailing_zero(self):
        for text, expected in (("3.5", 3500), ("-3.5000", -3500), ("0", 0), ("-0.000", 0), (".001", 1)):
            with self.subTest(text=text):
                self.assertEqual(parse_elevation_m(text), expected)
                self.assertEqual(parse_elevation_m(format_elevation_m(expected)), expected)
        self.assertIsNone(parse_elevation_m("  "))
        self.assertEqual(format_elevation_m(None), "未設定")
        self.assertFalse(MemberElevation(None).is_set)
        self.assertTrue(MemberElevation(0).is_set)

    def test_invalid_and_inexact_values_do_not_round(self):
        for text in ("-3.5001", "NaN", "Infinity", "abc", "1_000", True, 1.5):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_elevation_m(text)
        for value in (True, False, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                validate_elevation_mm(value)

    def test_long_decimal_does_not_lose_nonzero_tail(self):
        with self.assertRaises(ValueError):
            parse_elevation_m("12345678901234567890123456789.0001")
        self.assertEqual(parse_elevation_m("12345678901234567890123456789.001"), 12345678901234567890123456789001)
