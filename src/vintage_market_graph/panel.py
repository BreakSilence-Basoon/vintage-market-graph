"""Offline, positive-only linkage of reviewed local shop lists.

Accepted shapes are project conventions demonstrated by synthetic fixtures.
No particular platform or export version is certified. Source review, consent,
handle reuse, scope and the scan window require independent verification.
"""

import json
import os
import re
import stat
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from pathlib import Path
from secrets import token_hex

_CODE = re.compile(r"[A-Z][A-Z0-9_-]{1,31}")
_FILE = re.compile(r"[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)*\.json", re.IGNORECASE | re.ASCII)
_DEVICE = re.compile(r"(?:CON|PRN|AUX|NUL|COM\d|LPT\d)", re.IGNORECASE | re.ASCII)
_HANDLE = re.compile(r"@?[A-Za-z0-9_.]{1,30}")
_KST = timezone(timedelta(hours=9))
_MIB = 1024 * 1024
_MAX_PART = 16 * _MIB
_MAX_TOTAL = 128 * _MIB
_MAX_CELLS = 2_000_000
_MAX_SHOPS = 4096
_MAX_RESPONDENTS = 500_000
_MAX_OBSERVATIONS = 2_000_000
_MAX_PAIR_ADDITIONS = 2_000_000
_FIELDS = {"route", "source_id", "reviewed", "permitted", "as_of", "retain_until", "files"}


def _require(ok, why):
    if not ok:
        # Never echo a source path, JSON value, respondent or row in errors.
        raise ValueError("panel: " + why)


def _day(value):
    try:
        result = date.fromisoformat(value)
    except (TypeError, ValueError):
        raise ValueError("panel: invalid date") from None
    _require(value == result.isoformat(), "use YYYY-MM-DD")
    return result


def _object(pairs):
    result = {}
    for key, value in pairs:
        _require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def _invalid_number(_):
    raise ValueError("panel: invalid JSON number")


def _local(path):
    """Check all directory components, including Windows reparse points."""
    path = Path(path)
    _require(".." not in path.parts and not path.anchor.startswith(("//", "\\\\")), "invalid root")
    if path.drive:
        _require(path.is_absolute(), "invalid drive-relative root")
    path = path.absolute()
    _require(not path.anchor.startswith(("//", "\\\\")), "expected a local root")
    for ancestor in [*reversed(path.parents), path]:
        meta = ancestor.lstat()
        _require(stat.S_ISDIR(meta.st_mode) and not _redirected(meta), "expected a plain directory")
    return path


