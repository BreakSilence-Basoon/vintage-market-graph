"""Descriptive retail similarity from shop attributes, independent of follower data."""

from fractions import Fraction
from typing import TypedDict

_GENRE_POINTS = 40
_EXACT_POINTS = {"channel": 30, "price_band": 15, "person_free": 15}
_MIN_POINTS = 70


class PeerResult(TypedDict):
    """Similarity and comparable share of total weight, both between zero and one."""

    shop_id: str
    score: float
    coverage: float


def _genres(shop: dict[str, str]) -> set[str]:
    tags = {tag.strip() for tag in shop.get("genres", "").split("|")}
    return tags - {"", "unknown"}


def rank(shops: list[dict[str, str]], target: str) -> list[PeerResult]:
    """Rank peers of a target shop ID using validated shop records.

    Genre contributes up to 40 points using intersection over union. Exact
    matches on channel, price band and person-free presentation contribute
    30, 15 and 15 points. Fields missing or unknown on either side contribute
    neither matches nor possible points. Both shops must have genre tags and
    at least 70 of 100 points must be comparable.

    Divide matched points by comparable points. Retain input order for tied
    scores. These weights encode a research choice. Agreement on available
    attributes alone does not establish performance or audience overlap.
    """
    focal = next((shop for shop in shops if shop["shop_id"] == target), None)
    if focal is None:
        raise ValueError("target shop ID is missing")
    focal_genres = _genres(focal)
    if not focal_genres:
        return []

    peers: list[PeerResult] = []
    for shop in shops:
        if shop["shop_id"] == target:
            continue
        genres = _genres(shop)
        if not genres:
            continue
        possible = _GENRE_POINTS
        matched = _GENRE_POINTS * Fraction(len(focal_genres & genres), len(focal_genres | genres))
        for key, points in _EXACT_POINTS.items():
            a, b = focal.get(key, "").strip(), shop.get(key, "").strip()
            if not a or not b or "unknown" in (a, b):
                continue
            possible += points
            if a == b:
                matched += points
        if possible >= _MIN_POINTS:
            peers.append(
                PeerResult(
                    shop_id=shop["shop_id"],
                    score=float(matched / possible),
                    coverage=possible / 100,
                )
            )
    return sorted(peers, key=lambda peer: peer["score"], reverse=True)
