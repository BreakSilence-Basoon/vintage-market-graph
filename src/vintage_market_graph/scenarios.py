"""Deterministic field-scale miniatures. These patterns are engineered, not estimated."""

from datetime import date, timedelta


def example(route="D", *, planned=False):
    """A product/creative study, a partial list, a census and a panel use separate inputs."""
    if route not in ("A", "B", "C", "D"):
        raise ValueError("unknown route")
    today = date(2026, 12, 29)
    codes = [f"S{i:02}" for i in range(1, 16)]
    products = []
    posts = []
    shops = []
    sources = {}
    for i, k in enumerate(codes):
        block = i // 5
        shops.append(
            dict(
                shop_id=k,
                name=f"가상 {i + 1:02}",
                channel=["online", "online", "both", "offline", "online"][i % 5],
                genres="unknown",
                price_band="unknown",
                person_free="unknown",
            )
        )
        sources[k] = [("event", "directory", "web")[i % 3]] + (["community"] if i % 2 else [])
        for j in range(20):
            price = 22000 + 3500 * (i % 5) + block * 12000 + 500 * j
            tags = [("romantic", "workwear", "sport")[block]]
            if j % 4 == i % 4 and i % 2:
                tags.append("layering")
            if j < 4 and i % 3:
                tags.append("denim")
            products.append(
                dict(
                    shop_id=k,
                    product_id=f"I{j:02}",
                    category="01" if j < 14 else "02",
                    tags=tags,
                    price_krw=price if i != 13 else None,
                    full_price_krw=price if j % 4 else price + 3000,
                    listed_on=str(today - timedelta(days=j + 1)),
                )
            )
        for j in range(16):
            performance = [8, 14, 12, 6, 10][i % 5] + block
            posts.append(
                dict(
                    shop_id=k,
                    post_id=f"P{j:02}",
                    observed_on=str(today),
                    age_days=8 + j % 8 * 4 + 42 * (j // 8),
                    purpose="product",
                    format="image",
                    product=True,
                    person=i % 5 == 2,
                    background=["plain", "dark", "plain"][block],
                    composition="flat" if i % 5 != 2 else "worn",
                    type_position="absent",
                    likes=performance * 8 + j % 5,
                    comments=performance + j % 2,
                    followers=1000 + block * 90,
                    special=j % 8 == 7,
                    event=False,
                )
            )
    target = codes[0]
    if planned:
        target = "PLAN"
        shops.append(
            dict(
                shop_id=target,
                name="가상 기획점",
                channel="online",
                genres="romantic",
                price_band="unknown",
                person_free="unknown",
                planned=True,
                category="01",
                price_krw=30000,
            )
        )
    rows = {}
    if route != "A":
        for n in range(180):
            # Three artificial blocks plus broad and narrow interests.
            row = {
                k: int(
                    i // 5 == n // 48 or n in range(144, 156) or (n >= 156 and i == (n - 156) % 15)
                )
                for i, k in enumerate(codes)
            }
            if route == "D" and n >= 176:
                row[codes[-1]] = None
            if route == "B":
                row = {
                    k: 1 if value == 1 and (i + 2 * n) % 5 else None
                    for i, (k, value) in enumerate(row.items())
                }
            rows[f"U{n:04}"] = row
    return {
        "synthetic": True,
        "as_of": str(today),
        "shops": shops,
        "target": target,
        "products": products,
        "posts": posts,
        "sources": sources,
        "require_person_free": True,
        "observations": rows,
        "frame": {
            "route": route,
            "source_id": "FICTION",
            "reviewed": True,
            "roster": codes,
            "complete_lists": route == "C",
            "common_sample": route == "D",
            "single_shop_recruitment": False,
            "common_snapshot": True,
            "absence_verified": route != "B",
        },
    }
