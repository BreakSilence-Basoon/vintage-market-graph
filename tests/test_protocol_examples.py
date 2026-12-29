"""Synthetic examples contrasting formula checks with the study's observation rules."""

import unittest
from itertools import product
from math import comb, fsum

from vintage_market_graph.analysis import analyze
from vintage_market_graph.discovery import describe_pass
from vintage_market_graph.scenarios import example
from vintage_market_graph.study import evaluate


def project(rows, shops="AB"):
    observations = {f"r{i}": dict(zip(shops, row, strict=True)) for i, row in enumerate(rows)}
    return analyze(observations, list(shops))


class TestProtocolExamples(unittest.TestCase):
    def test_one_pass_compares_equal_depth_without_losing_the_tail(self):
        reference = {f"R{i}" for i in range(20)}
        left = [f"R{i}" for i in range(12)] + [f"L{i}" for i in range(88)]
        right = [f"R{i}" for i in range(4)] + [f"B{i}" for i in range(96)]
        right += [f"R{i}" for i in range(4, 16)] + [f"B{i}" for i in range(96, 184)]
        a = describe_pass(reference, left, exact_display=200, depth=100, order="screen")
        b = describe_pass(reference, right, exact_display=2000, depth=100, order="screen")
        self.assertEqual((a["display_ratio"], b["display_ratio"]), (0.5, 0.1))
        self.assertEqual((a["shared"], b["shared"]), (12, 16))
        self.assertEqual((a["window"]["first_shared"], b["window"]["first_shared"]), (12, 4))
        self.assertEqual(b["window"]["remaining_shared"], 12)

    def test_pass_records_duplicates_short_lists_and_unknown_order(self):
        rows = ["A", "A", "B", "C"]
        sample = describe_pass({"A", "C"}, rows, exact_display=2, depth=2, order="saved")
        self.assertEqual(
            (sample["confirmed_rows"], sample["distinct"], sample["shared"]), (4, 3, 2)
        )
        self.assertEqual(sample["display_ratio"], 1.5)
        self.assertEqual(sample["window"]["first_shared"], 1)
        for n, depth, order in [(0, 4, "screen"), (None, 2, "unknown")]:
            result = describe_pass({"A"}, rows, exact_display=n, depth=depth, order=order)
            self.assertIsNone(result["display_ratio"])
            self.assertIsNone(result["window"])
            self.assertEqual(result["shared"], 1)
        for n, depth, order in [(1.2, 1, "screen"), (2, 0, "screen"), (2, 2, "guess")]:
            with self.assertRaises(ValueError):
                describe_pass({"A"}, rows, exact_display=n, depth=depth, order=order)

    def test_three_partial_rows_do_not_identify_either_similarity(self) -> None:
        data = example("B")
        data["shops"] = data["shops"][:2]
        for field in ("products", "posts", "sources"):
            data.pop(field)
        roster = [shop["shop_id"] for shop in data["shops"]]
        data["frame"]["roster"] = roster
        rows = [(1, 1), (1, None), (None, 1)]
        data["observations"] = {
            f"U{i}": dict(zip(roster, row, strict=True)) for i, row in enumerate(rows)
        }

        # The formula check conditions on the one row with both cells known.
        pair = analyze(data["observations"], roster)[0]
        self.assertEqual((pair["comparable"], pair["jaccard"], pair["cosine"]), (1, 1, 1))

        # Bound each score across all four completions of these three rows only.
        possible = [project([(1, 1), (1, x), (y, 1)])[0] for x, y in product((0, 1), repeat=2)]
        for measure, lower in (("jaccard", 1 / 3), ("cosine", 1 / 2)):
            scores = [p[measure] for p in possible]
            self.assertEqual((min(scores), max(scores)), (lower, 1))

        # Route B reports only the observed overlap, even with a complete first row.
        result = evaluate(data, synthetic=True)
        self.assertEqual(result["pairs"], [{"a": roster[0], "b": roster[1], "shared": 1}])
        self.assertEqual(result["coverage"]["missing"], 2)
        self.assertFalse(result["coverage"]["retained_for_ranking"])
        self.assertFalse(any(result["positioning"]["audience"].values()))
        self.assertEqual(result["cluster"]["status"], "withheld")
        self.assertEqual(result["cluster"]["groups"], [])

    def test_positive_only_records_can_hide_a_wide_jaccard_range(self) -> None:
        partial = [(1, 1), (1, None), (None, 1), (None, None)]
        pair = project(partial)[0]
        self.assertEqual((pair["comparable"], pair["jaccard"]), (1, 1))

        # Enumerate possible worlds in this fixed frame, without imputing any real edge.
        scores = []
        for bits in product((0, 1), repeat=4):
            fill = iter(bits)
            rows = [[next(fill) if x is None else x for x in row] for row in partial]
            result = project(rows)[0]
            self.assertEqual(result["comparable"], 4)
            scores.append(result["jaccard"])
        self.assertEqual((len(scores), min(scores), max(scores)), (16, 1 / 4, 1))

    def test_relabelling_accounts_and_shops_preserves_pair_statistics(self) -> None:
        rows = [(1, 1, 1), (1, None, 0), (0, 1, 1), (1, 1, 0)]
        aliases = {"A": "Z9", "B": "K4", "C": "Q7"}
        recoded = {
            f"u{i}": dict(zip(aliases.values(), row, strict=True))
            for i, row in enumerate(reversed(rows))
        }
        expected = [{**p, "a": aliases[p["a"]], "b": aliases[p["b"]]} for p in project(rows, "ABC")]
        self.assertEqual(analyze(recoded, list(aliases.values())), expected)

    def test_each_account_contributes_one_unit_if_it_follows_at_least_two_shops(self) -> None:
        for k in range(11):
            with self.subTest(k=k):
                pairs = project([[1] * k + [0] * (10 - k) + [None]], "ABCDEFGHIJK")
                self.assertEqual(sum(p["shared"] for p in pairs), comb(k, 2))
                self.assertAlmostEqual(fsum(p["adjusted"] for p in pairs), 1 if k >= 2 else 0)

    def test_union_only_population_forces_lift_at_most_one(self) -> None:
        # Neither-followers are absent by construction.
        for only_a, only_b, both in product(range(4), repeat=3):
            rows = [(1, 0)] * only_a + [(0, 1)] * only_b + [(1, 1)] * both
            pair = project(rows)[0]
            denominator = (only_a + both) * (only_b + both)
            if denominator == 0:
                self.assertIsNone(pair["lift"])
            else:
                self.assertAlmostEqual(pair["lift"], 1 - only_a * only_b / denominator)
                self.assertLessEqual(pair["lift"], 1)

    def test_more_shared_accounts_can_mean_lower_jaccard(self) -> None:
        rows = [(1, 1, 1), (1, 1, 0)] + [(0, 1, 0)] * 3
        ab, ac, _ = project(rows, "ABC")
        self.assertEqual((ab["shared"], ab["jaccard"]), (2, 2 / 5))
        self.assertEqual((ac["shared"], ac["jaccard"]), (1, 1 / 2))
        self.assertGreater(ab["shared"], ac["shared"])
        self.assertLess(ab["jaccard"], ac["jaccard"])


if __name__ == "__main__":
    unittest.main()
