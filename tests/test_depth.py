"""Synthetic protocol v1.2 checks."""

import unittest
from collections import Counter

from vintage_market_graph.depth import depth_limit, draw_validation
from vintage_market_graph.discovery import describe_pass


class DepthTest(unittest.TestCase):
    def test_frozen_frame(self):
        labels = ["prior"] * 77 + ["known"] * 70 + ["unknown"] * 685
        frame = {f"S{i:04}": label for i, label in enumerate(labels)}
        chosen = draw_validation(frame, seed="example")
        self.assertEqual(Counter(frame[x] for x in chosen), {"known": 4, "unknown": 38})
        self.assertEqual(chosen, draw_validation(dict(reversed(frame.items())), seed="example"))
        total = sum(
            depth_limit(d, validation=x in chosen)
            for x in frame
            for d in ("followers", "following")
        )
        self.assertEqual(total, 439100)
        self.assertEqual(depth_limit("following", validation=True), 50)

    def test_invalid_frames_do_not_fall_back_to_previous_visits(self):
        with self.assertRaises(ValueError):
            draw_validation({"S": "prior"}, seed="example", size=1)
        with self.assertRaises(ValueError):
            draw_validation({"S": "missing"}, seed="example", size=1)
        with self.assertRaises(ValueError):
            depth_limit("unknown")
        self.assertEqual(
            draw_validation({"S": "unknown", "T": "known"}, seed="example", size=1), {"T"}
        )

    def test_late_discovery(self):
        ids = [f"U{i}" for i in range(1, 1002)]
        observed = [ids[0], *ids]
        anchor = {"U451", "U780", "U1000", "U1001"}

        def window(rows, depth, order="saved"):
            return describe_pass(anchor, rows, exact_display=None, depth=depth, order=order)[
                "window"
            ]

        self.assertEqual(window(observed, 450)["first_shared"], 0)
        self.assertEqual(window(observed, 1000)["first_shared"], 3)
        self.assertIsNone(window(observed[:450], 450))
        self.assertIsNone(window(observed, 450, "unknown"))
        self.assertEqual(len(observed), 1002)
