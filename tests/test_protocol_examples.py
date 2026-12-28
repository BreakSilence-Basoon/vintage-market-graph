"""Synthetic protocol examples. These checks do not block incomplete data in the app."""

import unittest
from itertools import product
from math import comb, fsum

from vintage_market_graph.analysis import analyze


def project(rows, shops="AB"):
    observations = {f"r{i}": dict(zip(shops, row, strict=True)) for i, row in enumerate(rows)}
    return analyze(observations, list(shops))


class TestProtocolExamples(unittest.TestCase):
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
