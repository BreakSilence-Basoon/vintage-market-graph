"""Protocol v1.0 positioning from de-identified, preclassified shop and post records.

Only the caller can verify how observations were obtained. A/B paths must omit
pairs. C/D use all pairs from analyze on the same verified complete rectangle.
No account identities or post IDs are copied into the result.
"""

from bisect import bisect_left
from collections import Counter, defaultdict
from collections.abc import Iterable
from datetime import date
from fractions import Fraction
from math import ceil, comb, fsum, sqrt
from statistics import median

from .analysis import PairResult
from .position import rank

Shop = dict[str, str]
Scores = dict[str, float]
_CHANNELS = ("online", "offline", "both")
_TIERS = ("85", "70")
_METRICS = ("shared", "adjusted", "jaccard")


def _tags(shop: Shop) -> set[str]:
    return set(shop["genres"].split("|")) - {"unknown", ""}


def _genre(a, b):
    return Fraction(len(a & b), len(a | b))


def _index(shops, target):
    lookup = {s["shop_id"]: s for s in shops}
    if len(lookup) != len(shops) or target not in lookup:
        raise ValueError("expected unique shops and a target")
    return lookup


def _operations(lookup, target):
    """Apply the legacy scorer to masked copies, then keep denominators separate."""
    views = {
        name: {tier: {} for tier in _TIERS} for name in ("primary", "equal", "genre", "legacy")
    }
    focus = lookup[target]
    if focus["channel"] not in _CHANNELS or not _tags(focus):
        return views
    eligible = [s for s in lookup.values() if s["channel"] in _CHANNELS and _tags(s)]
    masked = [dict(s, person_free="unknown") for s in eligible]
    legacy = {p["shop_id"]: p["score"] for p in rank(eligible, target)}
    for row in rank(masked, target):
        key = row["shop_id"]
        peer = lookup[key]
        tier = "85" if row["coverage"] == 0.85 else "70"
        g = _genre(_tags(focus), _tags(peer))
        terms = [g, focus["channel"] == peer["channel"]]
        if tier == "85":
            terms.append(focus["price_band"] == peer["price_band"])
        views["primary"][tier][key] = row["score"]
        views["equal"][tier][key] = float(sum(terms) / len(terms))
        views["genre"][tier][key] = float(g)
        views["legacy"][tier][key] = legacy[key]
    return views


def _ranks(scores: Scores):
    """Competition ranks. Keeping ranks <= 10 includes the full boundary tie."""
    result = {}
    previous = None
    for i, (key, value) in enumerate(sorted(scores.items(), key=lambda item: -item[1]), 1):
        if i == 1 or value != previous:
            rank_no = i
        result[key] = {"shop_id": key, "rank": rank_no, "score": value}
        previous = value
    return result


def _top(ranks):
    return [x for x in ranks.values() if x["rank"] <= 10]


def _overlap(left, right):
    a, b = ({r["shop_id"] for r in _top(ranks)} for ranks in (left, right))
    return {
        "intersection": sorted(a & b),
        "union": sorted(a | b),
        "jaccard": len(a & b) / len(a | b) if a | b else None,
    }


def _sensitivity(base, alternatives, exclude, ids):
    """Repeat candidate selection without recomputing follow degrees."""
    variants = {name: _ranks(scores) for name, scores in alternatives.items()}
    for name, omitted in exclude.items():
        variants[name] = _ranks({k: row["score"] for k, row in base.items() if k not in omitted})
    scenarios = {
        name: {"n": len(v), "top": _top(v), **_overlap(base, v)} for name, v in variants.items()
    }
    candidates = {}
    for key in ids:
        ranks = [v[key]["rank"] for v in (base, *variants.values()) if key in v]
        candidates[key] = {
            "best": min(ranks, default=None),
            "worst": max(ranks, default=None),
            "top_count": sum(r <= 10 for r in ranks),
            "unavailable": len(variants) + 1 - len(ranks),
        }
    return {"scenarios": scenarios, "candidates": candidates, "runs": 1 + len(variants)}


