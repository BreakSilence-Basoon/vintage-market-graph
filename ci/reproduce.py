"""Executable research checks. Run at the repository root against synthetic data."""

import json
import re
import subprocess
from pathlib import Path

import yaml


def verify():
    files = set(subprocess.check_output(["git", "ls-files", "-z"]).decode().split("\0"))
    files.discard("")
    allowed = {
        "documents.tsv",
        "examples/synthetic/shops.tsv",
        "examples/synthetic/observations.tsv",
    }
    for name in files:
        path = Path(name)
        if (
            name.startswith(("private/", "data/", "outputs/"))
            or ".duckdb" in name
            or (
                path.suffix in {".tsv", ".csv", ".parquet", ".jsonl", ".sqlite", ".db", ".zip"}
                and name not in allowed
            )
        ):
            raise ValueError(f"unexpected tracked data file: {name}")
        if path.suffix == ".md":
            for dest in re.findall(r"\]\(([^)\s]+)\)", path.read_text(encoding="utf-8")):
                if dest.startswith(("https://", "#", "mailto:")):
                    continue
                linked = (
                    (path.parent / dest.split("#")[0]).resolve().relative_to(Path.cwd().resolve())
                )
                if linked.as_posix() not in files:
                    raise ValueError(f"broken link {name} -> {dest}")
    citation = yaml.safe_load(Path("CITATION.cff").read_text(encoding="utf-8"))
    assert citation["cff-version"] == "1.2.0" and citation["authors"] and citation["title"]
    for line in Path("documents.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        assert line.split("\t")[0] in files, line
    nb = json.loads(Path("notebooks/01-cofollow.ipynb").read_text(encoding="utf-8"))
    state = {}
    for cell in nb["cells"]:
        if cell["cell_type"] == "code":
            assert not cell["outputs"] and cell["execution_count"] is None
            exec(compile("".join(cell["source"]), cell["id"], "exec"), state)
    summary = json.loads(
        Path("examples/synthetic/results/summary.json").read_text(encoding="utf-8")
    )
    assert summary["synthetic"] and len(summary["pairs"]) == 28
    for p in summary["pairs"]:
        i, j = [state["ids"].index(p[k]) for k in ("a", "b")]
        assert p["shared"] == state["C"][i][j] and p["comparable"] == state["N"][i][j]
    print("Reproduced all 28 synthetic pairs from two independent calculations.")


if __name__ == "__main__":
    verify()
