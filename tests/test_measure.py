"""Synthetic product-led positioning, missing price and first-frame counterexamples."""

import json
import unittest
from copy import deepcopy
from datetime import date, timedelta

from vintage_market_graph.measure import image_metrics, measure, pilot
from vintage_market_graph.positioning import assess

T = "2026-12-29"


def shop(key, **kw):
    return {
        "shop_id": key,
        "name": "Test " + key,
        "channel": "online",
        "price_band": "low",
        "person_free": "yes",
        "genres": "uncorroborated",
        **kw,
    }


def item(k, i, price=10000, category="01", *, age=1, **kw):
    return {
        "shop_id": k,
        "product_id": f"ITEM_{i:03}",
        "listed_on": (date.fromisoformat(T) - timedelta(days=age)).isoformat(),
        "category": category,
        "price_krw": price,
        "full_price_krw": price,
        "tags": ["work"],
        **kw,
    }


def post(k, i, **kw):
    return {
        "shop_id": k,
        "post_id": f"POST_{i:03}",
        "age_days": i,
        "observed_on": T,
        "person": False,
        "background": "white",
        "composition": "flat",
        "type_position": "top",
        "product": True,
        "likes": 10,
        "comments": 2,
        "followers": 1000,
        "purpose": "new",
        "format": "image",
        "event": False,
        "special": False,
        **kw,
    }


def prices(codes="ABC", n=5):
    return [item(k, j, 10000 * (i + 1)) for i, k in enumerate(codes) for j in range(n)]


class TestPilotAndImages(unittest.TestCase):
    def test_pilot_keeps_first_discovery_order_and_underfilled_channels(self):
        batch = [
            shop("Plan", planned=True),
            shop("A"),
            shop("A"),
            shop("B", channel="both"),
            shop("C"),
            shop("D"),
            shop("E"),
            shop("E", channel="both"),
            shop("F", channel="offline"),
            shop("G", channel="unknown"),
        ]
        self.assertEqual(pilot(batch), ["A", "B", "C", "D", "F", "G"])
        shops = [
            shop(f"{c}{i}", channel=c)
            for i in range(5)
            for c in ("online", "offline", "both", "unknown")
        ]
        self.assertEqual(pilot(shops), [s["shop_id"] for s in shops[:12]])

    def test_hsv_channels_range_median_and_interpolation(self):
        self.assertEqual(
            image_metrics([[[0, 0, 0]]]), {"s_median": 0.0, "v_median": 0.0, "v_p90_p10": 0.0}
        )
        pixels = [[[0, 0, 0], [200, 100, 150], [0, 255, 40]]]
        values = image_metrics(pixels)
        self.assertEqual(values["s_median"], 0.5)
        self.assertAlmostEqual(values["v_median"], 200 / 255)
        self.assertAlmostEqual(values["v_p90_p10"], 0.8)
        self.assertEqual(values, image_metrics([[[x / 255 for x in rgb] for rgb in pixels[0]]]))

    def test_uncontrolled_color_formats_do_not_enter_comparisons(self):
        for invalid in (
            [],
            [[[0, 0, 0, 255]]],
            [[0, 0, 0]],
            [[[256, 0, 0]]],
            [[[0, -1, 0]]],
            [[[2.0, 0.0, 0.0]]],
            [[[float("nan"), 0, 0]]],
        ):
            with self.assertRaises(ValueError):
                image_metrics(invalid)


