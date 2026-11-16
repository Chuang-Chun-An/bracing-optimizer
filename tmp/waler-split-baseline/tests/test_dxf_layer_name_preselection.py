"""Chinese layer-name policy contracts, independent of Tk and DXF geometry."""

import unittest

from dxf_import.layer_roles import _infer_layer_usage, infer_layer_usage


class LayerNamePreselectionTests(unittest.TestCase):
    def test_all_chinese_keywords_allow_literal_prefixes_and_suffixes(self):
        cases = (
            ("圍令", "waler"), ("支撐", "strut"), ("斜撐", "brace"),
            ("角撐", "corner_brace"), ("中間柱", "column"),
            ("中間樁", "column"), ("托梁", "beam"), ("托樑", "beam"),
            ("壓梁", "beam"), ("壓樑", "beam"), ("連續壁", "continuous_wall"),
            ("軸線", "auxiliary"), ("輔助線", "auxiliary"),
        )
        for keyword, expected in cases:
            for name in (keyword, f"新案-ES_{keyword}H350x350_備註", f"  {keyword}  "):
                with self.subTest(name=name):
                    self.assertEqual(infer_layer_usage(name), expected)

    def test_leftmost_match_wins_including_synonyms_and_repeated_keywords(self):
        cases = (
            ("支撐_大斜撐", "strut"), ("大斜撐_支撐", "brace"),
            ("ES-大斜撐_支撐350x350", "brace"),
            ("軸線_圍令", "auxiliary"), ("圍令_軸線", "waler"),
            ("壓梁_托梁", "beam"), ("托樑_壓樑", "beam"),
            ("中間樁_中間柱", "column"), ("輔助線_軸線", "auxiliary"),
            ("斜撐_支撐_斜撐", "brace"),
        )
        for name, expected in cases:
            with self.subTest(name=name):
                self.assertEqual(infer_layer_usage(name), expected)

    def test_waler_names_do_not_infer_content_or_second_group(self):
        for name in ("ES-圍令H350x350", "圍令背填", "圍令標註", "第二層圍令", "圍令L2"):
            with self.subTest(name=name):
                self.assertEqual(infer_layer_usage(name), "waler")

    def test_no_english_fuzzy_or_normalized_matching(self):
        for name in (
            "", "WALER", "STRUT", "BRACE", "S-BEAM", "細線", "0",
            "圍 令", "圍\u3000令", "围令", "圍-令", "圍伶", "圍\u200b令",
            "ＣＯＬＵＭＮ", "waler", "未知",
        ):
            with self.subTest(name=name):
                self.assertIsNone(infer_layer_usage(name))

    def test_longer_keyword_only_wins_at_the_same_start_in_either_table_order(self):
        keywords = (("托梁", "beam"), ("托梁支撐", "strut"), ("斜撐", "brace"))
        for policy in (keywords, tuple(reversed(keywords))):
            self.assertEqual(_infer_layer_usage("托梁支撐", policy), "strut")
            self.assertEqual(_infer_layer_usage("斜撐_xxx_托梁支撐", policy), "brace")
        leftmost_short = (("支撐", "strut"), ("托梁支撐", "beam"))
        self.assertEqual(_infer_layer_usage("支撐_xxx_托梁支撐", leftmost_short), "strut")

    def test_conflicting_policy_fails_before_dict_overwrite_in_either_order(self):
        keywords = (("托梁", "beam"), ("托梁", "strut"))
        for policy in (keywords, tuple(reversed(keywords))):
            for name in ("托梁", "無匹配"):
                with self.subTest(policy=policy, name=name):
                    with self.assertRaisesRegex(ValueError, "keyword policy conflict"):
                        _infer_layer_usage(name, policy)

    def test_policy_validation_rejects_empty_keywords_and_unknown_usages(self):
        for policy in ((("", "beam"),), (("托梁", "unknown"),)):
            with self.assertRaisesRegex(ValueError, "Invalid layer keyword policy"):
                _infer_layer_usage("托梁", policy)
        self.assertEqual(
            _infer_layer_usage("托梁", (("托梁", "beam"), ("托梁", "beam"))), "beam",
        )


if __name__ == "__main__":
    unittest.main()
