# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

Estudiamos el mercado de ropa vintage en Corea del Sur. Comparamos los canales de venta y el surtido de las tiendas con el solapamiento de sus audiencias en Instagram.

## Ejecutar el ejemplo sintético

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Abre el HTML generado en el navegador. El ejemplo usa ocho tiendas ficticias y doce respuestas simuladas. Una respuesta desconocida queda sin determinar. Se pueden comparar atributos comerciales sin datos de seguidores.

El protocolo en coreano describe el muestreo y sus límites. Este ejemplo no permite inferir la cobertura del mercado ni el éxito comercial.

[Protocolo (KO)](docs/protocol.ko.md) · [Formato (KO)](docs/schema.md) · [Cuaderno (KO)](notebooks/01-cofollow.ipynb) · [Contribuir](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
