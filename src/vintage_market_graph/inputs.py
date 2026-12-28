"""Read tab-separated UTF-8 observations without defaulting missing values to zero."""

import csv
import re
from pathlib import Path

SHOP_FIELDS = "shop_id name channel genres price_band person_free".split()
CHANNELS = {"online", "offline", "both", "unknown"}


def records(path: Path, header: list[str]) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, delimiter="\t", strict=True)
        if next(rows, []) != header:
            raise ValueError(f"wrong header in {path.name}, expected {header}")
        result = []
        seen = set()
        for i, row in enumerate(rows, start=2):
            if len(row) != len(header) or any(x.strip() != x or not x for x in row):
                raise ValueError(f"empty, padded or missing cell in {path.name} row {i}")
            if row[0] in seen or not re.fullmatch(r"[A-Z][A-Z0-9_-]{1,31}", row[0]):
                raise ValueError(f"invalid or repeated code in {path.name} row {i}")
            seen.add(row[0])
            result.append(dict(zip(header, row, strict=True)))
    return result


def read_shops(path: Path) -> list[dict[str, str]]:
    shops = records(path, SHOP_FIELDS)
    if len(shops) < 2:
        raise ValueError("at least two shops required")
    for row in shops:
        if (
            row["channel"] not in CHANNELS
            or row["price_band"] not in {"low", "mid", "high", "unknown"}
            or row["person_free"] not in {"yes", "no", "unknown"}
        ):
            raise ValueError("invalid channel, price_band or person_free")
        tags = row["genres"].split("|")
        if (
            len(set(tags)) != len(tags)
            or any(not t or t.strip() != t for t in tags)
            or ("unknown" in tags and len(tags) > 1)
        ):
            raise ValueError("invalid genre list")
    return shops


def read_matrix(path: Path, ids: list[str]) -> dict[str, dict[str, int | None]]:
    """No hidden exclusion of nonrespondents. An explicit ? means unknown."""
    values = {"1": 1, "0": 0, "?": None}
    data = {}
    for row in records(path, ["person_id", *ids]):
        if any(row[col] not in values for col in ids):
            raise ValueError("each follow must be 1, 0 or ?")
        data[row["person_id"]] = {col: values[row[col]] for col in ids}
    return data
