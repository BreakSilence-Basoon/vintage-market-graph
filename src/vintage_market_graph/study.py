"""Connect approved, coded observations to the versioned research protocol.

The source declaration records an external decision. A rectangular file alone
is never evidence that a population was observed. No browser or network IO.
"""

import json
import re
from collections import Counter, defaultdict
from datetime import date
from hashlib import sha256
from itertools import combinations
from math import ceil
from pathlib import Path
from random import Random

from .analysis import analyze
from .cluster import cluster
from .measure import measure, pilot
from .positioning import assess

_VERSION = "1.0"
_CODE = re.compile(r"[A-Z][A-Z0-9_-]{1,31}")


def _check(condition, msg):
    if not condition:
        raise ValueError(msg)


def _object(items):
    result = {}
    for key, value in items:
        _check(key not in result, "repeated JSON key")
        result[key] = value
    return result


def load_file(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"), object_pairs_hook=_object)


def _check_frame(data, roster):
    method = data["frame"]
    route = method["route"]
    _check(route in ("A", "B", "C", "D"), "unknown evidence route")
    rows = data.get("observations", {})
    _check(isinstance(rows, dict), "expected observations object")
    _check((route == "A") == (not rows), "use A only for an empty observation set")
    if route != "A":
        if not data.get("synthetic"):
            _check(
                method.get("permitted") is True and method.get("as_of") == data["as_of"],
                "review the actual permitted use and observation period",
            )

        _check(
            method.get("reviewed") is True and bool(str(method.get("source_id") or "").strip()),
            "record the authorized source review",
        )
        _check(
            set(method["roster"]) == set(roster) and len(method["roster"]) == len(roster),
            "frame and active roster differ",
        )
    if route in ("C", "D"):
        _check(
            method.get("common_snapshot") is True and method.get("absence_verified") is True,
            "scope and observed absences must be documented",
        )
        if route == "C":
            _check(method.get("complete_lists") is True, "C needs complete lists")
        else:
            _check(
                method.get("common_sample") is True
                and method.get("single_shop_recruitment") is False,
                "D needs a common, independent sample frame",
            )
    for person, row in rows.items():
        _check(
            bool(_CODE.fullmatch(person)) and isinstance(row, dict) and row.keys() == set(roster),
            "expected coded respondents and explicit cells for each active shop",
        )
        _check(
            all(x is None or (type(x) is int and x in (0, 1)) for x in row.values()),
            "use 0, 1 or null",
        )
        if route == "C":
            _check(None not in row.values(), "C has missing observations")
    return route, rows


def _overlap(route, rows, ids):
    """No denominators for B. Do not emit even a numeric zero for an unseen pair."""
    if route == "A":
        return [], {}
    if route == "B":
        positive = Counter()
        for row in rows.values():
            positive.update(combinations([k for k in ids if row[k] == 1], 2))
        return [{"a": a, "b": b, "shared": n} for (a, b), n in sorted(positive.items())], {}
    common = {k: v for k, v in rows.items() if None not in v.values()}
    if not common:
        return [], {}
    pairs = analyze(common, ids, min_shared=2)
    for pair in pairs:
        a, b = pair["n_a"], pair["n_b"]
        pair["b_given_a"] = pair["shared"] / a if a else None
        pair["a_given_b"] = pair["shared"] / b if b else None
        if route == "C":
            # The union of lists does not give an independent audience denominator.
            pair["lift"] = pair["expected"] = None
    return pairs, common


def audit_sample(shops):
    by_channel = defaultdict(list)
    for shop in shops:
        if not shop.get("planned"):
            by_channel[shop["channel"]].append(shop["shop_id"])
    gen = Random(20261229)
    return {
        k: sorted(gen.sample(sorted(v), ceil(len(v) / 5))) for k, v in sorted(by_channel.items())
    }


def _kappa(pairs):
    n = len(pairs)
    match = sum(a == b for a, b in pairs)
    a_count = Counter(a for a, _ in pairs)
    b_count = Counter(b for _, b in pairs)
    expected = sum(n_a * b_count[label] for label, n_a in a_count.items())
    return {
        "n": n,
        "agreement": match / n if n else None,
        "kappa": (n * match - expected) / (n * n - expected) if n * n > expected else None,
        "table": [
            {"first": a, "second": b, "count": count}
            for (a, b), count in sorted(Counter(pairs).items())
        ],
    }


def agreement(records, sample):
    selected = {k for s in sample.values() for k in s}
    fields = defaultdict(dict)
    for rec in records:
        key, field = rec["shop_id"], rec["field"]
        pair = (rec["first"], rec["second"])
        _check(
            key in selected and key not in fields[field],
            "review must use the fixed sample without duplication",
        )
        _check(all(isinstance(v, str) and v for v in pair), "use explicit unknown")
        fields[field][key] = pair
    out = {}
    for field, m in fields.items():
        pairs = list(m.values())
        known = _kappa([p for p in pairs if "unknown" not in p])
        out[field] = {
            "known": known,
            "all": _kappa(pairs),
            "not_reviewed": len(selected) - len(m),
            "unknown": [sum(p[i] == "unknown" for p in pairs) for i in (0, 1)],
            "review": any(a != b for a, b in pairs)
            if field in ("eligible", "channel")
            else known["agreement"] is None or known["agreement"] < 0.8,
        }
    return out


def evaluate(data, *, synthetic=False):
    _check(data.get("synthetic") is synthetic, "keep real and synthetic inputs separate")
    shops = data["shops"]
    target = data["target"]
    _check(
        type(data["require_person_free"]) is bool, "set the production constraint before comparison"
    )
    _check(
        all(_CODE.fullmatch(s["shop_id"]) and type(s.get("planned", False)) is bool for s in shops),
        "expected coded shops",
    )
    _check(len({s["shop_id"] for s in shops}) == len(shops), "repeated shop")
    ids = sorted(s["shop_id"] for s in shops if not s.get("planned"))
    _check(len(ids) >= 2, "need at least two observed shops")
    route, rows = _check_frame(data, ids)
    posts = []
    used = set()
    as_of = date.fromisoformat(data["as_of"])
    for p in data.get("posts", []):
        key = (p["shop_id"], p["post_id"])
        if key in used:
            continue
        used.add(key)
        if p["format"] in ("story", "live"):
            continue
        elapsed = (date.fromisoformat(p["observed_on"]) - as_of).days + p["age_days"]
        posts.append(dict(p, elapsed_days=elapsed))
    measured = measure(shops, data.get("products", []), posts, target, as_of=data["as_of"])
    pairs, common = _overlap(route, rows, ids)
    sizes = data.get("sizes") or (
        {k: sum(row[k] for row in common.values()) for k in ids} if common else None
    )
    scores = assess(
        measured["shops"],
        target,
        pairs=pairs if common else None,
        posts=posts,
        sources=data.get("sources"),
        sizes=sizes,
        variants=measured["variants"],
        require_person_free=data["require_person_free"],
    )
    summary = cluster(rows, ids, route=route)
    sample = audit_sample(shops)
    review = agreement(data.get("reviews", []), sample)
    digest = sha256(
        json.dumps(
            data, ensure_ascii=False, allow_nan=False, sort_keys=True, separators=(",", ":")
        ).encode()
    ).hexdigest()
    return {
        "protocol": _VERSION,
        "input_sha256": digest,
        "synthetic": synthetic,
        "as_of": data["as_of"],
        "route": route,
        "target": target,
        "shops": measured["shops"],
        "measurements": {k: v for k, v in measured.items() if k not in ("shops", "variants")},
        "pilot": pilot(shops),
        "audit_sample": sample,
        "agreement": review,
        "coverage": {
            "rows": len(rows),
            "roster": len(ids),
            "missing": sum(x is None for row in rows.values() for x in row.values()),
            "known_by_shop": {k: sum(row[k] is not None for row in rows.values()) for k in ids},
            "common_rows": len(common),
            "retained_for_ranking": bool(common),
        },
        "pairs": pairs,
        "cluster": summary,
        "positioning": scores,
    }


def output(data, folder, *, synthetic=False):
    from .study_report import render_study

    result = evaluate(data, synthetic=synthetic)
    html = render_study(result)
    encoded = json.dumps(result, ensure_ascii=False, allow_nan=False, indent=2)
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "study.json").write_text(encoded + "\n", encoding="utf-8")
    (folder / "study.html").write_text(html, encoding="utf-8")
    return result
