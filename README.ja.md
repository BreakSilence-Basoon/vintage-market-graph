# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

韓国国内で古着を販売するショップを対象に、販売形態や品ぞろえと、Instagramのフォロワーの重なりを比較する研究です。

## 架空データで試す

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

生成されたHTMLをブラウザーで開きます。架空の8店舗と12件の回答を使います。未確認の回答は不明のまま扱います。フォロー関係がなくても店舗の特徴を比較できます。

調査計画と測定上の限界は韓国語で記載しています。例から実際の市場規模や売上を推定することはできません。

[調査計画 (KO)](docs/protocol.ko.md) · [データ形式 (KO)](docs/schema.md) · [ノートブック (KO)](notebooks/01-cofollow.ipynb) · [貢献方法](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
