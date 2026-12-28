# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

Estudamos as lojas de roupas vintage que atuam na Coreia do Sul. Comparamos os canais de venda e o mix de produtos com a sobreposição de públicos no Instagram.

## Executar o exemplo sintético

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Abra o HTML gerado no navegador. O exemplo usa oito lojas fictícias e doze respostas simuladas. Dados ausentes permanecem desconhecidos. É possível comparar as características das lojas sem dados de seguidores.

O protocolo em coreano descreve a amostragem e seus limites. O exemplo não permite estimar a cobertura de mercado nem o desempenho comercial.

[Protocolo (KO)](docs/protocol.ko.md) · [Formato (KO)](docs/schema.md) · [Caderno (KO)](notebooks/01-cofollow.ipynb) · [Contribuir](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
