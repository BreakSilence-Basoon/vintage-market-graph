# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

This research protocol helps anyone running or planning a vintage apparel brand in South Korea assess its market position and identify shops to learn from. It compares styles, sales channels and prices within product categories. A separate analysis counts Instagram accounts observed following both shops in a pair.

**The contribution is a comparison method that other brands can repeat.** Record the viewing account separately from the reference brand. In each round, read each list once, as far as the interface allows. Shops found under these conditions are candidates for a content review. Market-wide claims require separate checks of the sampling frame and coverage.

New brands can use their intended product range, channels and prices. With partial follower lists, report the number of shared accounts observed and the extent of coverage. Leave overlap rates and rankings unset.

[Readiness checklist (KO)](docs/readiness.ko.md) · [Measurement (KO)](docs/measurement.ko.md) · [Graph methods (KO)](docs/graph-methods.ko.md) · [Literature review (KO)](docs/evidence.ko.md) · [References (BibTeX)](references.bib)

[Full study (KO)](docs/analysis-run.ko.md) reproduces product and post measurement, positioning, co-following, cluster stability and case selection for 15 fictional shops. The example provides no market estimates.

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

## Run the synthetic example

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Open the generated HTML locally. The initial graph compares eight fictional shops using twelve invented responses. A missing response stays unknown. Retail similarity can be computed without audience records.

The demo’s illustrative similarity score includes whether people appear in product photos. Protocol v1.1 evaluates that choice separately from retail similarity. The demo rankings provide no estimates of market coverage or sales.

[Protocol (KO)](docs/protocol.ko.md) · [Data format (KO)](docs/schema.md) · [Notebook (KO)](notebooks/01-cofollow.ipynb) · [Contribute](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
