"""Offline protocol report checks using fabricated aggregates and labels."""

import json
import re
import unittest
from base64 import b64encode
from hashlib import sha256
from html.parser import HTMLParser

from vintage_market_graph.analysis import analyze
from vintage_market_graph.cluster import cluster
from vintage_market_graph.positioning import assess
from vintage_market_graph.study_report import render_study


def sample(route):
    ids = [f"S{i:02}" for i in range(1, 7)]
    rows = {
        f"Respondent{i:02}": {s: int((s in ids[:3]) == (i < 24) or i >= 48) for s in ids}
        for i in range(60)
    }
    shops = [
        {
            "shop_id": s,
            "name": "가상점 " + s,
            "genres": "kitsch|street" if s in ids[:3] else "workwear",
            "price_band": "low" if s in ids[:5] else "unknown",
            "person_free": "yes" if s in ids[:2] else "no",
            "channel": "online",
            "source": "HiddenField",
        }
        for s in ids
    ]
    if route == "A":
        rows, pairs = {}, []
    elif route == "B":
        rows = {"Respondent01": {s: 1 if s in ids[:2] else None for s in ids}}
        pairs = [{"a": ids[0], "b": ids[1], "shared": 1}]
    else:
        pairs = analyze(rows, ids)
    posts = [
        {
            "shop_id": s,
            "post_id": f"PrivatePost{i}",
            "age_days": 8 + i * 7,
            "observed_on": "2026-12-29",
            "purpose": "신상품",
            "format": "사진",
            "event": False,
            "special": False,
            "likes": 12,
            "comments": 3,
            "followers": 100,
        }
        for i in range(12)
        for s in ids
    ]
    return {
        "synthetic": True,
        "target": ids[0],
        "shops": shops,
        "route": route,
        "observations": rows,
        "pairs": pairs,
        "cluster": cluster(rows, ids, route=route),
        "positioning": assess(
            shops,
            ids[0],
            pairs=pairs if route in ("C", "D") else None,
            posts=posts,
            require_person_free=True,
        ),
    }


def payload(html):
    return json.loads(
        re.search(r'<script id="study" type="application/json">(.*?)</script>', html, re.S)[1]
    )


class Tags(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = 0
        self.tags = set()
        self.ids = []

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        self.scripts += int(tag == "script")
        if "id" in dict(attrs):
            self.ids.append(dict(attrs)["id"])


class StudyReport(unittest.TestCase):
    def test_shops_only_has_no_graph_or_audience_ranking(self):
        data = sample("A")
        text = render_study(data)
        self.assertIn("합성 예제", text)
        self.assertIn("판매처 탐색", text)
        self.assertIn("가격대 미확인 · 보조 비교", text)
        self.assertIn("순위 범위", text)
        self.assertIn("신상품 · 사진", text)
        self.assertIn("앞 42일 · 6건 · 좋아요 120.0 · 댓글 30.0", text)
        self.assertIn("뒤 42일 · 6건", text)
        self.assertNotIn("<canvas", text)
        self.assertNotIn("<h2>기준 브랜드와 겹치는 관심층", text)
        self.assertEqual(payload(text)["links"], [])
        data["synthetic"] = False
        internal = render_study(data)
        self.assertIn("내부 검토용", internal)
        self.assertNotIn("합성 예제", internal)

    def test_partial_frame_only_displays_observed_counts(self):
        data = sample("B")
        data["pairs"][0]["jaccard"] = 0.75
        data["pairs"].append({"a": "S01", "b": "S03", "shared": 0})
        text = render_study(data)
        self.assertIn("일부 팔로우 확인", text)
        self.assertIn("군집 판정 보류", text)
        self.assertNotIn("<h2>기준 브랜드와 겹치는 관심층", text)
        self.assertNotIn("재표집 결과", text)
        body = payload(text)
        self.assertFalse(body["comparable"])
        self.assertEqual(body["groups"], [])
        self.assertEqual(body["links"], [["S01", "S02", 1, None]])

    def test_common_panel_reports_groups_sensitivity_and_visible_links(self):
        data = sample("D")
        text = render_study(data)
        self.assertIn("기준 브랜드와 겹치는 관심층", text)
        self.assertIn("군집 2 · 3곳", text)
        self.assertIn("재표집 200회", text)
        self.assertIn("순위 상관", text)
        self.assertIn("겹침 비율", text)
        body = payload(text)
        self.assertTrue(body["comparable"])
        self.assertEqual(len(body["links"]), 15)
        self.assertEqual(body["groups"], data["cluster"]["groups"])
        self.assertTrue(all(x[2] > 0 and 0 < x[3] <= 1 for x in body["links"]))
        for private in ("Respondent", "HiddenField", "PrivatePost"):
            self.assertNotIn(private, text)
        data["cluster"].update(status="withheld", reason="unstable")
        withheld = render_study(data)
        self.assertIn("75%에 못 미치는", withheld)
        self.assertEqual(payload(withheld)["groups"], [])

    def test_strings_are_text_only_with_a_single_trusted_program(self):
        data = sample("A")
        label = '가상점 </script><em>표기</em> & "A"'
        for s in data["shops"]:
            s["name"] = label
        text = render_study(data)
        t = Tags()
        t.feed(text)
        self.assertEqual(t.scripts, 2)
        self.assertNotIn("em", t.tags)
        self.assertEqual(len(set(t.ids)), len(t.ids))
        self.assertIn("&lt;em&gt;", text)
        self.assertEqual(payload(text)["labels"]["S01"]["name"], label)
        self.assertIn("default-src 'none'", text)
        self.assertNotIn(".innerHTML", text)
        script = re.search(r"<script>(.*?)</script>", text, re.S)[1]
        digest = b64encode(sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + digest + "'", text)

    def test_planned_brand_stays_outside_the_observed_network(self):
        data = sample("B")
        data["measurements"] = {
            "profiles": {"S01": {"planned": True, "category": "01", "target_price_krw": 25000}}
        }
        data["pairs"] = [{"a": "S02", "b": "S03", "shared": 3}]
        data["coverage"] = {"rows": 6, "missing": 13}
        text = render_study(data)
        self.assertIn("기획 브랜드", text)
        self.assertIn("미확인 13칸", text)
        body = payload(text)
        self.assertEqual(body["labels"]["S01"]["summary"], "아우터 목표가 25,000원")
        self.assertNotIn("S01", body["roster"])

    def test_invalid_link_or_crossed_routes_rejected(self):
        data = sample("B")
        data["route"] = "D"
        with self.assertRaises(ValueError):
            render_study(data)
        data["route"] = "B"
        data["pairs"][0]["b"] = "Z99"
        with self.assertRaises(ValueError):
            render_study(data)
