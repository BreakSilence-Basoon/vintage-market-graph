"""Small, invented counterexamples for the predeclared positioning rules."""

import json
import unittest
from copy import deepcopy
from itertools import product

from vintage_market_graph.analysis import analyze
from vintage_market_graph.positioning import assess


def shop(key, **kwargs):
    return {
        "shop_id": key,
        "channel": "online",
        "price_band": "mid",
        "person_free": "yes",
        "genres": "street",
        **kwargs,
    }


def frame(*rows, ids="ABCD"):
    matrix = {
        f"U{i}": {code: None if v == "?" else int(v) for code, v in zip(ids, r, strict=True)}
        for i, r in enumerate(rows)
    }
    return analyze(matrix, list(ids))


def publications(codes="ABCD", periods=(49, 48), **overrides):
    posts = []
    for code, age, i in product(codes, periods, range(5)):
        value = ord(code) - ord("A") + 1
        posts.append(
            dict(
                {
                    "shop_id": code,
                    "observed_on": "2026-12-29",
                    "post_id": f"SYNTH_{code}_{age}_{i}",
                    "age_days": age,
                    "purpose": "product",
                    "format": "image",
                    "likes": value,
                    "comments": value,
                    "followers": 1000,
                    "event": False,
                    "special": False,
                },
                **overrides,
            )
        )
    return posts


class TestOperatingProfile(unittest.TestCase):
    def test_require_channel_do_not_reward_style_or_compare_across_tiers(self):
        shops = [
            shop("A"),
            shop("B", person_free="no"),
            shop("C", price_band="unknown"),
            shop("D", channel="unknown"),
            shop("E", genres="unknown"),
            shop("F", genres="street|classic", price_band="high"),
        ]
        before = deepcopy(shops)
        report = assess(shops, "A", require_person_free=True)
        self.assertEqual(shops, before)
        self.assertEqual(
            report["operations"]["85"],
            [
                {"shop_id": "B", "score": 1.0, "rank": 1},
                {"shop_id": "F", "score": 50 / 85, "rank": 2},
            ],
        )
        self.assertEqual(report["operations"]["70"], [{"shop_id": "C", "score": 1.0, "rank": 1}])
        alternatives = report["sensitivity"]["operations"]["85"]["scenarios"]
        self.assertEqual(alternatives["legacy"]["top"][0]["score"], 0.85)
        self.assertEqual(alternatives["equal"]["top"][1]["score"], 0.5)
        self.assertEqual(alternatives["genre"]["top"][1]["score"], 0.5)
        self.assertEqual(report["contrasts"][0]["shop_id"], "B")
        self.assertEqual(report["references"], [])
        self.assertEqual(assess(shops, "D")["operations"], {"85": [], "70": []})
        self.assertIsNone(report["sensitivity"]["shared_vs_adjusted"])
        self.assertEqual(report["sensitivity"]["audience"], {})

    def test_all_tenth_place_ties_and_unestimable_variants(self):
        shops = [shop("T"), *[shop(str(i)) for i in range(9)]]
        shops.extend(
            [shop("X", price_band="high"), shop("Y", price_band="high"), shop("Z", genres="work")]
        )
        alt = [dict(s, price_band="unknown") if s["shop_id"] == "X" else s for s in shops]
        result = assess(shops, "T", variants={"regular": alt})
        self.assertEqual(len(result["operations"]["85"]), 11)
        self.assertEqual([x["rank"] for x in result["operations"]["85"]], [1] * 9 + [10, 10])
        stability = result["sensitivity"]["operations"]
        self.assertEqual(stability["85"]["candidates"]["X"]["unavailable"], 1)
        self.assertEqual(stability["70"]["candidates"]["X"]["top_count"], 1)
        self.assertEqual(stability["85"]["candidates"]["X"]["worst"], 10)
        self.assertIsNone(stability["70"]["candidates"]["Y"]["best"])
        self.assertEqual(stability["85"]["scenarios"]["variant:regular"]["jaccard"], 10 / 11)

    def test_source_overlaps_and_rounded_up_size_sensitivity(self):
        shops = [shop(k) for k in "ABCD"]
        result = assess(
            shops,
            "A",
            sources={"A": "web", "B": "web", "C": ["web", "list"], "D": "list"},
            sizes={"A": 900, "B": 10, "C": 12, "D": 100},
        )
        self.assertEqual(
            result["sensitivity"]["omitted"],
            {"without_source:web": ["B"], "without_source:list": ["D"], "without_largest": ["D"]},
        )
        x = result["sensitivity"]["operations"]["85"]
        self.assertEqual(x["candidates"]["D"]["unavailable"], 2)
        self.assertEqual(x["candidates"]["C"]["top_count"], x["runs"])

    def test_invalid_inputs_fail(self):
        with self.assertRaises(ValueError):
            assess([shop("A"), shop("A")], "A")
        with self.assertRaises(ValueError):
            assess([shop("A"), shop("B")], "A", variants={"broken": [shop("A")]})
        with self.assertRaises(ValueError):
            assess([shop("A"), shop("B")], "A", sizes={"B": -1})