class TestProducts(unittest.TestCase):
    def test_no_inference_without_product_or_post_evidence(self):
        rows = [shop("A"), shop("B")]
        result = measure(rows, [], [], "A", as_of=T)
        self.assertIsNone(result["category"])
        self.assertIsNone(result["cutpoints_krw"])
        for row in result["shops"]:
            for field in ("genres", "price_band", "person_free"):
                self.assertEqual(row[field], "unknown")
        self.assertEqual(assess(result["shops"], "A")["operations"], {"85": [], "70": []})

    def test_official_first_dedup_boundary_and_twenty_item_cut(self):
        rows = [item("A", i, 1000, age=1) for i in reversed(range(1, 21))]
        rows += [
            item("A", 21, age=1, tags=["extra"]),
            item("A", 1, tags=["duplicate"]),
            item("A", 22, age=0),
            item("A", 23, age=91),
            item("A", 24, listed_on=None),
        ]
        rows += [item("B", i, age=90) for i in range(5)]
        rows += [item("B", i, age=91) for i in range(5, 7)]
        result = measure([shop("A"), shop("B")], rows, [], "A", as_of=T)
        a, b = result["profiles"].values()
        self.assertEqual(a["product_count"], 20)
        self.assertEqual(a["tag_counts"], {"work": 20})
        self.assertEqual(a["undated"], 1)
        self.assertEqual(b["product_count"], 5)
        self.assertIsNone(result["cutpoints_krw"])

    def test_genre_thresholds_count_distinct_items_with_all_items_as_denominator(self):
        rows = [item("A", i, tags=["x", "x", "y", "z"]) for i in range(2)]
        rows += [item("A", i, tags=["y", "z"]) for i in range(2, 4)]
        rows += [item("A", i, tags=["z"]) for i in range(4, 6)]
        rows += [item("A", i, tags=None) for i in range(6, 20)]
        rows += [item("B", i) for i in range(4)]
        rows += [item("C", i, tags=[] if i else ["one"]) for i in range(5)]
        res = measure([shop(k) for k in "ABC"], rows, [], "A", as_of=T)
        self.assertEqual(res["shops"][0]["genres"], "y|z")
        self.assertEqual(res["variants"]["genres10"][0]["genres"], "x|y|z")
        self.assertEqual(res["variants"]["genres30"][0]["genres"], "z")
        self.assertEqual(res["profiles"]["A"]["unclassified"], 14)
        self.assertEqual(res["profiles"]["A"]["tag_counts"]["x"], 2)
        self.assertEqual(res["shops"][1]["genres"], "unknown")
        self.assertEqual(res["shops"][2]["genres"], "unknown")

    def test_compare_focal_category_and_interpolate_tertiles(self):
        rows = prices()
        rows += [item("A", i, 100000, "02") for i in range(5, 10)]
        rows += [item("B", i, 750, "03") for i in range(5, 15)]
        rows += [item("D", i, None if i == 4 else 12000) for i in range(5)]
        res = measure([shop(k) for k in "ABCD"], rows, [], "A", as_of=T)
        self.assertEqual(res["category"], "01")
        self.assertEqual(res["profiles"]["B"]["category"], "03")
        self.assertEqual(res["profiles"]["B"]["median_price_krw"], 20000)
        self.assertEqual(res["profiles"]["D"]["price_count"], 4)
        self.assertEqual(res["cutpoints_krw"], [50000 / 3, 70000 / 3])
        self.assertEqual([s["price_band"] for s in res["shops"]], ["low", "mid", "high", "unknown"])

    def test_regular_price_does_not_substitute_a_discounted_item_or_unknown_price(self):
        rows = prices("ABCD")
        rows[0]["full_price_krw"] = 11000
        rows[-1]["full_price_krw"] = None
        res = measure([shop(k) for k in "ABCD"], rows, [], "A", as_of=T)
        self.assertEqual(res["cutpoints_krw"], [20000, 30000])
        self.assertIsNone(res["regular_cutpoints_krw"])
        self.assertEqual(res["profiles"]["A"]["regular_count"], 4)
        self.assertEqual(res["profiles"]["D"]["regular_count"], 4)
        self.assertTrue(all(s["price_band"] == "unknown" for s in res["variants"]["no_sale"]))

    def test_equal_cutpoints_suspend_every_band(self):
        result = measure(
            [shop(k) for k in "ABC"],
            [item(k, i, 3333) for k in "ABC" for i in range(5)],
            [],
            "B",
            as_of=T,
        )
        self.assertIsNone(result["cutpoints_krw"])
        self.assertTrue(all(row["price_band"] == "unknown" for row in result["shops"]))

    def test_planned_anchor_does_not_change_price_distribution_or_fabricate_posts(self):
        rows = [shop(k) for k in "ABCD"] + [
            shop("P", planned=True, category="01", genres="work", price_krw=30000)
        ]
        result = measure(rows, prices("ABCD"), [], "P", as_of=T)
        self.assertEqual(result["cutpoints_krw"], [20000, 30000])
        self.assertEqual(result["shops"][-1]["price_band"], "mid")
        self.assertEqual(result["shops"][-1]["person_free"], "unknown")
        self.assertNotIn("median_price_krw", result["profiles"]["P"])
        self.assertNotIn("planned", result["shops"][-1])
        with self.assertRaises(ValueError):
            measure(rows, prices("ABCDP"), [], "P", as_of=T)
        with self.assertRaises(ValueError):
            measure(rows, prices("ABCD"), [post("P", 10)], "P", as_of=T)

    def test_invalid_data_rejected(self):
        for bad in [
            item("A", 3, price=-1),
            item("A", 3, category="00"),
            item("A", 3, tags="work"),
            item("A", 3, tags=["a|b"]),
            item("Z", 3),
        ]:
            with self.assertRaises(ValueError):
                measure([shop("A")], [bad], [], "A", as_of=T)


