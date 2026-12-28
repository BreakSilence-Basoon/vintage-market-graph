"""End-to-end checks. All inputs invented for this test suite."""

import json
import tempfile
import unittest
from pathlib import Path

from vintage_market_graph.scenarios import example
from vintage_market_graph.study import agreement, audit_sample, evaluate, load_file, output


class PipelineTests(unittest.TestCase):
    def test_unobserved_is_not_a_network(self):
        result = evaluate(example("A"), synthetic=True)
        self.assertFalse(result["pairs"])
        self.assertIsNone(result["positioning"]["correlations"]["online"]["rho"])
        self.assertEqual(result["cluster"]["status"], "withheld")
        self.assertTrue(result["positioning"]["references"])

    def test_partial_never_estimates_an_overlap_ratio(self):
        data = example("B")
        r = evaluate(data, synthetic=True)
        self.assertGreater(r["coverage"]["missing"], 0)
        self.assertTrue(r["pairs"])
        for pair in r["pairs"]:
            self.assertEqual(set(pair), {"a", "b", "shared"})
            self.assertGreater(pair["shared"], 0)
        self.assertEqual(r["positioning"]["audience"]["shared"], [])
        self.assertEqual(r["cluster"]["groups"], [])

    def test_d_fixed_roster_and_known_artificial_partitions(self):
        data = example("D")
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            r = output(data, path, synthetic=True)
            self.assertEqual(json.loads((path / "study.json").read_text(encoding="utf8")), r)
            text = (path / "study.html").read_text(encoding="utf8")
            self.assertIn("가상", text)
            self.assertNotIn("U0002", text)
            self.assertNotIn("FICTION", text)
        self.assertEqual(
            r["cluster"]["groups"], [[f"S{n:02}" for n in range(k, k + 5)] for k in (1, 6, 11)]
        )
        self.assertEqual(r["cluster"]["bootstrap_runs"], 200)
        self.assertEqual(r["cluster"]["rows_used"], 176)
        self.assertEqual(r["cluster"]["excluded_rows"], 4)
        self.assertEqual(len(r["pairs"]), 105)
        self.assertEqual(r["coverage"]["missing"], 4)
        p = r["pairs"][0]
        self.assertEqual(p["shared"], 60)
        self.assertEqual(p["comparable"], 176)
        self.assertAlmostEqual(p["jaccard"], 60 / 64)
        self.assertAlmostEqual(p["b_given_a"], 60 / 62)
        self.assertEqual(r["measurements"]["profiles"]["S01"]["product_count"], 20)
        self.assertEqual(r["positioning"]["correlations"]["online"]["n"], 36)
        self.assertEqual(len(r["positioning"]["references"]), 5)
        self.assertTrue(all(v["person_free"] == "yes" for v in r["positioning"]["references"]))

    def test_full_lists_do_not_create_independent_denominator(self):
        r = evaluate(example("C", planned=True), synthetic=True)
        self.assertEqual(len(r["shops"]), 16)
        self.assertEqual(r["coverage"]["roster"], 15)
        self.assertEqual(r["coverage"]["common_rows"], 180)
        self.assertTrue(all(p["lift"] is None and p["expected"] is None for p in r["pairs"]))
        self.assertFalse(r["positioning"]["audience"]["jaccard"])
        self.assertNotIn("PLAN", sum(r["cluster"]["groups"], []))
        self.assertNotIn("PLAN", r["pilot"])
        self.assertNotIn("PLAN", sum(r["audit_sample"].values(), []))

    def test_wrong_route_or_unverified_frame_fails(self):
        for key, value in [
            ("reviewed", False),
            ("common_sample", False),
            ("single_shop_recruitment", True),
            ("roster", []),
            ("absence_verified", False),
        ]:
            data = example()
            data["frame"][key] = value
            with self.assertRaises(ValueError):
                evaluate(data, synthetic=True)
        data = example("C")
        data["observations"]["U0001"]["S02"] = None
        with self.assertRaisesRegex(ValueError, "missing"):
            evaluate(data, synthetic=True)
        with self.assertRaisesRegex(ValueError, "separate"):
            evaluate(example())

    def test_identical_patterns_do_not_imply_duplicate_people(self):
        data = example()
        data["observations"] = {"U01": {k: None for k in data["frame"]["roster"]}}
        r = evaluate(data, synthetic=True)
        self.assertEqual(r["pairs"], [])
        self.assertFalse(r["coverage"]["retained_for_ranking"])
        self.assertEqual(r["cluster"]["status"], "withheld")

    def test_audit_and_missing_review(self):
        s = example()["shops"]
        self.assertEqual(audit_sample(s), audit_sample(list(reversed(s))))
        selected = {"online": ["S01", "S02", "S03", "S04", "S05"]}
        records = [
            {"shop_id": f"S{i:02}", "field": "channel", "first": a, "second": b}
            for i, (a, b) in enumerate(
                [("yes", "yes"), ("yes", "no"), ("no", "no"), ("unknown", "no")], 1
            )
        ]
        report = agreement(records, selected)["channel"]
        self.assertEqual(report["unknown"], [1, 0])
        self.assertEqual(report["not_reviewed"], 1)
        self.assertAlmostEqual(report["known"]["kappa"], 0.4)
        self.assertTrue(report["review"])
        self.assertIsNone(agreement(records[:1], selected)["channel"]["all"]["kappa"])

    def test_reject_duplicate_json_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.json"
            p.write_text('{"id":1,"id":2}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "repeated"):
                load_file(p)
