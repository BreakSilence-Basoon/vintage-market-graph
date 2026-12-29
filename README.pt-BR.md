# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

Este protocolo de pesquisa ajuda quem administra ou planeja lançar uma marca de roupas vintage na Coreia do Sul a avaliar seu posicionamento no mercado e escolher lojas de referência. Compara estilos, canais de venda e preços de peças da mesma categoria. Em uma análise separada, examina quantas contas do Instagram seguem as duas lojas de cada par.

**Outras marcas podem repetir o procedimento para selecionar lojas cujo conteúdo desejam analisar.** A conta usada para consultar as listas e a marca de referência são registradas separadamente. Para tirar conclusões sobre todo o mercado, é preciso verificar a base de amostragem e a cobertura.

Os [limites de observação do protocolo v1.2 (KO)](docs/depth.ko.md) foram definidos após a análise dos registros preliminares. Para as 832 lojas candidatas, cada lista é consultada uma única vez. Cada conta é registrada uma vez por lista, na ordem da primeira confirmação, até o limite de 450 seguidores e 50 contas que a loja segue. Para verificar se a seleção de lojas muda ao ampliar a observação, escolhe-se previamente uma amostra estratificada de 42 lojas ainda não visitadas. Nessas lojas, a consulta prossegue na mesma visita até o total de 1.000 seguidores por loja, quando disponíveis.

Se a lista terminar antes, registram-se o total confirmado e o motivo da interrupção. Atingir o limite não garante que a lista esteja completa. Distingue-se a ordem de registro da ordem de exibição na tela. Os registros originais são preservados e as observações que excedem os limites comuns são analisadas à parte.

Uma marca nova pode usar o mix de produtos, os canais e os preços planejados. Se as listas de seguidores forem parciais, informe apenas o número de contas em comum que foi possível confirmar e o alcance da observação. Não calcule percentuais nem monte rankings de sobreposição de seguidores nesse caso.

[Verificações iniciais (KO)](docs/readiness.ko.md) · [Medição (KO)](docs/measurement.ko.md) · [Análise de grafos (KO)](docs/graph-methods.ko.md) · [Estudos anteriores (KO)](docs/evidence.ko.md) · [Referências (BibTeX)](references.bib)

O [estudo completo (em coreano)](docs/analysis-run.ko.md) reproduz a análise dos produtos e das publicações de 15 lojas fictícias. Compara o posicionamento, o público em comum e a estabilidade dos grupos para selecionar referências. Os resultados descrevem apenas o exemplo.

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

## Executar o exemplo sintético

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Abra o HTML gerado no navegador. O exemplo usa oito lojas fictícias e doze respostas simuladas. Dados ausentes permanecem desconhecidos. É possível comparar as características das lojas sem dados de seguidores.

As pontuações e classificações do exemplo são ilustrativas. O cálculo de similaridade do exemplo leva em conta a presença de pessoas nas fotos dos produtos. O protocolo v1.2 avalia esse aspecto separadamente. O exemplo não permite estimar a cobertura do mercado nem as vendas.

[Protocolo (KO)](docs/protocol.ko.md) · [Formato (KO)](docs/schema.md) · [Caderno (KO)](notebooks/01-cofollow.ipynb) · [Contribuir](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
