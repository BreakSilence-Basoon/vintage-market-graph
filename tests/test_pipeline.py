import json
import tempfile
import unittest
from pathlib import Path

import duckdb

from vintage_market_graph.cli import calculate
from vintage_market_graph.fieldwork import FIELDS, complete, pending, plan, sync
from vintage_market_graph.inputs import read_matrix, read_shops


class Pipeline(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.base = Path(root.name)
        self.f = self.base / "shops-review.tsv"
        self.row = "K01\tTest\tshop1\thttps://example.org\thttps://example.org/about\tboth\tReview\t2026-01-01"
        self.header = "\t".join(FIELDS) + "\n"
        self.f.write_text(self.header + self.row, encoding="utf-8")

    def test_resume(self):
        db = str(self.base / "market.duckdb")
        with duckdb.connect(db) as con:
            self.assertEqual(sync(con, self.f), 1)
            first = pending(con, 1)[0][0]
            complete(con, first, "Example source, 1 result")
        with duckdb.connect(db) as con:
            self.assertEqual(sync(con, self.f), 1)
            self.assertEqual(len(pending(con, 500)), len(list(plan())) - 1)
            self.assertNotEqual(pending(con, 1)[0][0], first)
            with self.assertRaises(ValueError):
                complete(con, first, "Second attempt")
            self.f.write_text(self.header + self.row.replace("Test", "Revised"), encoding="utf-8")
            with self.assertRaises(ValueError):
                sync(con, self.f)
            self.assertEqual(con.execute("select name from current_shops").fetchone()[0], "Test")

    def test_duplicate_handle(self):
        self.f.write_text(
            self.header
            + self.row
            + "\n"
            + self.row.replace("K01", "K02").replace("shop1", "Shop1"),
            encoding="utf-8",
        )
        with duckdb.connect() as con, self.assertRaises(ValueError):
            sync(con, self.f)

    def test_observation_contract(self):
        for row in ["P1\t1\t", "P1\t1\t2", "P1\t0\t?\nP1\t0\t1", "P1\t1", "P1\t1\t0\t1"]:
            self.f.write_text("person_id\tS1\tS2\n" + row, encoding="utf-8")
            with self.assertRaises(ValueError):
                read_matrix(self.f, ["S1", "S2"])
        with self.assertRaises(ValueError):
            read_shops(self.f)

    def test_unverified_tsv_withholds_similarity_even_when_rows_look_complete(self):
        shops = Path("examples/synthetic/shops.tsv").read_text(encoding="utf-8").splitlines()
        (self.base / "shops.tsv").write_text("\n".join(shops[:3]) + "\n", encoding="utf-8")
        for rows in ["P1\t1\t1\nP2\t1\t?\nP3\t?\t1", "P1\t1\t1\nP2\t1\t0", "P1\t1\t1"]:
            with self.subTest(rows=rows):
                (self.base / "observations.tsv").write_text(
                    "person_id\tS01\tS02\n" + rows + "\n", encoding="utf-8"
                )
                calculate(self.base, "S01", 1, synthetic=False)
                data = json.loads((self.base / "results/summary.json").read_text(encoding="utf-8"))
                self.assertEqual(data["pair_scope"], "observed_counts_only")
                (pair,) = data["pairs"]
                self.assertEqual((pair["a"], pair["b"], pair["shared"]), ("S01", "S02", 1))
                self.assertTrue(pair["qualifies"])
                for field in (
                    "jaccard",
                    "cosine",
                    "expected",
                    "lift",
                    "adjusted",
                    "union",
                    "n_a",
                    "n_b",
                ):
                    self.assertIsNone(pair[field])

    def test_demo_and_shop_only(self):
        for name in ["shops.tsv", "observations.tsv"]:
            (self.base / name).write_bytes((Path("examples/synthetic") / name).read_bytes())
        data = calculate(self.base, "S01", 2, synthetic=True)
        self.assertEqual(
            json.loads((self.base / "results/summary.json").read_text(encoding="utf-8")), data
        )
        self.assertEqual(len(data["pairs"]), 28)
        pair = data["pairs"][0]
        self.assertEqual((pair["comparable"], pair["shared"], pair["union"]), (10, 3, 5))
        self.assertEqual(pair["jaccard"], 0.6)
        html = (self.base / "results/graph.html").read_text(encoding="utf-8")
        self.assertIn("합성 예제", html)
        self.assertNotIn("P01", html)
        (self.base / "observations.tsv").unlink()
        local = calculate(self.base, "S01", 2, synthetic=False)
        self.assertEqual(local["pairs"], [])
        self.assertEqual(local["ranking"], data["ranking"])
        self.assertIn("내부 검토용", (self.base / "results/graph.html").read_text(encoding="utf-8"))
