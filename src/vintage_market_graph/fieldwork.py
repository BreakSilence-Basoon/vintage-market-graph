"""Checkpoint a human-reviewed Korean shop register and a stratified search plan."""

import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

import duckdb

from .inputs import CHANNELS, records

FIELDS = "shop_id name handle homepage source_url channel evidence_ko checked_on".split()
REGIONS = "서울 부산 대구 인천 광주광역시 대전 울산 세종 경기 강원 충북 충남 전북 전남 경북 경남 제주".split()
SOURCES = {
    "web": "빈티지 의류 쇼핑몰 인스타그램",
    "local": "구제 옷가게 매장 인스타그램",
    "directory": "빈티지 의류 플리마켓 참여 셀러",
    "social": "세컨핸드 의류 주문 인스타그램",
}
NATIONAL = [
    "일본 빈티지 의류 키치 온라인몰",
    "빈티지 갸루 의류 온라인 주문",
    "구제 스트릿 빈티지 쇼핑몰",
    "빈티지 의류 온라인 전용 판매 인스타",
    "빈티지 의류 DM 주문 국내배송",
    "구제 의류 빈티지 셀렉트숍 택배",
]


def plan():
    for i, region in enumerate(REGIONS, start=1):
        for key, phrase in SOURCES.items():
            yield (f"KR{i:02}-{key}", f"{region} {phrase}")
    for i, query in enumerate(NATIONAL, start=1):
        yield (f"KR00-{i:02}", query)


def sync(con: duckdb.DuckDBPyConnection, path: Path) -> int:
    """Append evidence revisions and preserve work across retries. One writer."""
    rows = records(path, FIELDS)
    handles = set()
    for row in rows:
        h = row["handle"].lower()
        if not re.fullmatch("[a-z0-9_.]{1,30}", h) or h in handles:
            raise ValueError("invalid or duplicate handle")
        handles.add(h)
        row["handle"] = h
        date.fromisoformat(row["checked_on"])
        if row["channel"] not in CHANNELS:
            raise ValueError("invalid channel")
        for key in ["homepage", "source_url"]:
            url = urlsplit(row[key])
            if key == "homepage" and row[key] == "unknown":
                continue
            if (
                not url.hostname
                or url.scheme not in {"http", "https"}
                or url.username
                or url.password
            ):
                raise ValueError("expected public source link")
    con.begin()
    try:
        con.execute("""
            CREATE TABLE IF NOT EXISTS evidence (
                shop_id VARCHAR, name VARCHAR, handle VARCHAR, homepage VARCHAR,
                source_url VARCHAR, channel VARCHAR, evidence_ko VARCHAR, checked_on DATE,
                PRIMARY KEY (shop_id, checked_on)
            );
            CREATE OR REPLACE VIEW current_shops AS SELECT * FROM evidence
                QUALIFY row_number() OVER (PARTITION BY shop_id ORDER BY checked_on DESC) = 1;
            CREATE TABLE IF NOT EXISTS queue (
                task VARCHAR PRIMARY KEY, query VARCHAR, completed_at TIMESTAMP, note VARCHAR
            )
        """)
        con.executemany(
            "INSERT INTO queue(task, query) VALUES (?, ?) ON CONFLICT DO NOTHING", list(plan())
        )
        for row in rows:
            values = list(row.values())
            old = con.execute(
                "SELECT * FROM evidence WHERE shop_id=? AND checked_on=?", [values[0], values[-1]]
            ).fetchone()
            if old and list(map(str, old)) != values:
                raise ValueError("conflicting same-day evidence; review before adding a revision")
            if not old:
                con.execute("INSERT INTO evidence VALUES (?, ?, ?, ?, ?, ?, ?, ?)", values)
        if con.execute(
            "SELECT handle FROM current_shops GROUP BY handle HAVING count(*)>1"
        ).fetchone():
            raise ValueError("handle already linked to a different shop; review manually")
        con.commit()
    except Exception:
        con.rollback()
        raise
    return con.execute("SELECT count(*) FROM current_shops").fetchone()[0]


def complete(con, task: str, note: str):
    if not note.strip():
        raise ValueError("a source and outcome note is required")
    result = con.execute(
        "UPDATE queue SET completed_at=current_timestamp,note=? WHERE task=? AND completed_at IS NULL RETURNING task",
        [note, task],
    ).fetchone()
    if not result:
        raise ValueError("unknown or already completed task")


def pending(con, limit: int = 5):
    return con.execute(
        "SELECT task,query FROM queue WHERE completed_at IS NULL ORDER BY task LIMIT ?", [limit]
    ).fetchall()
