"""Offline diagnostics for one observed follower list and a fixed reference roster."""

from collections.abc import Sequence
from itertools import islice


def describe_pass(
    reference: set[str] | frozenset[str],
    confirmed: Sequence[str],
    *,
    exact_display: int | None,
    depth: int,
    order: str,
) -> dict:
    """Summarize one pass without returning identifiers or inferring hidden followers.

    Supply only confirmed rows from one primary pass and direction. Exclude
    suggestions and unresolved rows before calling. Keep the pass identity,
    endpoint evidence and exclusions in the separate observation log.
    """
    if not isinstance(reference, (set, frozenset)) or not reference:
        raise ValueError("supply a nonempty fixed reference roster")
    if not isinstance(confirmed, Sequence) or isinstance(confirmed, (str, bytes)):
        raise ValueError("supply an ordered sequence of confirmed rows")
    for group in (reference, confirmed):
        if any(not isinstance(x, str) or not x or x != x.strip() for x in group):
            raise ValueError("expected nonempty, trimmed local codes")
    if type(depth) is not int or depth < 1:
        raise ValueError("depth must be a positive integer")
    if exact_display is not None and (type(exact_display) is not int or exact_display < 0):
        raise ValueError("use an exact nonnegative count or None")
    if order not in ("screen", "saved", "unknown"):
        raise ValueError("document how the order was obtained")

    distinct = dict.fromkeys(confirmed)
    n = len(distinct)
    shared = sum(code in reference for code in distinct)
    window = None
    if order != "unknown" and n >= depth:
        first = sum(code in reference for code in islice(distinct, depth))
        window = {
            "first_n": depth,
            "first_shared": first,
            "remaining_n": n - depth,
            "remaining_shared": shared - first,
        }
    return {
        "reference_n": len(reference),
        "confirmed_rows": len(confirmed),
        "distinct": n,
        "shared": shared,
        "exact_display": exact_display,
        "display_ratio": n / exact_display if exact_display else None,
        "order": order,
        "requested_depth": depth,
        "window": window,
    }
