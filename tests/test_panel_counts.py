"""Only invented partial panels. No real profile, credential or network access."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from vintage_market_graph.cli import main
from vintage_market_graph.panel_counts import demo_counts, local_counts


class CountCommands(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.enterContext(contextlib.chdir(Path(tmp.name).resolve()))
        self.data = Path("private/study")
        panel = self.data / "panel"
        panel.mkdir(parents=True)
        day = "2000-01-01"
        self.roster = {"as_of": day, "roster": ["S03", "S01", "S02"]}
        spec = {
            "route": "B",
            "source_id": "SAMPLE",
            "as_of": day,
            "retain_until": "2099-12-31",
            "permitted": True,
            "reviewed": True,
            "files": [{"shop_id": x, "file": x + ".json"} for x in ("S01", "S02")],
        }
        (self.data / "roster.json").write_text(json.dumps(self.roster))
        (panel / "manifest.json").write_text(json.dumps(spec))
        (panel / "S01.json").write_text('[{"username":"@ToyCommon"},{"username":"toycommon"}]')
        (panel / "S02.json").write_text('[{"username":"toycommon"},{"username":"toy_individual"}]')

    def test_count_is_repeatable_and_only_contains_shop_level_results(self):
        with (
            patch.object(sys, "argv", ["vmg", "count-panel"]),
            contextlib.redirect_stdout(io.StringIO()) as out,
        ):
            main()
            main()
        self.assertNotIn("toy", out.getvalue().lower())
        self.assertIn("positive_pairs=1", out.getvalue())
        (result,) = self.data.glob("partial-counts-*.json")
        text = result.read_text(encoding="utf8")
        self.assertNotIn("toy", text.lower())
        saved = json.loads(text)
        self.assertFalse(saved["absence_verified"])
        self.assertFalse(saved["synthetic"])
        self.assertEqual(saved["observations"], 3)
        self.assertEqual(saved["roster"], ["S01", "S02", "S03"])
        self.assertEqual(saved["pairs"], [{"a": "S01", "b": "S02", "shared": 1}])
        result.write_text("{}", encoding="utf8")
        with self.assertRaises(ValueError):
            local_counts()
        self.assertEqual(result.read_text(encoding="utf8"), "{}")

    def test_roster_errors_leave_no_output(self):
        for fail in (
            [],
            dict(self.roster, surplus="x"),
            dict(self.roster, as_of="2001-02-03"),
            dict(self.roster, roster=["S01", "S01"]),
        ):
            (self.data / "roster.json").write_text(json.dumps(fail))
            with self.assertRaises(ValueError):
                local_counts()
        self.assertFalse(list(self.data.glob("partial-counts*.json")))

    def test_small_cyclic_oracle_handles_remainders(self):
        report = demo_counts(shops=5, respondents=12)
        self.assertEqual([p["shared"] for p in report["pairs"]], [3, 2, 3, 2, 2])
        self.assertEqual(report["observations"], 24)
        self.assertFalse(list(self.data.glob("partial-counts*.json")))
