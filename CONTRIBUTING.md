# Contributing

Start with the [protocol](docs/protocol.ko.md). For a change to a measure, give its rationale, an alternative, a counterexample, the expected result and the limits of the comparison. Use only invented examples in issues, tests, logs and notebooks. Follow [SECURITY.md](SECURITY.md).

```sh
uv sync --locked
uv run --locked ruff format --check src tests ci
uv run --locked ruff check src tests ci
uv run --locked python -m unittest discover -s tests -v
uv run --locked vmg demo
uv run --locked python ci/reproduce.py
uv build --no-sources
```

Review the Git diff and the distribution contents before submitting. New documents must be tracked for the link check. Keep generated results and notebook outputs local. List the actual verification scope, any AI assistance and any remaining uncertainty. Contributions follow [LICENSING.md](LICENSING.md).
