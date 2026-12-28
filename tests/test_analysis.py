"""Hand-computed checks for the shop projection using synthetic records."""

import unittest
from copy import deepcopy
from math import sqrt

from vintage_market_graph.analysis import analyze


class TestProjection(unittest.TestCase):
    def test_pairwise_denominators_and_input_order(self) -> None:
        rows = {
            "r1": {"a": 1, "b": 1, "c": 1},
            "r2": {"a": 1, "b": 1, "c": None},
            "r3": {"a": 1, "b": 0, "c": 0},
            "r4": {"a": 0, "b": 0, "c": 1},
            "r5": {"a": 1, "b": None, "c": None},
            "r6": {"a": None, "b": 1, "c": 0},
        }
        before = deepcopy(rows)
        results = analyze(rows, ["b", "a", "c"], min_shared=2)
        self.assertEqual(rows, before)
        self.assertEqual(
            [(p["a"], p["b"]) for p in results],
            [("b", "a"), ("b", "c"), ("a", "c")],
        )
        ba, bc, ac = results
        self.assertEqual(ba["comparable"], 4)
        self.assertEqual((ba["n_a"], ba["n_b"]), (2, 3))
        self.assertEqual((ba["shared"], ba["union"]), (2, 3))
        self.assertAlmostEqual(ba["jaccard"], 2 / 3)
        self.assertAlmostEqual(ba["cosine"], 2 / sqrt(6))
        self.assertEqual(ba["expected"], 1.5)
        self.assertAlmostEqual(ba["lift"], 4 / 3)
        self.assertAlmostEqual(ba["adjusted"], 1 + 1 / 3)
        self.assertTrue(ba["qualifies"])
        self.assertEqual((bc["comparable"], bc["n_a"], bc["n_b"]), (4, 2, 2))
        self.assertEqual((ac["comparable"], ac["n_a"], ac["n_b"]), (3, 2, 2))
        self.assertEqual(bc["lift"], 1)
        self.assertEqual(ac["lift"], 0.75)
        self.assertFalse(ac["qualifies"])
        self.assertFalse(bc["qualifies"])
        self.assertAlmostEqual(sum(p["adjusted"] for p in results), 2)

    def test_all_missing_and_empty_population(self) -> None:
        shops = ["a", "b"]
        missing = {"r1": {"a": 1, "b": None}, "r2": {"a": None, "b": 1}}
        pair = analyze(missing, shops)[0]
        self.assertEqual(pair, analyze({}, shops)[0])
        self.assertEqual(pair["comparable"], 0)
        self.assertEqual(pair["shared"], 0)
        self.assertEqual(pair["adjusted"], 0)
        self.assertFalse(pair["qualifies"])
        for key in ("jaccard", "cosine", "expected", "lift"):
            self.assertIsNone(pair[key])

    def test_known_zeros_are_distinct_from_missing(self) -> None:
        rows = {"r1": {"a": 1, "b": 0, "c": 0}}
        ab, _, bc = analyze(rows, ["a", "b", "c"])
        self.assertEqual(ab["jaccard"], 0)
        self.assertIsNone(ab["cosine"])
        self.assertEqual(bc["comparable"], 1)
        self.assertEqual(bc["expected"], 0)
        self.assertIsNone(bc["jaccard"])
        self.assertIsNone(bc["lift"])

    def test_disjoint_positive_sets(self) -> None:
        rows = {"r1": {"a": 1, "b": 0}, "r2": {"a": 0, "b": 1}}
        pair = analyze(rows, ["a", "b"])[0]
        self.assertEqual(pair["expected"], 0.5)
        self.assertEqual(pair["lift"], 0)
        self.assertEqual(pair["cosine"], 0)
        self.assertEqual(pair["jaccard"], 0)

    def test_influence_is_bounded_before_thresholding(self) -> None:
        shops = ["a", "b", "c", "d", "e"]
        rows = {"r1": dict.fromkeys(shops, 1)}
        pairs = analyze(rows, shops)
        self.assertEqual(len(pairs), 10)
        self.assertEqual(sum(p["shared"] for p in pairs), 10)
        self.assertAlmostEqual(sum(p["adjusted"] for p in pairs), 1)
        self.assertTrue(all(p["qualifies"] for p in pairs))
        self.assertEqual(
            analyze(rows, shops, min_shared=2),
            [{**p, "qualifies": False} for p in pairs],
        )
        self.assertEqual(analyze({"r": {"a": 1}}, ["a"]), [])

    def test_rejects_missing_keys_and_extra_columns(self) -> None:
        for row in ({"a": 1}, {"a": 1, "b": 0, "extra": 0}, None):
            with self.subTest(row=row), self.assertRaises(ValueError):
                analyze({"r": row}, ["a", "b"])

    def test_rejects_invalid_codes(self) -> None:
        for shops in ([], ["a", "a"], ["a", ""], [" a", "b"], ["a", 0]):
            with self.subTest(shops=shops), self.assertRaises(ValueError):
                analyze({}, shops)
        for code in ("", " ", "r ", 2):
            with self.subTest(code=code), self.assertRaises(ValueError):
                analyze({code: {"a": 1}}, ["a"])

    def test_rejects_invalid_cells_and_thresholds(self) -> None:
        for value in (True, False, 1.0, 2, -1, "0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze({"r": {"a": value}}, ["a"])
        for value in (True, False, 0, -1, 0.5, "1"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze({}, ["a"], min_shared=value)
