"""Exploratory shop partitions on the common observation frame (protocol v1, §5).

Input codes may only identify shops and respondents inside a single source and
round. The caller verifies the observation route and excludes proposed shops.
Reported stability describes variation within the observed frame, not coverage.
"""

from collections import Counter
from math import fsum

import numpy as np

_SEED = 20261229
_STARTS = 20
_DRAWS = 200
_CUTOFFS = (1, 2, 5)
_PRIMARY = 2
_MIN_STABILITY = 0.75
_GAP_TOL = 1e-8


def _rng(seed):
    return np.random.Generator(np.random.PCG64(seed))


def _matrix(observations, shops):
    """Keep all and only complete rows. Equal response patterns are distinct rows."""
    columns = set(shops)
    rows = []
    for person, row in observations.items():
        if not isinstance(person, str) or not person.strip() or person.strip() != person:
            raise ValueError("expected a nonblank respondent code")
        if not isinstance(row, dict) or row.keys() != columns:
            raise ValueError("use explicit cells for every shop in the fixed roster")
        values = tuple(row[shop] for shop in shops)
        if any(x is not None and (type(x) is not int or x not in (0, 1)) for x in values):
            raise ValueError("cells must be integer 0, integer 1 or None")
        if None not in values:
            rows.append(values)
    # Stabilize bootstrap draws across dictionary order and respondent recoding.
    rows.sort()
    return np.asarray(rows, dtype=np.float64).reshape(-1, len(shops))


def _components(weight):
    """Size of every connected component on the non-isolated shops."""
    unseen = set(range(len(weight)))
    sizes = []
    while unseen:
        queue = [unseen.pop()]
        size = 0
        while queue:
            i = queue.pop()
            size += 1
            new = unseen.intersection(np.flatnonzero(weight[i]))
            unseen.difference_update(new)
            queue.extend(new)
        sizes.append(size)
    return sorted(sizes, reverse=True)


