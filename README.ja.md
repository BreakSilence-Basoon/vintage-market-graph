# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

韓国でヴィンテージ衣料のブランドを運営している人や、立ち上げを考えている人が、市場での位置づけを把握し、参考にするショップを選ぶための研究計画です。服のジャンル、販売経路、同じ品目の価格帯を比較します。Instagramで実際に両店をフォローしているアカウントの重なりは別に調べます。

**本研究では、他のブランドでも繰り返し使える比較手順を公開します。** 閲覧に使うアカウントと比較の基準となるブランドを分けて記録します。各回の調査では、各リストを画面で確認できる最後の項目まで一度ずつ読み取ります。こうして見つけた店舗は、投稿内容を比較する際の候補です。市場全体について論じるには、調査対象の選び方と観測範囲を別途検証する必要があります。

開業前でも、予定している品ぞろえや販売経路、価格帯で比較できます。フォロワー一覧の一部しか確認できない場合は、両店に共通するアカウントの確認数と調査範囲だけを示し、重複率の算出や順位づけは見送ります。

[開始前の確認事項 (KO)](docs/readiness.ko.md) · [測定基準 (KO)](docs/measurement.ko.md) · [グラフ分析 (KO)](docs/graph-methods.ko.md) · [先行研究 (KO)](docs/evidence.ko.md) · [参考文献 (BibTeX)](references.bib)

[統合分析の手順（韓国語）](docs/analysis-run.ko.md)では、架空の15店舗の商品と投稿をもとに、市場での位置づけ、共通フォロワー、クラスタの安定性、参考事例の選定を検証する。結果は実際の市場を推定したものではない。

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

## 架空データで試す

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

生成されたHTMLをブラウザーで開きます。架空の8店舗と12件の回答を使います。未確認の回答は不明のまま扱います。フォロー関係がなくても店舗の特徴を比較できます。

デモの類似度や順位は計算例です。デモでは商品写真に人物が写っているかどうかを得点に含めます。研究計画 v1.1 では、この点を販売形態や品ぞろえの類似度とは別に評価します。この例から市場全体の網羅率や売上は推定できません。

[調査計画 (KO)](docs/protocol.ko.md) · [データ形式 (KO)](docs/schema.md) · [ノートブック (KO)](notebooks/01-cofollow.ipynb) · [貢献方法](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