def _exclusions(ids, sources, sizes):
    """Hold out exclusive discoveries only. Keep the target as the fixed anchor."""
    excluded = {}
    if sources:
        memberships = {}
        for k in ids:
            paths = sources.get(k, ())
            memberships[k] = {paths} if isinstance(paths, str) else set(paths)
        for source in sorted(set().union(*memberships.values())):
            excluded["without_source:" + source] = {
                k for k, paths in memberships.items() if paths == {source}
            }
    if sizes:
        # Unknown sizes stay unranked for the trimming step. Break count ties by ID.
        measured = [k for k in ids if sizes.get(k) is not None]
        if any(sizes[k] < 0 for k in measured):
            raise ValueError("negative audience size")
        if measured:
            order = sorted(measured, key=lambda k: (-sizes[k], k))
            excluded["without_largest"] = set(order[: ceil(len(order) / 10)])
    return excluded


def _validate_pairs(pairs, ids, target):
    if not pairs:
        return
    counts = {}
    edges = set()
    n = pairs[0]["comparable"]
    for row in pairs:
        a, b = row["a"], row["b"]
        if a == b or a not in ids or b not in ids:
            raise ValueError("invalid pair endpoints")
        edges.add(tuple(sorted((a, b))))
        if n < 1 or row["comparable"] != n:
            raise ValueError("pair denominators differ or are empty")
        for key, count in ((a, row["n_a"]), (b, row["n_b"])):
            if counts.setdefault(key, count) != count:
                raise ValueError("inconsistent margins across pairs")
    if (
        len(edges) != len(pairs)
        or len(edges) != comb(len(counts), 2)
        or ids - counts.keys() not in (set(), {target})
    ):
        raise ValueError("expected all pairs of one common observed frame")


def _audience(pairs, target):
    metrics = {m: {} for m in _METRICS}
    for p in pairs:
        if target not in (p["a"], p["b"]):
            continue
        peer = p["b"] if target == p["a"] else p["a"]
        for m in _METRICS:
            if p[m] is not None:
                metrics[m][peer] = p[m]
    return {m: _ranks(scores) for m, scores in metrics.items()}


def _midranks(values):
    # Ties are common in genre sets. Sort only distinct values for large frames.
    counts = Counter(values)
    first = 1
    ranks = {}
    for value in sorted(counts):
        ranks[value] = first + (counts[value] - 1) / 2
        first += counts[value]
    return [ranks[v] for v in values]


def _spearman(points):
    n = len(points)
    if n < 3:
        return {"n": n, "rho": None, "reason": "too_few_pairs"}
    x, y = zip(*points, strict=True)
    center = (n + 1) / 2
    a, b = ([r - center for r in _midranks(axis)] for axis in (x, y))
    denom = sqrt(fsum(u * u for u in a) * fsum(v * v for v in b))
    if not denom:
        return {"n": n, "rho": None, "reason": "constant"}
    rho = fsum(u * v for u, v in zip(a, b, strict=True)) / denom
    return {"n": n, "rho": rho, "reason": None}


def _correlations(lookup, pairs, omitted=()):
    tags = {k: _tags(s) for k, s in lookup.items() if k not in omitted}
    groups = {c: [] for c in _CHANNELS}
    for row in pairs:
        i, j = row["a"], row["b"]
        c = lookup[i]["channel"]
        if c not in groups or lookup[j]["channel"] != c or not tags.get(i) or not tags.get(j):
            continue
        if row["jaccard"] is not None:
            groups[c].append((_genre(tags[i], tags[j]), row["jaccard"]))
    return {c: _spearman(group) for c, group in groups.items()}


def _metric(rows, field):
    """A visible zero counts. Hidden counts and rounded denominators do not."""
    raw, rates = [], []
    for post in rows:
        value, followers = post[field], post["followers"]
        if value is not None:
            raw.append(value)
            if followers:
                rates.append(Fraction(value * 1000, followers))
    return {
        "visible": len(raw),
        "raw_median": median(raw) if raw else None,
        "exact": len(rates),
        "per_1000": median(rates) if len(rates) >= 5 else None,
    }


