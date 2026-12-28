"""Derive one focal-category comparison and a feed profile per shop.

Rows must be in authoritative-source-first order, with stable item IDs across
outlets. Tags have already passed the source or two-cue check. Unknowns stay
unknown. All visual observations refer to the first frame of each post.
"""

from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date
from fractions import Fraction
from statistics import median

import numpy as np

from .inputs import CHANNELS, SHOP_FIELDS

_CATEGORIES = {"01", "02", "03", "04", "05"}
_LAYOUT = ("background", "composition", "type_position")
_UNKNOWN = "unknown"


def pilot(shops: Iterable[dict]) -> list[str]:
    """First three distinct observed brands per channel in discovery order."""
    seen = set()
    counts = Counter()
    result = []
    for row in shops:
        key = row["shop_id"]
        if row.get("planned") or key in seen:
            continue
        channel = row["channel"]
        if channel not in CHANNELS:
            raise ValueError("invalid channel in pilot")
        seen.add(key)
        if counts[channel] < 3:
            result.append(key)
            counts[channel] += 1
    return result


def image_metrics(rgb) -> dict[str, float]:
    """Describe one approved sRGB first frame without resizing or cropping.

    Accept integer channels 0..255 or normalized floating-point channels 0..1.
    The caller must provide consistently framed images from a common source.
    HSV is computed on encoded sRGB, with zero saturation at black.
    """
    array = np.asarray(rgb)
    if array.ndim != 3 or not array.size or array.shape[-1] != 3 or array.dtype.kind not in "iuf":
        raise ValueError("expected nonempty height by width by 3 sRGB pixels")
    scale = 1 if array.dtype.kind == "f" else 255
    if not np.isfinite(array).all() or array.min() < 0 or array.max() > scale:
        raise ValueError("expected channels in 0..255 (int) or 0..1 (float)")
    v = array.max(axis=2).astype(np.float64) / scale
    low = array.min(axis=2).astype(np.float64) / scale
    s = np.divide(v - low, v, out=np.zeros_like(v), where=v > 0)
    p10, p50, p90 = np.quantile(v, [0.1, 0.5, 0.9], method="linear")
    return {"s_median": float(np.median(s)), "v_median": float(p50), "v_p90_p10": float(p90 - p10)}


def _price(x):
    if x is not None and (type(x) is not int or x < 0):
        raise ValueError("use nonnegative integer KRW or None")
    return x


def _unique(rows, id_field, active):
    """The same item posted on multiple channels is counted once."""
    active = set(active)
    seen = set()
    for row in rows:
        shop, key = row["shop_id"], row[id_field]
        if shop not in active or not isinstance(key, str) or not key.strip():
            raise ValueError("invalid or unobserved shop or missing record ID")
        if (shop, key) not in seen:
            seen.add((shop, key))
            yield row


def _sample_products(products, active, as_of):
    items = defaultdict(list)
    undated = Counter()
    for item in _unique(products, "product_id", active):
        key = item["shop_id"]
        if item["listed_on"] in (None, "", _UNKNOWN):
            undated[key] += 1
            continue
        age = (as_of - date.fromisoformat(item["listed_on"])).days
        if not 1 <= age <= 90:
            continue
        if item["category"] not in _CATEGORIES:
            raise ValueError("expected category code 01 through 05")
        _price(item["price_krw"])
        _price(item["full_price_krw"])
        tags = item["tags"]
        if tags is not None and (
            not isinstance(tags, list)
            or any(
                not isinstance(t, str) or not t.strip() or "|" in t or t != t.strip() for t in tags
            )
        ):
            raise ValueError("tags must be a list of reviewed labels or None")
        items[key].append((age, item["product_id"], item))
    return {key: [item for _, _, item in sorted(items[key])[:20]] for key in active}, undated


def _dominant(items):
    counts = Counter(row["category"] for row in items)
    return min(counts, key=lambda k: (-counts[k], k), default=None)


def _genres(items):
    counts = Counter()
    unclassified = 0
    for row in items:
        tags = set(row["tags"] or ()) - {_UNKNOWN}
        unclassified += not tags
        counts.update(tags)
    total = len(items)
    levels = {}
    for percent in (10, 20, 30):
        accepted = sorted(
            k for k, n in counts.items() if total >= 5 and n >= 2 and n * 100 >= percent * total
        )
        levels[str(percent)] = "|".join(accepted) or _UNKNOWN
    return {
        "tag_counts": dict(sorted(counts.items())),
        "unclassified": unclassified,
        "classified": total - unclassified,
        "genres_by_threshold": levels,
        "genres": levels["20"],
    }


def _prices(items, category, *, regular=False):
    values = [
        p["price_krw"]
        for p in items
        if p["category"] == category
        and p["price_krw"] is not None
        and (not regular or p["price_krw"] == p["full_price_krw"])
    ]
    return len(values), median(values) if len(values) >= 5 else None


def _cutpoints(values):
    """Linear interpolation at 1 + (n - 1) p, one median per observed shop."""
    ordered = sorted(Fraction(v) for v in values if v is not None)
    if len(ordered) < 3:
        return None

    def quantile(k):
        index, remainder = divmod((len(ordered) - 1) * k, 3)
        return ordered[index] + (ordered[index + 1] - ordered[index]) * remainder / 3

    low, high = quantile(1), quantile(2)
    return (low, high) if low != high else None