def _choose_k(eigenvalues):
    # Python offsets for the gap after the k-th eigenvalue, counting from 1.
    stop = min(6, len(eigenvalues) // 3)
    gaps = np.diff(eigenvalues)[1:stop]
    largest = float(gaps.max())
    if largest <= _GAP_TOL:
        return None, largest
    k = 2 + int(np.flatnonzero(largest - gaps <= _GAP_TOL)[0])
    return k, float(gaps[k - 2])


def _kmeans(points, k):
    """Twenty deterministic k-means++ starts followed by Lloyd iterations."""
    best = None
    for seed in range(_SEED, _SEED + _STARTS):
        rng = _rng(seed)
        centers = np.empty((k, points.shape[1]))
        centers[0] = points[rng.integers(len(points))]
        nearest = np.full(len(points), np.inf)
        for j in range(1, k):
            distances = np.sum((points - centers[j - 1]) ** 2, axis=1)
            nearest = np.minimum(nearest, distances)
            total = nearest.sum()
            if total <= 0:
                return None
            centers[j] = points[rng.choice(len(points), p=nearest / total)]

        previous = None
        for _ in range(300):
            d2 = ((points[:, None, :] - centers[None, :, :]) ** 2).sum(axis=2)
            labels = d2.argmin(axis=1)
            if np.array_equal(labels, previous):
                cost = fsum(d2[np.arange(len(points)), labels])
                if best is None or cost < best[0]:
                    best = cost, seed, labels
                break
            if np.any(np.bincount(labels, minlength=k) == 0):
                break
            for j in range(k):
                centers[j] = points[labels == j].mean(axis=0)
            previous = labels
    return best


def _fit(weight, shops):
    """Return groups and diagnostics. Never treat disconnected components as clusters."""
    degree = weight.sum(axis=1)
    active = np.flatnonzero(degree > 0)
    w = weight[np.ix_(active, active)]
    sizes = _components(w)
    info = {
        "isolates": [shops[i] for i in np.flatnonzero(degree == 0)],
        "edges": int(np.count_nonzero(weight)) // 2,
        "components": sizes,
    }
    if len(active) < 6:
        return [], {**info, "reason": "too_few_connected_shops"}
    if len(sizes) != 1:
        return [], {**info, "reason": "disconnected"}

    scale = 1 / np.sqrt(degree[active])
    laplacian = np.eye(len(active)) - w * np.outer(scale, scale)
    try:
        values, vectors = np.linalg.eigh(laplacian)
    except np.linalg.LinAlgError:
        return [], {**info, "reason": "eigendecomposition_failed"}
    k, gap = _choose_k(values)
    info.update(k=k, eigengap=gap)
    if k is None:
        return [], {**info, "reason": "no_eigengap"}

    points = vectors[:, :k]
    norms = np.linalg.norm(points, axis=1)
    if np.any(norms == 0) or not np.isfinite(norms).all():
        return [], {**info, "reason": "normalization_failed"}
    result = _kmeans(points / norms[:, None], k)
    if result is None:
        return [], {**info, "reason": "no_valid_kmeans_start"}
    cost, seed, labels = result
    groups = sorted([shops[i] for i in active[labels == label]] for label in range(k))
    info.update(cost=cost, best_seed=seed, sizes=list(map(len, groups)))
    if min(info["sizes"]) < 3:
        return [], {**info, "reason": "small_cluster"}
    return groups, {**info, "reason": None}


def _partitions(matrix, shops, cutoffs):
    """Project the same frame at all cutoffs. Equal nested edge sets share a fit."""
    common = matrix.T @ matrix
    totals = common.diagonal()
    union = totals[:, None] + totals[None, :] - common
    np.fill_diagonal(common, 0)
    jaccard = np.divide(common, union, out=np.zeros_like(common), where=union > 0)
    cache = {}
    for cutoff in cutoffs:
        keep = common >= cutoff
        n = np.count_nonzero(keep)
        if n not in cache:
            cache[n] = _fit(np.where(keep, jaccard, 0), shops)
        yield cutoff, cache[n]


def _match(groups, resampled):
    """Retain all original members in the union, even if isolated after sampling."""
    candidates = [set(g) for g in resampled]
    for group in groups:
        members = set(group)
        yield max(
            (len(members & other) / len(members | other) for other in candidates),
            default=0.0,
        )


def _stability(matrix, shops, fits):
    """Shared resamples across thresholds. An unusable partition scores zero."""
    samples = {t: [[] for _ in groups] for t, (groups, _) in fits.items() if groups}
    failures = {t: Counter() for t in samples}
    if samples:
        for seed in range(_SEED + _STARTS, _SEED + _STARTS + _DRAWS):
            # Indexing with replacement preserves multiplicity even for identical rows.
            indices = _rng(seed).integers(len(matrix), size=len(matrix))
            for t, (resampled, info) in _partitions(matrix[indices], shops, samples):
                if not resampled:
                    failures[t][info["reason"]] += 1
                for history, score in zip(samples[t], _match(fits[t][0], resampled), strict=True):
                    history.append(score)
    reports = {}
    for t, (groups, info) in fits.items():
        scores = [fsum(history) / _DRAWS for history in samples.get(t, [])]
        reason = info["reason"]
        if scores and min(scores) < _MIN_STABILITY:
            reason = "unstable"
        reports[str(t)] = {
            **info,
            "reason": reason,
            "bootstrap_runs": _DRAWS if groups else 0,
            "failures": dict(failures.get(t, {})),
            "stability": scores,
        }
    return reports


def cluster(
    observations: dict[str, dict[str, int | None]],
    shops: list[str],
    *,
    route: str = "B",
) -> dict:
    """Produce an exploratory map only when the primary threshold is defensible.

    A/B have no verified common frame. C must contain complete rosters across
    all shops, D a fixed panel in which incomplete respondents are excluded.
    Passing C or D attests to source requirements that the matrix cannot prove.
    Groups, stability scores and sensitivity flags share the same group order
    when released. On withheld runs only diagnostic statistics are returned.
    """
    if route not in ("A", "B", "C", "D"):
        raise ValueError("route must be A, B, C or D")
    if not isinstance(observations, dict):
        raise ValueError("expected observations keyed by respondent")
    if (
        not isinstance(shops, list)
        or not shops
        or any(not isinstance(s, str) or not s.strip() or s.strip() != s for s in shops)
        or len(set(shops)) != len(shops)
    ):
        raise ValueError("expected a nonempty list of unique, trimmed shop codes")
    shops = sorted(shops)
    report = {
        "route": route,
        "status": "withheld",
        "reason": None,
        "rows_total": len(observations),
        "rows_used": 0,
        "excluded_rows": len(observations),
        "excluded_reason": None,
        "groups": [],
        "stability": [],
        "sensitive": [],
        "isolates": [],
        "bootstrap_runs": 0,
        "failures": {},
        "thresholds": {},
        "primary": _PRIMARY,
        "seed": _SEED,
        "rng": "PCG64",
        "numpy_version": np.__version__,
    }
    if route in ("A", "B"):
        return {**report, "reason": "no_common_frame", "excluded_reason": "no_common_frame"}

    matrix = _matrix(observations, shops)
    excluded = len(observations) - len(matrix)
    report["incomplete_rows"] = excluded
    if route == "C" and excluded:
        return {**report, "reason": "incomplete_roster", "excluded_reason": "incomplete_roster"}
    if excluded:
        report["excluded_reason"] = "missing_cells"
    if not len(matrix):
        return {**report, "reason": "no_complete_rows"}
    report.update(rows_used=len(matrix), excluded_rows=excluded)

    fits = dict(_partitions(matrix, shops, _CUTOFFS))
    diagnostics = _stability(matrix, shops, fits)
    main = diagnostics[str(_PRIMARY)]
    report.update(
        thresholds=diagnostics,
        reason=main["reason"],
        isolates=main["isolates"],
        bootstrap_runs=main["bootstrap_runs"],
        stability=main["stability"],
        failures=main["failures"],
    )
    if main["reason"] is None:
        groups = fits[_PRIMARY][0]
        report.update(status="ok", groups=groups)
        sensitive = [False] * len(groups)
        for t in _CUTOFFS:
            if t == _PRIMARY:
                continue
            other = diagnostics[str(t)]
            # An alternative must independently meet the stability criterion.
            matches = fits[t][0] if other["reason"] is None else []
            scores = list(_match(groups, matches)) if matches else [None] * len(groups)
            other["best_jaccard"] = scores
            other["groups"] = matches
            sensitive = [
                flag or score is None or score < 1
                for flag, score in zip(sensitive, scores, strict=True)
            ]
        report["sensitive"] = sensitive
    return report
