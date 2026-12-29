# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

韓国でヴィンテージ衣料のブランドを運営している人や、立ち上げを考えている人が、市場での位置づけを把握し、参考にするショップを選ぶための研究計画です。服のジャンル、販売経路、同じ品目の価格帯を比較します。Instagramで実際に両店をフォローしているアカウントの重なりは別に調べます。

**他のブランドでも、同じ手順で投稿内容を調べる候補店を選べます。** 閲覧に使うアカウントと比較の基準となるブランドを分けて記録します。市場全体について論じるには、調査対象の選び方と観測範囲を別途検証する必要があります。

[研究計画 v1.2 の観測上限（韓国語）](docs/depth.ko.md)は予備調査の記録を検討した後に決めました。候補の832店について、フォロワー一覧とフォロー中の一覧をそれぞれ一度だけ調べます。重複を除き、初めて確認した順に、フォロワーは最大450件、店舗がフォローしているアカウントは最大50件まで数えます。未調査の店舗から事前に層化抽出した42店では、同じ訪問中にフォロワーを合計最大1,000件まで確認し、観測範囲を広げると候補がどの程度変わるかを調べます。

一覧が先に終わった場合は、実際の確認件数と終了理由を記録します。上限に達しても、全件を確認できたとは限りません。記録順と画面での表示順を区別します。元の記録は保存し、共通の上限を超えた分は別に分析します。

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

デモの類似度や順位は計算例です。デモでは商品写真に人物が写っているかどうかを得点に含めます。研究計画 v1.2 では、この点を販売形態や品ぞろえの類似度とは別に評価します。この例から市場全体の網羅率や売上は推定できません。

[調査計画 (KO)](docs/protocol.ko.md) · [データ形式 (KO)](docs/schema.md) · [ノートブック (KO)](notebooks/01-cofollow.ipynb) · [貢献方法](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