def _redirected(meta):
    return bool(getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def _read(path, limit):
    before = path.lstat()
    _require(
        stat.S_ISREG(before.st_mode) and not _redirected(before) and before.st_nlink == 1,
        "expected a local file without links",
    )
    _require(0 < before.st_size <= limit, "empty file or byte limit exceeded")
    with path.open("rb") as handle:
        opened = os.fstat(handle.fileno())
        _require(os.path.samestat(before, opened), "file changed during review")
        raw = handle.read(before.st_size + 1)
        after = os.fstat(handle.fileno())
    _require(
        before.st_size == len(raw) and before.st_mtime_ns == after.st_mtime_ns,
        "file changed during review",
    )
    try:
        value = json.loads(
            raw.decode("utf-8-sig"), object_pairs_hook=_object, parse_constant=_invalid_number
        )
    except (ValueError, RecursionError):
        raise ValueError("panel: invalid UTF-8 JSON or duplicate key") from None
    return value, len(raw)


def _parts(manifest, roster, as_of):
    _require(isinstance(manifest, dict) and manifest.keys() == _FIELDS, "invalid manifest fields")
    _require(manifest["route"] == "B", "only partial lists (B) are allowed")
    _require(
        manifest["reviewed"] is True and manifest["permitted"] is True,
        "confirm source review and permitted use for every file",
    )
    source = manifest["source_id"]
    _require(isinstance(source, str) and _CODE.fullmatch(source), "expected a source code")
    today = datetime.now(_KST).date()
    _require(
        as_of == manifest["as_of"] and _day(as_of) <= today <= _day(manifest["retain_until"]),
        "reference date mismatch, future date or expired retention",
    )
    files = manifest["files"]
    _require(isinstance(files, list) and 0 < len(files) <= 4096, "expected 1 to 4096 file records")
    seen = {"manifest.json"}
    parts = []
    for item in files:
        _require(
            isinstance(item, dict) and item.keys() == {"shop_id", "file"}, "invalid file record"
        )
        shop, name = item["shop_id"], item["file"]
        _require(isinstance(shop, str) and shop in roster, "unknown shop")
        _require(
            isinstance(name, str)
            and len(name) <= 255
            and _FILE.fullmatch(name)
            and not _DEVICE.fullmatch(name.split(".", 1)[0]),
            "use a plain JSON filename directly inside the panel directory",
        )
        _require(name.lower() not in seen, "file listed more than once")
        seen.add(name.lower())
        parts.append((shop, name))
    return parts


def _handles(document, shop):
    if isinstance(document, dict):
        _require(
            set(document) <= {"rows", "shop_id"} and document.get("shop_id", shop) == shop,
            "invalid rows wrapper or mismatched shop",
        )
        document = document.get("rows")
    _require(isinstance(document, list), "expected a list of positive observations")
    for item in document:
        _require(
            isinstance(item, dict) and item.get("shop_id", shop) == shop, "invalid row or shop"
        )
        if "string_list_data" in item:
            data = item["string_list_data"]
            _require(
                set(item) <= {"string_list_data", "media_list_data", "title", "shop_id"}
                and isinstance(data, list)
                and len(data) == 1
                and isinstance(data[0], dict)
                and set(data[0]) <= {"value", "href", "timestamp"},
                "expected one unambiguous positive per row",
            )
            value = data[0].get("value")
        else:
            _require(set(item) <= {"username", "shop_id"}, "expected a username-only row")
            value = item.get("username")
        _require(isinstance(value, str) and _HANDLE.fullmatch(value), "invalid account label")
        handle = value.removeprefix("@").lower()
        _require(
            not handle.startswith(".") and not handle.endswith(".") and ".." not in handle,
            "invalid account label",
        )
        yield handle


def _reviewed_links(root, roster, as_of, *, sparse):
    """Validate one batch and deduplicate positive links before either output."""
    _require(
        isinstance(roster, list)
        and len(roster) >= 2
        and all(isinstance(s, str) and _CODE.fullmatch(s) for s in roster)
        and len(set(roster)) == len(roster),
        "expected at least two distinct study shop codes",
    )
    if sparse:
        _require(len(roster) <= _MAX_SHOPS, "shop limit exceeded")
    seen = {}
    observations = 0
    additions = 0
    remaining = _MAX_TOTAL
    try:
        root = _local(root)
        manifest, _ = _read(root / "manifest.json", _MIB)
        parts = _parts(manifest, set(roster), as_of)
        for shop, name in parts:
            document, size = _read(root / name, min(_MAX_PART, remaining))
            remaining -= size
            for handle in _handles(document, shop):
                if handle not in seen:
                    if sparse:
                        _require(len(seen) < _MAX_RESPONDENTS, "respondent limit exceeded")
                    else:
                        _require(
                            (len(seen) + 1) * len(roster) <= _MAX_CELLS,
                            "matrix cell limit exceeded",
                        )
                    seen[handle] = set()
                observed = seen[handle]
                if shop not in observed:
                    observations += 1
                    if sparse:
                        _require(observations <= _MAX_OBSERVATIONS, "observation limit exceeded")
                    additions += len(observed)
                    _require(additions <= _MAX_PAIR_ADDITIONS, "pair contribution limit exceeded")
                    observed.add(shop)
            del document
    except OSError:
        raise ValueError("panel: cannot read local folder or JSON file") from None
    _require(bool(seen), "no positive observations")
    return manifest, seen, observations


def load_panel(
    root: Path, roster: list[str], *, as_of: str
) -> tuple[dict, dict[str, dict[str, int | None]]]:
    """Read a complete batch of available parts on each call, without writing files.

    Every shop must have a preassigned study code. Missing parts and unlisted
    accounts leave unknown cells. A new call assigns fresh random respondent
    codes. Never join coded rows from separate calls or infer non-following.
    """
    manifest, seen, _ = _reviewed_links(root, roster, as_of, sparse=False)
    rows = {}
    for observed in seen.values():
        key = "P" + token_hex(15).upper()
        _require(
            key not in rows and key not in roster, "random code collision, retry the full batch"
        )
        row = dict.fromkeys(roster)
        for shop in observed:
            row[shop] = 1
        rows[key] = row
    frame = {
        "route": "B",
        "roster": list(roster),
        "source_id": manifest["source_id"],
        "reviewed": True,
        "permitted": True,
        "as_of": as_of,
        "retain_until": manifest["retain_until"],
        "absence_verified": False,
        "common_snapshot": False,
    }
    return frame, dict(sorted(rows.items()))


def count_panel(root: Path, roster: list[str], *, as_of: str) -> dict:
    """Aggregate observed positives in a partial batch without a respondent matrix.

    One normalized account contributes once per observed shop and once per
    unordered pair it connects. The roster includes shops without a file.
    Missing pairs are unknown. Results remain local pending disclosure review.
    """
    _, seen, observations = _reviewed_links(root, roster, as_of, sparse=True)
    respondents = len(seen)
    counts = Counter()
    for shops in seen.values():
        if len(shops) > 1:
            counts.update(combinations(sorted(shops), 2))
    del seen
    return {
        "route": "B",
        "shops": len(roster),
        "respondents": respondents,
        "observations": observations,
        "pairs": [{"a": a, "b": b, "shared": counts[a, b]} for a, b in sorted(counts)],
    }