def _without_self(ordered, value):
    """Median after removing one instance of a shop's own score from sorted values."""
    i = bisect_left(ordered, value)
    n = len(ordered) - 1
    lo, hi = (n - 1) // 2, n // 2
    return (ordered[lo + (i <= lo)] + ordered[hi + (i <= hi)]) / 2


def _benchmark(rows):
    """Compare shops with three or more other shops, for each metric separately."""
    groups = defaultdict(list)
    for post in rows:
        groups[post["shop_id"]].append(post)
    result = {k: {"n": len(items)} for k, items in groups.items()}
    for field in ("likes", "comments"):
        stats = {k: _metric(items, field) for k, items in groups.items()}
        values = sorted(s["per_1000"] for s in stats.values() if s["per_1000"] is not None)
        for key, record in stats.items():
            value = record["per_1000"]
            ok = value is not None and len(values) >= 4
            cutoff = _without_self(values, value) if ok else None
            result[key][field] = {
                **record,
                "peers": len(values) - (value is not None),
                # Preserve exact ties until the decision, then serialize to JSON numbers.
                "per_1000": float(value) if value is not None else None,
                "peer_median": float(cutoff) if cutoff is not None else None,
                "meets": value >= cutoff if ok else None,
            }
    for row in result.values():
        values = row["likes"]["meets"], row["comments"]["meets"]
        row["meets"] = None if None in values else all(values)
    return result