class TestFirstFrames(unittest.TestCase):
    def profile(self, posts):
        return measure([shop("A")], [], posts, "A", as_of=T)["profiles"]["A"]

    def test_partial_hidden_body_and_product_only(self):
        rows = [post("A", i) for i in range(1, 12)]
        self.assertEqual(self.profile(rows)["person_free"], "unknown")
        self.assertEqual(self.profile(rows[:4] + [post("A", 12, person=True)])["person_free"], "no")
        self.assertEqual(
            self.profile(rows + [post("A", 12, person=None)])["person_free"], "unknown"
        )
        rows += [
            post("A", 12, person=True, product=False),
            post("A", 13),
            post("A", 14, person=True),
        ]
        self.assertEqual(self.profile(rows)["person_free"], "yes")

    def test_grid_modes_coverage_and_exclusions(self):
        rows = [post("A", i, background="white" if i <= 6 else "black") for i in range(1, 10)]
        rows[2]["composition"] = None
        self.assertIsNone(self.profile(rows[:8])["grid"])
        rows += [
            post("A", 1, person=True),
            post("A", 0),
            post("A", 91),
            post("A", 10, format="story"),
        ]
        profile = self.profile(rows)
        self.assertEqual(profile["post_count"], 9)
        grid = profile["grid"]
        self.assertEqual(grid["background"]["modes"], ["white"])
        self.assertEqual(grid["background"]["share"], 6 / 9)
        self.assertEqual(grid["cells"][2][2]["background"], "black")
        self.assertEqual(grid["composition"]["known"], 8)
        self.assertIsNone(grid["composition"]["share"])
        self.assertEqual(grid["type_position"]["share"], 1)
        self.assertNotIn("POST_", json.dumps(grid))

    def test_product_to_reference_end_to_end_is_repeatable(self):
        shops = [shop(k) for k in "ABCD"]
        products = prices("ABCD")
        posts = [
            post(k, i, person=k == "D") for k in "ABCD" for i in [*range(7, 13), *range(49, 55)]
        ]
        before = deepcopy((shops, products, posts))
        m = measure(shops, products, posts, "A", as_of=T)
        self.assertEqual(m, measure(shops, products[::-1], posts[::-1], "A", as_of=T))
        result = assess(
            m["shops"], "A", posts=posts, variants=m["variants"], require_person_free=True
        )
        self.assertEqual([r["shop_id"] for r in result["references"]], ["B", "C"])
        self.assertEqual([r["shop_id"] for r in result["contrasts"]], ["D"])
        self.assertEqual(before, (shops, products, posts))
        self.assertNotIn("ITEM_", json.dumps(m, allow_nan=False))
