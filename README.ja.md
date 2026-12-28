# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

韓国でヴィンテージ衣料のブランドを運営している人や、立ち上げを考えている人が、市場での位置づけを把握し、参考にするショップを選ぶための研究計画です。服のジャンル、販売経路、同じ品目の価格帯を比較します。Instagramで実際に両店をフォローしているアカウントの重なりは別に調べます。

開業前でも、予定している品ぞろえや販売経路、価格帯で比較できます。フォロワー一覧の一部しか確認できない場合は、両店に共通するアカウントの確認数と調査範囲だけを示し、重複率の算出や順位づけは見送ります。

[開始前の確認事項 (KO)](docs/readiness.ko.md) · [測定基準 (KO)](docs/measurement.ko.md) · [グラフ分析 (KO)](docs/graph-methods.ko.md) · [先行研究 (KO)](docs/evidence.ko.md) · [参考文献 (BibTeX)](references.bib)

[統合分析の手順（韓国語）](docs/analysis-run.ko.md)では、架空の15店舗の商品と投稿をもとに、市場での位置づけ、共通フォロワー、クラスタの安定性、参考事例の選定を検証する。結果は実際の市場を推定したものではない。

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

`uv run --locked vmg count-panel --demo` で仮想の700店舗と10万アカウントを使った集計を検算する。部分名簿では両店で確認できたアカウント数だけを数え、クラスタリング、比率、順位の算出は保留する。

## 架空データで試す

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

生成されたHTMLをブラウザーで開きます。架空の8店舗と12件の回答を使います。未確認の回答は不明のまま扱います。フォロー関係がなくても店舗の特徴を比較できます。

デモの類似度や順位は計算例です。デモでは商品写真に人物が写っているかどうかを得点に含めます。研究計画 v1.0 では、この点を販売形態や品ぞろえの類似度とは別に評価します。この例から市場全体の網羅率や売上は推定できません。

[調査計画 (KO)](docs/protocol.ko.md) · [データ形式 (KO)](docs/schema.md) · [ノートブック (KO)](notebooks/01-cofollow.ipynb) · [貢献方法](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
