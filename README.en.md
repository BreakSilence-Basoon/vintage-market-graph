# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

We study how vintage apparel shops serving South Korea compare in retail format, merchandise and shared Instagram audiences.

## Run the synthetic example

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Open the generated HTML locally. The initial graph compares eight fictional shops using twelve invented responses. A missing response stays unknown. Retail similarity can be computed without audience records.

The Korean protocol describes the sampling plan and measurement limits. The example provides no estimate of market coverage or commercial success.

[Protocol (KO)](docs/protocol.ko.md) · [Data format (KO)](docs/schema.md) · [Notebook (KO)](notebooks/01-cofollow.ipynb) · [Contribute](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
