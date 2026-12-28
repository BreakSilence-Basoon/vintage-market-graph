"""Descriptive projection of a partially observed person-by-shop matrix."""

from itertools import combinations
from math import comb, fsum, sqrt
from typing import TypedDict


class PairResult(TypedDict):
    """Counts, similarities and descriptive summaries for one unordered shop pair."""

    a: str
    b: str
    comparable: int
    n_a: int
    n_b: int
    shared: int
    union: int
    jaccard: float | None
    cosine: float | None
    expected: float | None
    lift: float | None
    adjusted: float
    qualifies: bool


def _valid_code(code: object) -> bool:
    return isinstance(code, str) and bool(code) and code.strip() == code


def analyze(
    observations: dict[str, dict[str, int | None]],
    shops: list[str],
    *,
    min_shared: int = 1,
) -> list[PairResult]:
    """Return every shop pair in input order, including pairs with no evidence.

    Supply a unique code per person and one explicit cell per shop. Use 1 for
    an observed follow, 0 for a verified absence and None for an unknown.
    Reject duplicate row codes before building the input dictionary, since a
    dictionary cannot preserve duplicate keys.

    All counts for a pair use only people observed for both shops. Hence n_a
    can vary with the choice of b. Under independence the expected overlap is
    n_a * n_b / comparable. Lift is the observed overlap divided by that
    expectation. Undefined ratios are None. The support threshold sets the
    qualifies flag and has no statistical significance interpretation.

    The adjusted count gives each person with k >= 2 observed follows a total
    weight of one, split equally across their k choose 2 pairs. This limits
    the influence of prolific followers. Incomplete observation can inflate
    the weight per known pair. It does not correct selection bias.
    """
    if not isinstance(min_shared, int) or isinstance(min_shared, bool) or min_shared < 1:
        raise ValueError("min_shared must be a positive integer")
    if not isinstance(shops, list) or not shops or not all(map(_valid_code, shops)):
        raise ValueError("shops must be a nonempty list of nonblank, trimmed codes")
    if len(set(shops)) != len(shops):
        raise ValueError("shop codes must be unique")
    if not isinstance(observations, dict):
        raise ValueError("observations must be a dictionary of rows")

    known: dict[str, set[int]] = {shop: set() for shop in shops}
    positive: dict[str, set[int]] = {shop: set() for shop in shops}
    weights: list[float] = []
    for index, (person, row) in enumerate(observations.items()):
        if not _valid_code(person):
            raise ValueError("row codes must be nonblank, trimmed strings")
        if not isinstance(row, dict) or row.keys() != known.keys():
            raise ValueError("each row must contain exactly the declared shops")
        degree = 0
        for shop, value in row.items():
            if value is None:
                continue
            if not isinstance(value, int) or isinstance(value, bool) or value not in (0, 1):
                raise ValueError("each cell must be the integer 0, the integer 1 or None")
            known[shop].add(index)
            if value == 1:
                positive[shop].add(index)
                degree += 1
        weights.append(1 / comb(degree, 2) if degree >= 2 else 0.0)

    results: list[PairResult] = []
    for a, b in combinations(shops, 2):
        comparable = len(known[a] & known[b])
        n_a = len(positive[a] & known[b])
        n_b = len(positive[b] & known[a])
        common = positive[a] & positive[b]
        shared = len(common)
        union = n_a + n_b - shared
        product = n_a * n_b
        results.append(
            PairResult(
                a=a,
                b=b,
                comparable=comparable,
                n_a=n_a,
                n_b=n_b,
                shared=shared,
                union=union,
                jaccard=shared / union if union else None,
                cosine=shared / sqrt(product) if product else None,
                expected=product / comparable if comparable else None,
                lift=shared * comparable / product if product else None,
                adjusted=fsum(weights[i] for i in common),
                qualifies=shared >= min_shared,
            )
        )
    return results