def _band(price, thresholds):
    if price is None or thresholds is None:
        return _UNKNOWN
    low, high = thresholds
    return "low" if price <= low else "mid" if price <= high else "high"


def _grid(rows):
    """Require nine first frames. No category credit for missing observations."""
    if len(rows) < 9:
        return None
    cells = [{k: (p.get(k) or _UNKNOWN) for k in _LAYOUT} for p in rows[:9]]
    report = {"cells": [cells[i : i + 3] for i in (0, 3, 6)]}
    for field in _LAYOUT:
        counts = Counter(p[field] for p in cells if p[field] != _UNKNOWN)
        known = sum(counts.values())
        mode = max(counts.values(), default=0)
        report[field] = {
            "known": known,
            "modes": sorted(v for v, n in counts.items() if n == mode) if known == 9 else [],
            "share": mode / 9 if known == 9 else None,
        }
    return report


def _feed(posts, active, as_of):
    by_shop = defaultdict(list)
    for p in _unique(posts, "post_id", active):
        age = p["age_days"]
        if type(age) is not int:
            raise ValueError("expected an integer number of days before the reference date")
        if not 1 <= age <= 90:
            continue
        if p.get("format") in ("story", "live"):
            continue
        if type(p["product"]) is not bool or (
            p["person"] is not None and type(p["person"]) is not bool
        ):
            raise ValueError("expected product flag and explicit visibility or None")
        if p.get("observed_on") and (as_of - date.fromisoformat(p["observed_on"])).days > age:
            raise ValueError("post observed before its publication")
        by_shop[p["shop_id"]].append(p)
    profiles = {}
    for key in active:
        ordered = sorted(by_shop[key], key=lambda p: (p["age_days"], p["post_id"]))
        visible = [p["person"] for p in ordered if p["product"]][:12]
        flag = _UNKNOWN
        if True in visible:
            flag = "no"
        elif len(visible) == 12 and None not in visible:
            flag = "yes"
        profiles[key] = {
            "post_count": len(ordered),
            "product_post_count": len(visible),
            "person_free": flag,
            "grid": _grid(ordered),
        }
    return profiles


def measure(
    shops: list[dict],
    products: Iterable[dict],
    posts: Iterable[dict],
    target: str,
    *,
    as_of: str,
) -> dict:
    """Produce shops and alternate classifications for positioning.assess.

    A planned anchor is the only row allowed to set planned=True. Its genres,
    price and category are declared targets, never extra observations. An
    existing shop without product evidence gets no inferred price or style.
    """
    ref = date.fromisoformat(as_of)
    index = {s["shop_id"]: s for s in shops}
    if target not in index or len(index) != len(shops):
        raise ValueError("expected distinct shops and one target")
    for k, row in index.items():
        if row["channel"] not in CHANNELS or type(row.get("planned", False)) is not bool:
            raise ValueError("invalid channel or planned status")
        if k != target and row.get("planned"):
            raise ValueError("only the target may be planned")
    anchor = index[target]
    planned = anchor.get("planned", False)
    active = [k for k in index if not (planned and k == target)]
    samples, undated = _sample_products(products, active, ref)
    category = anchor["category"] if planned else _dominant(samples[target])
    if planned and category not in _CATEGORIES:
        raise ValueError("planned anchor requires a focal category")
    feeds = _feed(posts, active, ref)
    profiles = {}
    for k, items in samples.items():
        n, current = _prices(items, category)
        n_regular, regular = _prices(items, category, regular=True)
        profiles[k] = {
            "category": _dominant(items),
            "product_count": len(items),
            "undated": undated[k],
            "price_count": n,
            "median_price_krw": current,
            "regular_count": n_regular,
            "regular_median_krw": regular,
            **_genres(items),
            **feeds[k],
        }
    cuts = _cutpoints(profiles[k]["median_price_krw"] for k in active)
    regular_cuts = _cutpoints(profiles[k]["regular_median_krw"] for k in active)
    if planned:
        profiles[target] = {
            "planned": True,
            "category": category,
            "target_price_krw": _price(anchor["price_krw"]),
            "genres": anchor["genres"],
            "person_free": _UNKNOWN,
            "grid": None,
        }
    measured = []
    variants = {"genres10": [], "genres30": [], "no_sale": []}
    for code, row in index.items():
        profile = profiles[code]
        price = profile.get("median_price_krw", profile.get("target_price_krw"))
        regular = profile.get("regular_median_krw", profile.get("target_price_krw"))
        profile["price_band"] = _band(price, cuts)
        profile["regular_band"] = _band(regular, regular_cuts)
        data = {field: row[field] for field in SHOP_FIELDS}
        for field in ("price_band", "genres", "person_free"):
            data[field] = profile[field]
        measured.append(data)
        for percent in ("10", "30"):
            tags = profile.get("genres_by_threshold", {}).get(percent, profile["genres"])
            variants["genres" + percent].append(dict(data, genres=tags))
        variants["no_sale"].append(dict(data, price_band=profile["regular_band"]))
    return {
        "shops": measured,
        "profiles": profiles,
        "category": category,
        "cutpoints_krw": list(map(float, cuts)) if cuts else None,
        "regular_cutpoints_krw": list(map(float, regular_cuts)) if regular_cuts else None,
        "variants": variants,
    }
