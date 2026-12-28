"""Only fabricated, local input shapes. No account files or browser required."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import date, timedelta
from pathlib import Path
from unittest.mock import patch

from vintage_market_graph import panel
from vintage_market_graph.scenarios import example
from vintage_market_graph.study import evaluate


class Panel(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        # Temp roots can have a platform symlink ancestor (e.g. macOS /var).
        self.root = Path(temp.name).resolve() / "private" / "study" / "panel"
        self.root.mkdir(parents=True)
        self.roster = ["S01", "S02", "S03"]
        self.day = "2000-01-01"
        self.manifest = {
            "route": "B",
            "source_id": "R01",
            "reviewed": True,
            "permitted": True,
            "as_of": self.day,
            "retain_until": "2099-12-31",
            "files": [
                {"shop_id": "S01", "file": "a.1.json"},
                {"shop_id": "S01", "file": "a.2.json"},
                {"shop_id": "S02", "file": "b.json"},
            ],
        }
        self.write("manifest.json", self.manifest)
        self.write(
            "a.1.json",
            [
                {
                    "title": "",
                    "media_list_data": [],
                    "string_list_data": [
                        {
                            "value": "@Toy_Follower",
                            "href": "https://example.invalid/unused",
                            "timestamp": 1,
                        }
                    ],
                },
                {"string_list_data": [{"value": "toy_2"}]},
            ],
        )
        self.write("a.2.json", [{"username": "toy_follower"}, {"username": "@TOY_2"}])
        self.write(
            "b.json",
            {
                "shop_id": "S02",
                "rows": [{"username": "@Toy_follower", "shop_id": "S02"}, {"username": "toy.3"}],
            },
        )

    def write(self, name, data):
        (self.root / name).write_text(json.dumps(data), encoding="utf-8-sig")

    def load(self):
        return panel.load_panel(self.root, self.roster, as_of=self.day)

    def test_splits_deduplicate_unknowns_stay_unknown_and_no_side_effects(self):
        def snapshot():
            return {f.name: f.read_bytes() for f in self.root.iterdir()}

        before = snapshot()
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            frame, rows = self.load()
            rerun, again = self.load()
        self.assertEqual(stdout.getvalue() + stderr.getvalue(), "")
        self.assertEqual(before, snapshot())
        self.assertEqual(frame, rerun)
        self.assertEqual(frame["route"], "B")
        self.assertFalse(frame["absence_verified"])
        self.assertFalse(frame["common_snapshot"])
        self.assertEqual(frame["roster"], self.roster)
        self.assertEqual(len(rows), 3)
        self.assertFalse(set(rows) & set(again))
        self.assertNotIn("toy", json.dumps([frame, rows]).lower())
        self.assertCountEqual(
            [tuple(row.values()) for row in rows.values()],
            [(1, 1, None), (1, None, None), (None, 1, None)],
        )
        self.assertTrue(all(0 not in row.values() for row in rows.values()))

    def test_positive_only_batch_never_unlocks_ratios_or_clusters(self):
        data = example("A")
        self.roster = [s["shop_id"] for s in data["shops"]]
        data["frame"], data["observations"] = self.load()
        result = evaluate(data, synthetic=True)
        self.assertEqual(result["route"], "B")
        self.assertEqual(result["pairs"], [{"a": "S01", "b": "S02", "shared": 1}])
        self.assertEqual(result["cluster"]["status"], "withheld")
        self.assertFalse(result["coverage"]["retained_for_ranking"])
        text = json.dumps(result)
        self.assertFalse(any(key in text for key in data["observations"]))
        self.assertNotIn("toy_follower", text.lower())

    def test_new_parts_rebuild_the_whole_batch(self):
        _, prior = self.load()
        self.write("c.json", [{"username": "@toy_2"}])
        # A file is inactive until explicitly listed.
        _, without = self.load()
        self.assertTrue(all(r["S03"] is None for r in without.values()))
        self.manifest["files"].append({"file": "c.json", "shop_id": "S03"})
        self.write("manifest.json", self.manifest)
        _, new = self.load()
        self.assertEqual(len(prior), len(new))
        self.assertEqual(sum(r["S03"] == 1 and r["S01"] == 1 for r in new.values()), 1)

    def test_reject_missing_or_inconsistent_evidence(self):
        for key, value in [
            ("route", "C"),
            ("route", "D"),
            ("absence_verified", True),
            ("reviewed", False),
            ("permitted", 1),
            ("source_id", ""),
            ("source_id", "@name"),
            ("as_of", "2000-01-02"),
            ("retain_until", "2000-01-03"),
            ("retain_until", "2099-11-31"),
            ("files", []),
        ]:
            self.write("manifest.json", {**self.manifest, key: value})
            with self.subTest(key=key, value=value), self.assertRaises(ValueError):
                self.load()
        for unusable in [date.today() + timedelta(days=3), date(2000, 1, 1)]:
            self.day = str(unusable)
            self.write(
                "manifest.json", {**self.manifest, "as_of": self.day, "retain_until": self.day}
            )
            with self.assertRaises(ValueError):
                self.load()

    def test_reject_mismatched_or_multiple_file_assignment(self):
        for item in [
            {"file": "b.json", "shop_id": "S03"},
            {"file": "A.2.JSON", "shop_id": "S01"},
            {"file": "manifest.json", "shop_id": "S01"},
            {"file": "c.json", "shop_id": "S99"},
        ]:
            files = self.manifest["files"] + [item]
            self.write("manifest.json", {**self.manifest, "files": files})
            with self.subTest(item=item), self.assertRaises(ValueError):
                self.load()
        self.write("manifest.json", self.manifest)
        for bad in (["S01", "S01"], ["S01"], ["S01", "bad code"], ["S01", "S03"]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                panel.load_panel(self.root, bad, as_of=self.day)

    def test_reject_ambiguous_rows_and_keep_error_messages_generic(self):
        for rows in [
            [{"username": "@private@name"}],
            [{"username": "private", "state": 0}],
            [{"username": "private", "shop_id": "S03"}],
            [{"username": "private", "string_list_data": [{"value": "x"}]}],
            [{"string_list_data": [{"value": "x"}, {"value": "private"}]}],
            [{"string_list_data": []}],
            {"shop_id": "S03", "rows": [{"username": "private"}]},
            {"rows": ["private"]},
            None,
        ]:
            self.write("b.json", rows)
            with self.subTest(rows=rows), self.assertRaises(ValueError) as raised:
                self.load()
            self.assertNotIn("private", str(raised.exception))
        for raw in (b'[{"username":"x","username":"private"}]', b"NaN", b"\xff", b"", b"{"):
            (self.root / "b.json").write_bytes(raw)
            with self.assertRaises(ValueError):
                self.load()
        for row in self.manifest["files"]:
            self.write(row["file"], [])
        with self.assertRaisesRegex(ValueError, "no positive"):
            self.load()

    def test_paths_cannot_leave_the_manifest_directory(self):
        for unsafe in (
            "../private.json",
            "folder/private.json",
            r"..\private.json",
            "/private.json",
            r"C:\private.json",
            "log.json:private.json",
            "NUL.json",
            "archive.zip",
            "https://example.invalid/private.json",
        ):
            self.manifest["files"][0]["file"] = unsafe
            self.write("manifest.json", self.manifest)
            with (
                self.subTest(unsafe=unsafe),
                self.assertRaisesRegex(ValueError, "plain JSON filename"),
            ):
                self.load()

    def test_reject_linked_input(self):
        outside = self.root.parent / "outside.json"
        outside.write_text('[{"username":"demo_only"}]', encoding="utf-8")
        # A second link to the same file must be refused even without a symlink.
        os.link(outside, self.root / "other.json")
        self.manifest["files"][0]["file"] = "other.json"
        self.write("manifest.json", self.manifest)
        with self.assertRaisesRegex(ValueError, "without links"):
            self.load()

    def test_limit_before_applying_aggregate_computations(self):
        for key, value in [
            ("_MAX_CELLS", 8),
            ("_MAX_PAIR_ADDITIONS", 0),
            ("_MAX_PART", 5),
            ("_MAX_TOTAL", 5),
        ]:
            with (
                self.subTest(key=key),
                patch.object(panel, key, value),
                self.assertRaises(ValueError),
            ):
                self.load()
        with (
            patch.object(panel, "token_hex", return_value="F" * 30),
            self.assertRaisesRegex(ValueError, "collision"),
        ):
            self.load()

    def count(self):
        return panel.count_panel(self.root, self.roster, as_of=self.day)

    def test_sparse_counts_are_positive_only_unique_and_sorted(self):
        # Repeated parts, same account with changed spelling and a three-shop overlap.
        self.write(
            "c.json",
            [{"username": "Toy.3"}, {"username": "@TOY_FOLLOWER"}, {"username": "toy_follower"}],
        )
        self.manifest["files"].insert(0, {"shop_id": "S03", "file": "c.json"})
        self.write("manifest.json", self.manifest)
        self.roster = ["S04", "S03", "S02", "S01"]
        out = io.StringIO()
        with (
            redirect_stdout(out),
            redirect_stderr(out),
            patch.object(panel, "token_hex", side_effect=AssertionError),
        ):
            report = self.count()
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(
            report,
            {
                "route": "B",
                "shops": 4,
                "respondents": 3,
                "observations": 6,
                "pairs": [
                    {"a": "S01", "b": "S02", "shared": 1},
                    {"a": "S01", "b": "S03", "shared": 1},
                    {"a": "S02", "b": "S03", "shared": 2},
                ],
            },
        )
        self.assertEqual(self.count(), report)
        self.assertNotIn("toy", json.dumps(report).lower())

    def test_sparse_disjoint_lists_do_not_emit_zeroes(self):
        self.write("b.json", [{"username": "demo_unique"}])
        self.assertEqual(
            self.count(),
            {"route": "B", "shops": 3, "respondents": 3, "observations": 3, "pairs": []},
        )

    def test_sparse_beyond_dense_capacity_and_roster_limit(self):
        self.roster = [f"S{i:02}" for i in range(1, 4097)]
        self.write(
            "b.json",
            [{"username": f"demo{i}"} for i in range(500)] + [{"username": "@Toy_follower"}],
        )
        with self.assertRaisesRegex(ValueError, "matrix cell"):
            self.load()
        report = self.count()
        self.assertGreater(report["respondents"] * report["shops"], 2_000_000)
        self.assertEqual(
            (report["respondents"], report["shops"], report["observations"]), (502, 4096, 503)
        )
        self.assertEqual(report["pairs"], [{"a": "S01", "b": "S02", "shared": 1}])
        self.roster.append("S4097")
        with self.assertRaisesRegex(ValueError, "shop limit"):
            self.count()

    def test_sparse_exact_caps_pass_and_excess_fails(self):
        for key, bound in [
            ("_MAX_RESPONDENTS", 3),
            ("_MAX_OBSERVATIONS", 4),
            ("_MAX_PAIR_ADDITIONS", 1),
            (
                "_MAX_PART",
                max((self.root / entry["file"]).stat().st_size for entry in self.manifest["files"]),
            ),
            (
                "_MAX_TOTAL",
                sum((self.root / entry["file"]).stat().st_size for entry in self.manifest["files"]),
            ),
        ]:
            with self.subTest(key=key), patch.object(panel, key, bound):
                self.assertEqual(self.count()["observations"], 4)
            with (
                self.subTest(key=key),
                patch.object(panel, key, bound - 1),
                self.assertRaisesRegex(ValueError, "limit exceeded"),
            ):
                self.count()

    def test_sparse_uses_same_source_and_path_validation(self):
        for change in [
            {"route": "D"},
            {"permitted": False},
            {"retain_until": "2000-01-02"},
            {"files": [{"shop_id": "S02", "file": "../outside.json"}]},
        ]:
            self.write("manifest.json", {**self.manifest, **change})
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.count()