def _by_period(rows):
    scores = _benchmark(rows)
    non_event = _benchmark(p for p in rows if not p["event"])
    weeks = defaultdict(list)
    for p in rows:
        weeks[p.get("elapsed_days", p["age_days"]) // 7].append(p)
    weekly = defaultdict(dict)
    for week, posts in sorted(weeks.items()):
        for key, row in _benchmark(posts).items():
            weekly[key][str(week)] = row["meets"]
    for key, row in scores.items():
        excluded = non_event.get(key, {}).get("meets")
        comparisons = [v for v in (excluded, *weekly[key].values()) if v is not None]
        row.update(
            no_event=excluded,
            weeks=weekly[key],
            sensitive=(
                any(v != row["meets"] for v in comparisons)
                if row["meets"] is not None and comparisons
                else None
            ),
        )
    return scores


def _content(posts, ids):
    """Compare two 42-day periods. Special posts form an independent stratum."""
    seen = set()
    strata = defaultdict(lambda: defaultdict(list))
    for post in posts:
        code = post["shop_id"]
        observed = date.fromisoformat(post["observed_on"]).isoformat()
        key = code, observed, post["post_id"]
        if key in seen or code not in ids or not post["post_id"]:
            raise ValueError("invalid or duplicate post within observation day")
        seen.add(key)
        age = post["age_days"]
        if (
            type(age) is not int
            or type(post.get("elapsed_days", age)) is not int
            or post.get("elapsed_days", age) < 0
            or type(post["event"]) is not bool
            or type(post["special"]) is not bool
        ):
            raise ValueError("expected whole ages and explicit event and special flags")
        for name in ("likes", "comments", "followers"):
            count = post[name]
            if count is not None and (type(count) is not int or count < 0):
                raise ValueError("expected observed counts or None")
        if not 7 <= age <= 90 or post["format"] in ("story", "live"):
            continue
        cell = observed, post["purpose"], post["format"], post["special"]
        if not post["purpose"] or not post["format"] or "unknown" in cell[1:3]:
            continue
        strata[cell]["early" if age >= 49 else "late"].append(post)

    result = []
    for (observed, purpose, medium, special), periods in sorted(strata.items()):
        early, late = (_by_period(periods[t]) for t in ("early", "late"))
        for key in sorted(early.keys() | late.keys()):
            rows = early.get(key), late.get(key)
            meets = [r["meets"] if r else None for r in rows]
            sensitive = [r["sensitive"] if r else None for r in rows]
            result.append(
                {
                    "shop_id": key,
                    "observed_on": observed,
                    "purpose": purpose,
                    "format": medium,
                    "special": special,
                    "early": rows[0],
                    "late": rows[1],
                    "persistent": all(meets) if None not in meets else None,
                    "sensitive": True if any(sensitive) else None if None in sensitive else False,
                }
            )
    return result


def _cases(operations, audience, content, lookup, target, require_person_free):
    """Apply creative constraints only after ranking. Special posts cannot admit a peer."""
    evidence = defaultdict(list)
    for row in content:
        if not row["special"] and row["persistent"]:
            evidence[row["shop_id"]].append(
                {field: row[field] for field in ("observed_on", "purpose", "format", "sensitive")}
            )
    references, contrasts = [], []
    style = "yes" if require_person_free else lookup[target]["person_free"]
    for tier, candidates in operations.items():
        for candidate in candidates:
            k = candidate["shop_id"]
            flag = lookup[k]["person_free"]
            case = {
                **candidate,
                "tier": tier,
                "person_free": flag,
                "audience_rank": audience["jaccard"].get(k, {}).get("rank"),
                "evidence": evidence.get(k, []),
            }
            if flag != "unknown" and style != "unknown" and flag != style:
                contrasts.append(case)
            if k in evidence and (not require_person_free or flag == "yes"):
                references.append(case)
    return references, contrasts


def assess(
    shops: list[Shop],
    target: str,
    *,
    pairs: list[PairResult] | None = None,
    posts: Iterable[dict] = (),
    sources: dict[str, Iterable[str]] | None = None,
    sizes: dict[str, int | None] | None = None,
    variants: dict[str, list[Shop]] | None = None,
    require_person_free: bool = False,
) -> dict:
    """Compare a predeclared target with shops on the target's focal product category.

    Supply validated read_shops rows and alternate classifications on the same
    roster (e.g. genre thresholds, excluding discounts). Only provide pairs
    after confirming a common complete frame. Margins alone cannot prove it.
    Target and candidate channels must be known for operating comparisons.
    The target need not be in the network if it is a prospective brand.
    """
    lookup = _index(shops, target)
    ids = [k for k in lookup if k != target]
    pairs = pairs or []
    _validate_pairs(pairs, set(lookup), target)
    views = _operations(lookup, target)
    omitted = _exclusions(ids, sources, sizes)
    correlations = _correlations(lookup, pairs)
    scenarios = {
        name: _correlations(lookup, pairs, excluded)
        for name, excluded in {**omitted, "without_target": {target}}.items()
    }
    for name, other in (variants or {}).items():
        alternative = _index(other, target)
        if alternative.keys() != lookup.keys():
            raise ValueError("classification variants must use the same roster")
        scenario = "variant:" + name
        views[scenario] = _operations(alternative, target)["primary"]
        scenarios[scenario] = _correlations(alternative, pairs)
    baseline = views.pop("primary")
    operations, stability = {}, {}
    for tier, scores in baseline.items():
        ranks = _ranks(scores)
        operations[tier] = _top(ranks)
        stability[tier] = _sensitivity(ranks, {k: v[tier] for k, v in views.items()}, omitted, ids)
    audience = _audience(pairs, target)
    content = _content(posts, lookup)
    references, contrasts = _cases(
        operations, audience, content, lookup, target, require_person_free
    )
    return {
        "operations": operations,
        "audience": {key: _top(values) for key, values in audience.items()},
        "correlations": correlations,
        "sensitivity": {
            "operations": stability,
            "omitted": {k: sorted(v) for k, v in omitted.items()},
            "correlations": scenarios,
            "audience": {k: _sensitivity(v, {}, omitted, ids) for k, v in audience.items() if v},
            "shared_vs_adjusted": (
                {
                    **_overlap(audience["shared"], audience["adjusted"]),
                    "rank_change": {
                        k: audience["adjusted"][k]["rank"] - row["rank"]
                        for k, row in audience["shared"].items()
                    },
                }
                if audience["shared"]
                else None
            ),
        },
        "content": content,
        "references": references,
        "contrasts": contrasts,
    }