class TestAudience(unittest.TestCase):
    def test_tied_midranks_same_channel_and_planned_target(self):
        shops = [
            shop("T"),
            shop("A"),
            shop("B"),
            shop("C", genres="work"),
            shop("D", channel="offline"),
        ]
        # Genre vector (1,0,0) vs observed (1/2,1/2,0). Midranks correlate at 1/2.
        pairs = frame("1101", "1010")
        result = assess(shops, "T", pairs=pairs)
        group = result["correlations"]["online"]
        self.assertEqual(group, {"n": 3, "rho": 0.5, "reason": None})
        self.assertEqual(result["correlations"]["offline"]["reason"], "too_few_pairs")
        self.assertEqual(result["audience"]["shared"], [])
        self.assertEqual(
            result["sensitivity"]["correlations"]["without_target"], result["correlations"]
        )
        active = assess(shops[1:], "A", pairs=pairs)
        omitted = active["sensitivity"]["correlations"]["without_target"]
        self.assertEqual(omitted["online"]["n"], 1)
        self.assertEqual(active["audience"]["jaccard"][0]["score"], 0.5)
        self.assertEqual(active["sensitivity"]["shared_vs_adjusted"]["jaccard"], 1)

    def test_constant_series_and_empty_union_are_unavailable(self):
        shops = [shop(k) for k in "ABCD"]
        result = assess(shops, "A", pairs=frame("1000", "0100"))
        self.assertEqual(
            result["correlations"]["online"], {"rho": None, "n": 5, "reason": "constant"}
        )
        result = assess(shops, "A", pairs=frame("0000"))
        self.assertEqual(result["correlations"]["online"]["n"], 0)
        self.assertEqual(result["audience"]["jaccard"], [])

    def test_missing_frame_or_mixed_denominators_are_rejected(self):
        shops = [shop(k) for k in "ABCD"]
        pairs = frame("1101", "1010")
        for bad in [pairs[:-1], pairs + pairs[:1], frame("1101", "1?10")]:
            with self.assertRaises(ValueError):
                assess(shops, "A", pairs=bad)

    def test_shared_followers_vs_account_weight(self):
        # B shares two highly connected accounts with A while C shares one specialist.
        result = assess([shop(k) for k in "ABCD"], "A", pairs=frame("1101", "1101", "1010"))
        self.assertEqual(result["audience"]["shared"][0]["shop_id"], "B")
        self.assertEqual(result["audience"]["adjusted"][0]["shop_id"], "C")
        self.assertAlmostEqual(result["audience"]["adjusted"][1]["score"], 2 / 3)
        self.assertEqual(result["sensitivity"]["shared_vs_adjusted"]["rank_change"]["C"], -2)


