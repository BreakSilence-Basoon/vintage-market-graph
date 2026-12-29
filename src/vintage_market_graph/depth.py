"""Allocation and depth checks on offline study codes. No profile access."""

from collections.abc import Mapping
from hashlib import sha256


def draw_validation(strata: Mapping[str, str], *, seed: str, size: int = 42) -> frozenset[str]:
    """Exclude previous visits, allocate proportionally and draw without replacement.

    Use a pre-frozen frame and a single independently generated seed. Dictionary
    order has no influence. The local study key and real assignments stay private.
    """
    if not seed or not seed.isascii() or "|" in seed:
        raise ValueError("use a nonempty ASCII seed without a delimiter")
    if any(not code or not code.isascii() or "|" in code for code in strata):
        raise ValueError("use nonempty ASCII study codes without a delimiter")
    if set(strata.values()) - {"prior", "known", "unknown"}:
        raise ValueError("unrecognized stratum")
    groups = {
        label: [code for code, group in strata.items() if group == label]
        for label in ("known", "unknown")
    }
    total = sum(map(len, groups.values()))
    if type(size) is not int or not 1 <= size <= total:
        raise ValueError("requested draw outside eligible frame")
    quota = {label: divmod(len(rows) * size, total) for label, rows in groups.items()}
    remaining = size - sum(t[0] for t in quota.values())
    extra = sorted(groups, key=lambda g: (-quota[g][1], g))[:remaining]
    chosen = set()
    for label, codes in groups.items():

        def key(code: str, group: str = label) -> tuple[bytes, str]:
            return sha256(f"{seed}|{group}|{code}".encode("ascii")).digest(), code

        chosen.update(sorted(codes, key=key)[: quota[label][0] + (label in extra)])
    return frozenset(chosen)


def depth_limit(direction: str, *, validation: bool = False) -> int:
    """Number of distinct confirmed accounts in one direction, not a completeness flag."""
    if type(validation) is not bool:
        raise ValueError("validation must be boolean")
    if direction == "following":
        return 50
    if direction == "followers":
        return 1000 if validation else 450
    raise ValueError("unknown list direction")
