"""Shop matching examples with explicit observed and unknown attributes."""

import unittest

from vintage_market_graph.position import rank


class TestPosition(unittest.TestCase):
    def setUp(self) -> None:
        self.focus = {
            "shop_id": "s1",
            "name": "Example",
            "genres": "kitsch|gyaru",
            "channel": "online",
            "price_band": "low",
            "person_free": "yes",
        }

    def test_exact_weights_and_genre_jaccard(self) -> None:
        second = dict(self.focus, shop_id="s2", genres="street|gyaru", price_band="mid")
        third = dict(self.focus, shop_id="s3", person_free="no", channel="both")
        peers = rank([second, self.focus, third], "s1")
        self.assertEqual([p["shop_id"] for p in peers], ["s2", "s3"])
        self.assertAlmostEqual(peers[0]["score"], (40 / 3 + 30 + 15) / 100)
        self.assertEqual(peers[0]["coverage"], 1)
        self.assertEqual(peers[1]["score"], 0.55)

    def test_minimum_coverage_and_normalization(self) -> None:
        exact = dict(self.focus, shop_id="s2", channel="unknown", price_band="high")
        sparse = dict(self.focus, shop_id="s3", channel="unknown", person_free="")
        peers = rank([self.focus, exact, sparse], "s1")
        self.assertEqual(peers, [{"shop_id": "s2", "score": 55 / 70, "coverage": 0.7}])

    def test_unknown_on_either_side_is_excluded(self) -> None:
        focus = dict(self.focus, price_band="unknown", person_free="")
        second = dict(self.focus, shop_id="s2", genres="street", price_band="unknown")
        third = {"shop_id": "s3", "channel": "online", "genres": "street"}
        for shop in (second, third):
            with self.subTest(shop=shop):
                peer = rank([focus, shop], "s1")[0]
                self.assertEqual(peer["coverage"], 0.70)
                self.assertEqual(peer["score"], 30 / 70)

    def test_no_genres_means_no_comparison_in_either_direction(self) -> None:
        for genres in ("", " | ", "unknown"):
            shops = [self.focus, dict(self.focus, shop_id="s2", genres=genres)]
            self.assertEqual(rank(shops, "s1"), [])
            self.assertEqual(rank(shops, "s2"), [])

    def test_order_for_ties_and_duplicate_genre_tags(self) -> None:
        third = dict(self.focus, shop_id="s3", genres="gyaru|kitsch|gyaru", person_free="unknown")
        second = dict(self.focus, shop_id="s2", name="Unrelated")
        self.assertEqual(
            rank([self.focus, third, second], "s1"),
            [
                {"shop_id": "s3", "score": 1.0, "coverage": 0.85},
                {"shop_id": "s2", "score": 1.0, "coverage": 1.0},
            ],
        )

    def test_fully_observed_disagreement_retains_zero_score(self) -> None:
        second = dict(
            self.focus,
            shop_id="s2",
            genres="street",
            channel="offline",
            price_band="high",
            person_free="no",
        )
        peers = rank([self.focus, second], "s1")
        self.assertEqual(peers, [{"shop_id": "s2", "score": 0, "coverage": 1}])

    def test_unknown_target_is_an_error(self) -> None:
        with self.assertRaises(ValueError):
            rank([self.focus], "missing")