class TestContent(unittest.TestCase):
    def setUp(self):
        self.shops = [shop(k) for k in "ABCD"]

    def test_persistent_both_periods_leave_one_out_and_creative_constraint(self):
        shops = self.shops[:-1] + [shop("D", person_free="no")]
        result = assess(shops, "A", posts=publications(), require_person_free=True)
        self.assertEqual([r["shop_id"] for r in result["references"]], ["C"])
        self.assertEqual([r["shop_id"] for r in result["contrasts"]], ["D"])
        c = result["content"][2]
        self.assertEqual(c["early"]["likes"]["peers"], 3)
        self.assertEqual(c["early"]["likes"]["peer_median"], 2.0)
        self.assertTrue(c["persistent"])
        self.assertFalse(c["sensitive"])
        self.assertNotIn("SYNTH_", json.dumps(result, allow_nan=False))

    def test_unknown_or_zero_denominator_no_imputation(self):
        for value in (None, 0):
            posts = publications()
            posts[-1]["followers"] = value
            result = assess(self.shops, "A", posts=posts)
            d = result["content"][-1]
            self.assertIsNone(d["persistent"])
            self.assertEqual(d["late"]["likes"]["exact"], 4)
            self.assertEqual(d["late"]["likes"]["visible"], 5)
            self.assertIsNone(d["late"]["likes"]["per_1000"])
            self.assertEqual(result["references"], [])

    def test_no_combining_across_formats_dates_or_special_posts(self):
        for name, value in [
            ("observed_on", "2026-12-30"),
            ("format", "reel"),
            ("purpose", "sale"),
            ("special", True),
            ("comments", None),
        ]:
            posts = publications()
            posts[-1][name] = value
            result = assess(self.shops, "A", posts=posts)
            self.assertEqual(result["references"], [])
        special = assess(self.shops, "A", posts=publications(special=True))
        self.assertEqual(special["references"], [])
        self.assertTrue(special["content"][-1]["persistent"])

    def test_zero_is_observed_and_boundary_dates_are_inclusive(self):
        result = assess(self.shops, "A", posts=publications(periods=(6, 7, 90, 91), comments=0))
        self.assertEqual(len(result["references"]), 2)
        c = result["content"][2]
        self.assertEqual(c["early"]["n"], 5)
        self.assertEqual(c["late"]["n"], 5)
        self.assertEqual(c["late"]["comments"]["raw_median"], 0)
        self.assertTrue(c["late"]["comments"]["meets"])

    def test_rate_not_raw_and_one_period_does_not_suffice(self):
        posts = publications()
        for row in posts:
            if row["shop_id"] == "D" and row["age_days"] == 49:
                row["followers"] = 4000
        result = assess(self.shops, "A", posts=posts)
        d = result["content"][-1]
        self.assertFalse(d["persistent"])
        self.assertEqual(d["early"]["likes"]["per_1000"], 1)
        self.assertTrue(d["late"]["meets"])

    def test_event_and_weekly_sensitivity(self):
        posts = publications(periods=(60, 48))
        posts += publications(periods=(49,), event=True)
        for row in posts:
            if row["shop_id"] == "D" and row["age_days"] == 60:
                row["likes"] = 0
            if row["shop_id"] == "D" and row["event"]:
                row["likes"] = 99
        d = assess(self.shops, "A", posts=posts)["content"][-1]
        self.assertTrue(d["persistent"])
        self.assertTrue(d["sensitive"])
        self.assertEqual(d["early"]["weeks"], {"7": True, "8": False})
        self.assertFalse(d["early"]["no_event"])

    def test_leave_one_out_keeps_exact_fractional_ties(self):
        # 0.15 equals the mean of 0.1 and 0.2. Binary floats would reject this shop.
        shops = self.shops + [shop("E")]
        posts = publications(codes="ABCDE", followers=20000, comments=0)
        for row in posts:
            row["likes"] = {"A": 0, "B": 2, "C": 3, "D": 4, "E": 8}[row["shop_id"]]
        report = assess(shops, "A", posts=posts)
        c = report["content"][2]
        self.assertTrue(c["persistent"])
        self.assertEqual(c["late"]["likes"]["peer_median"], 0.15)
        json.dumps(report, allow_nan=False)

    def test_no_stories_or_livestreams_in_feed_benchmarks(self):
        for kind in ["story", "live"]:
            result = assess(self.shops, "A", posts=publications(format=kind))
            self.assertEqual(result["content"], [])

    def test_no_duplicate_or_invalid_row(self):
        posts = publications()
        for p in [posts[0], dict(posts[0], post_id="p2", comments=-1)]:
            with self.assertRaises(ValueError):
                assess(self.shops, "A", posts=posts + [p])
