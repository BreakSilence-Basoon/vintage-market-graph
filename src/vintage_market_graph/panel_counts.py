"""Positive co-observations for one reviewed partial panel, independent of study ranking."""

import json
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from .panel import _local, _read, count_panel


def local_counts() -> tuple[dict, str]:
    """Use a separate prespecified shop roster, never an inferred denominator."""
    try:
        folder = _local(Path("private/study"))
        roster, _ = _read(folder / "roster.json", 1024 * 1024)
        if not isinstance(roster, dict) or roster.keys() != {"roster", "as_of"}:
            raise ValueError("expected only roster and as_of")
        as_of = roster["as_of"]
        counts = count_panel(folder / "panel", roster["roster"], as_of=as_of)
        result = {
            "as_of": as_of,
            "synthetic": False,
            "absence_verified": False,
            "roster": sorted(roster["roster"]),
            **counts,
        }
        raw = json.dumps(result, sort_keys=True, allow_nan=False, separators=(",", ":")).encode()
        name = "partial-counts-" + sha256(raw).hexdigest() + ".json"
        try:
            with (folder / name).open("xb") as dst:
                dst.write(raw)
        except FileExistsError:
            old, _ = _read(folder / name, len(raw))
            if old != result:
                raise ValueError("unexpected local result with this name") from None
        return counts, name
    except OSError:
        raise ValueError("cannot access the local study or count file") from None


def demo_counts(*, shops=700, respondents=100_000) -> dict:
    """A cyclic construction with an exact oracle. Synthetic labels stay in a temporary folder."""
    if not 3 <= shops <= 4096 or not shops <= respondents <= 500_000:
        raise ValueError("expected 3..4096 shops and one or more respondents per shop")
    ids = [f"S{i:04d}" for i in range(shops)]
    # Each person follows i and i+1 (mod shops). Add a duplicate record at every shop.
    today = datetime.now(timezone(timedelta(hours=9))).date()
    manifest = {
        "route": "B",
        "source_id": "SIMULATED",
        "reviewed": True,
        "permitted": True,
        "as_of": today.isoformat(),
        "retain_until": (today + timedelta(days=1)).isoformat(),
        "files": [],
    }
    with TemporaryDirectory(prefix="vmg-invented-") as tmp:
        folder = Path(tmp).resolve()
        for index, shop in enumerate(ids):
            name = shop + ".json"
            manifest["files"].append({"shop_id": shop, "file": name})
            rows = [
                {"username": f"toy_{j}"}
                for offset in (index, (index - 1) % shops)
                for j in range(offset, respondents, shops)
            ]
            rows.append({"username": f"@TOY_{index}"})
            (folder / name).write_text(json.dumps(rows), encoding="utf8")
        (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        result = count_panel(folder, ids, as_of=manifest["as_of"])
    quotient, remainder = divmod(respondents, shops)
    oracle = {}
    for i, shop in enumerate(ids):
        key = tuple(sorted([shop, ids[(i + 1) % shops]]))
        oracle[key] = quotient + int(i < remainder)
    expected = [{"a": a, "b": b, "shared": n} for (a, b), n in sorted(oracle.items())]
    if (
        result["pairs"] != expected
        or result["respondents"] != respondents
        or result["observations"] != respondents * 2
        or result["shops"] != shops
        or result["route"] != "B"
    ):
        raise ValueError("simulated positive counts disagree with the cyclic construction")
    return result
