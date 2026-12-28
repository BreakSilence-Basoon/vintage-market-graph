"""Local command line entry point. All network observations must be supplied offline."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

import duckdb

from .analysis import analyze
from .fieldwork import FIELDS, complete, pending, sync
from .inputs import read_matrix, read_shops
from .position import rank


def calculate(folder: Path, target: str, threshold: int, *, synthetic: bool) -> dict:
    from .report import render

    shops_file = folder / "shops.tsv"
    matrix_file = folder / "observations.tsv"
    shops = read_shops(shops_file)
    ids = [s["shop_id"] for s in shops]
    observations = read_matrix(matrix_file, ids) if matrix_file.exists() else {}
    ranking = rank(shops, target)
    pairs = analyze(observations, ids, min_shared=threshold) if observations else []
    sources = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in [shops_file, matrix_file]
        if p.exists()
    }
    data = {
        "synthetic": synthetic,
        "input_sha256": sources,
        "target": target,
        "shops": len(shops),
        "respondents": len(observations),
        "unknown": sum(x is None for row in observations.values() for x in row.values()),
        "minimum_shared": threshold,
        "ranking": ranking,
        "pairs": pairs,
    }
    out_dir = folder / "results"
    out_dir.mkdir(exist_ok=True)
    html = render(shops, pairs, ranking, target=target, synthetic=synthetic, threshold=threshold)
    (out_dir / "graph.html").write_text(html, encoding="utf-8")
    (out_dir / "summary.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return data


def main():
    parser = argparse.ArgumentParser(prog="vmg", description="Korean vintage market research")
    cmd = parser.add_subparsers(dest="cmd", required=True)
    demo = cmd.add_parser("demo", help="Run the supplied synthetic example")
    demo.add_argument("--target", default="S01")
    local = cmd.add_parser(
        "analyze", help="Read private/analysis/shops.tsv and optional observations.tsv"
    )
    local.add_argument("--target", required=True)
    for p in [demo, local]:
        p.add_argument("--min-shared", type=int, default=2)
    cmd.add_parser("queue", help="Sync private shop register and show pending searches")
    done = cmd.add_parser("done", help="Record a completed discovery search")
    done.add_argument("task")
    done.add_argument("--note", required=True)
    study_demo = cmd.add_parser(
        "study-demo", help="Reproduce the positioning study on generated inputs"
    )
    study_demo.add_argument("--route", choices=list("ABCD"), default="D")
    study_demo.add_argument(
        "--planned", action="store_true", help="Use a proposed shop with no following"
    )
    local_study = cmd.add_parser(
        "study", help="Run the protocol on reviewed private/study/input.json"
    )
    local_study.add_argument(
        "--panel",
        action="store_true",
        help="Append a single reviewed bundle as partial positive observations to an A-only study",
    )
    counts = cmd.add_parser(
        "count-panel", help="Aggregate observed positive pairs only, with no dense matrix"
    )
    counts.add_argument(
        "--demo",
        action="store_true",
        help="Check a large invented panel instead of using local files",
    )
    args = parser.parse_args()
    try:
        if args.cmd == "count-panel":
            from .panel_counts import demo_counts, local_counts

            if args.demo:
                result, name = demo_counts(), None
            else:
                result, name = local_counts()
            print(
                f"synthetic={args.demo} route=B shops={result['shops']} respondents={result['respondents']} "
                f"observations={result['observations']} positive_pairs={len(result['pairs'])}"
            )
            if name:
                print(Path("private/study") / name)
            return
        if args.cmd in {"study-demo", "study"}:
            from .scenarios import example
            from .study import load_file, output

            synthetic = args.cmd == "study-demo"
            if synthetic:
                data = example(args.route, planned=args.planned)
                base = Path("examples/synthetic/results") / (
                    ("planned-" if args.planned else "active-") + args.route
                )
            else:
                data = load_file("private/study/input.json")
                if args.panel:
                    from .panel import load_panel

                    if (
                        data.get("synthetic") is not False
                        or data["frame"]["route"] != "A"
                        or data.get("observations")
                    ):
                        raise ValueError(
                            "require an A-only real study before linking a positive bundle"
                        )
                    roster = [shop["shop_id"] for shop in data["shops"] if not shop.get("planned")]
                    data["frame"], data["observations"] = load_panel(
                        Path("private/study/panel"), roster, as_of=data["as_of"]
                    )
                base = (
                    Path("private/study/results") / data["frame"]["route"]
                    if data["frame"]["route"] in ("A", "B", "C", "D")
                    else None
                )
                if base is None:
                    raise ValueError("unknown frame")
            result = output(data, base, synthetic=synthetic)
            if synthetic:
                (base / "input.json").write_text(
                    json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
                )
            print(
                f"route={result['route']} shops={len(result['shops'])} pairs={len(result['pairs'])} cluster={result['cluster']['status']}"
            )
            print(base / "study.html")
            return
        if args.cmd in {"demo", "analyze"}:
            if args.min_shared < 1:
                raise ValueError("min-shared must be positive")
            synthetic = args.cmd == "demo"
            folder = Path("examples/synthetic" if synthetic else "private/analysis")
            data = calculate(folder, args.target, args.min_shared, synthetic=synthetic)
            print(
                f"shops={data['shops']} respondents={data['respondents']} pairs={len(data['pairs'])}"
            )
            print(folder / "results/graph.html")
            return
        base = Path("private")
        base.mkdir(exist_ok=True)
        tsv = base / "shops-review.tsv"
        if not tsv.exists():
            with tsv.open("x", encoding="utf-8", newline="") as handle:
                csv.writer(handle, delimiter="\t").writerow(FIELDS)
        with duckdb.connect(str(base / "market.duckdb")) as con:
            n = sync(con, tsv)
            if args.cmd == "done":
                complete(con, args.task, args.note)
            total, finished = con.execute(
                "SELECT count(*),count(completed_at) FROM queue"
            ).fetchone()
            print(f"candidates={n} searches={finished}/{total}")
            for code, q in pending(con):
                print(f"{code}  {q}")
    except (ValueError, OSError, KeyError, TypeError, csv.Error, duckdb.Error) as e:
        parser.error(str(e))
