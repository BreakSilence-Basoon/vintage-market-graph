"""Synthetic-only acceptance checks for protocol v1, graph methods §5."""

import json
import unittest
from unittest.mock import patch

import numpy as np

from vintage_market_graph.cluster import _choose_k, _match, _partitions, cluster


def panel(*groups, bridge=12, isolates=""):
    """24 distinct respondents per group, plus respondents following every active shop."""
    active = "".join(groups)
    shops = list(active + isolates)
    follows = [g for g in groups for _ in range(24)] + [active] * bridge
    rows = {f"R{i}": {s: int(s in group) for s in shops} for i, group in enumerate(follows)}
    return rows, shops


class TestFrame(unittest.TestCase):
    def test_default_and_partial_routes_never_make_a_map(self):
        rows, shops = panel("ABC", "DEF")
        self.assertEqual(cluster(rows, shops)["status"], "withheld")
        for route in ("A", "B"):
            result = cluster(rows, shops, route=route)
            self.assertEqual(result["reason"], "no_common_frame")
            self.assertEqual(result["rows_used"], 0)
            self.assertEqual(result["thresholds"], {})

    def test_incomplete_roster_and_panel_use_different_rules(self):
        rows, shops = panel("ABC", "DEF", bridge=0)
        # Neither incomplete connector qualifies for a fixed panel's full frame.
        rows.update({f"M{i}": {s: 1 if s != "A" else None for s in shops} for i in (1, 2)})
        roster = cluster(rows, shops, route="C")
        self.assertEqual(roster["reason"], "incomplete_roster")
        self.assertEqual(roster["rows_used"], 0)
        self.assertEqual(roster["incomplete_rows"], 2)
        common = cluster(rows, shops, route="D")
        self.assertEqual(common["rows_total"], 50)
        self.assertEqual(common["rows_used"], 48)
        self.assertEqual(common["excluded_rows"], 2)
        self.assertEqual(common["excluded_reason"], "missing_cells")
        self.assertEqual(common["reason"], "disconnected")
        self.assertEqual(common["thresholds"]["2"]["components"], [3, 3])
        self.assertEqual(common["groups"], [])
        self.assertEqual(common["bootstrap_runs"], 0)

    def test_bad_inputs_raise_and_empty_coverage_is_withheld(self):
        for rows, shops, route in (
            ({}, ["A", "A"], "D"),
            ({"R": {"A": 1}}, ["A", "B"], "D"),
            ({"R": {"A": False}}, ["A"], "C"),
            ({"R": {"A": "?"}}, ["A"], "D"),
            ({}, ["A"], "other"),
        ):
            with self.subTest(rows=rows, shops=shops, route=route), self.assertRaises(ValueError):
                cluster(rows, shops, route=route)
        self.assertEqual(
            cluster({"R": {"A": None}}, ["A"], route="D")["reason"], "no_complete_rows"
        )


class TestSpectralPartition(unittest.TestCase):
    def test_weights_use_jaccard_without_self_loops_and_preserve_multiplicity(self):
        matrix = np.array([[1, 1, 0], [1, 1, 0], [1, 0, 1], [0, 1, 0]], dtype=float)
        with patch("vintage_market_graph.cluster._fit", side_effect=lambda w, shops: w) as fit:
            weights = dict(_partitions(matrix, list("ABC"), [1, 2, 5]))
        self.assertEqual(fit.call_count, 3)
        np.testing.assert_allclose(weights[1], [[0, 0.5, 1 / 3], [0.5, 0, 0], [1 / 3, 0, 0]])
        np.testing.assert_allclose(weights[2], [[0, 0.5, 0], [0.5, 0, 0], [0, 0, 0]])
        np.testing.assert_array_equal(weights[5], np.zeros((3, 3)))

    def test_eigengap_tolerance_and_lower_k_on_ties(self):
        self.assertEqual(_choose_k(np.array([0, 0.1, 0.2, 0.300000005] + [1] * 5))[0], 2)
        self.assertEqual(_choose_k(np.array([0, 0.1, 0.2, 0.30000002] + [1] * 5))[0], 3)
        self.assertIsNone(_choose_k(np.array([0, 1, 1 + 1e-9, 1.5, 1.9, 2]))[0])

    def test_no_map_when_too_small_flat_or_unbalanced(self):
        for groups, reason in (
            (("ABCDE",), "too_few_connected_shops"),
            (("ABCDEF",), "no_eigengap"),
            (("ABCD", "EF"), "small_cluster"),
        ):
            with self.subTest(groups=groups):
                result = cluster(*panel(*groups), route="C")
                self.assertEqual(result["reason"], reason)
                self.assertEqual(result["groups"], [])
                self.assertEqual(result["bootstrap_runs"], 0)

    def test_three_groups_isolate_and_stable_recovery(self):
        rows, shops = panel("ABC", "DEF", "GHI", isolates="J")
        result = cluster(rows, shops[::-1], route="D")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["isolates"], ["J"])
        self.assertEqual(result["groups"], [list(g) for g in ("ABC", "DEF", "GHI")])
        self.assertEqual(result["sensitive"], [False] * 3)
        self.assertEqual(result["bootstrap_runs"], 200)
        self.assertEqual(set(result["thresholds"]), {"1", "2", "5"})
        for threshold in result["thresholds"].values():
            self.assertEqual(threshold["k"], 3)
            self.assertEqual(threshold["bootstrap_runs"], 200)
            self.assertTrue(all(0.75 <= score <= 1 for score in threshold["stability"]))
        self.assertNotIn("R22", json.dumps(result, allow_nan=False))

    def test_disconnected_bootstraps_count_as_zero_not_missing(self):
        result = cluster(*panel("ABC", "DEF", bridge=2), route="D")
        failures = result["failures"]["disconnected"]
        self.assertGreater(failures, 50)
        self.assertEqual(result["bootstrap_runs"], 200)
        for score in result["stability"]:
            self.assertAlmostEqual(score, (200 - failures) / 200)
        self.assertEqual(result["reason"], "unstable")
        self.assertEqual(result["groups"], [])

    def test_alternative_disconnection_marks_a_sensitive_result(self):
        result = cluster(*panel("ABC", "DEF", bridge=4), route="C")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["thresholds"]["5"]["reason"], "disconnected")
        self.assertEqual(result["thresholds"]["5"]["groups"], [])
        self.assertEqual(result["thresholds"]["5"]["best_jaccard"], [None, None])
        self.assertEqual(result["sensitive"], [True, True])

    def test_reordering_and_recoding_respondents_do_not_change_bootstrap_results(self):
        rows, shops = panel("ABC", "DEF", bridge=3)
        rows["Extra"] = {s: None for s in shops}
        expected = cluster(rows, shops, route="D")
        recoded = {f"Alt{i}": r for i, r in enumerate(reversed(list(rows.values())))}
        actual = cluster(recoded, shops[::-1], route="D")
        self.assertEqual(expected["groups"], actual["groups"])
        self.assertEqual(expected["stability"], actual["stability"])
        self.assertEqual(expected["failures"], actual["failures"])
        self.assertEqual(actual["excluded_rows"], 1)
        self.assertEqual(actual["rows_used"], 51)

    def test_match_keeps_an_isolated_member_and_ignores_label_order(self):
        original = ["ABC", "DEF"]
        self.assertEqual(list(_match(original, ["DEF", "AB"])), [2 / 3, 1])
        self.assertEqual(list(_match(original, [])), [0, 0])
