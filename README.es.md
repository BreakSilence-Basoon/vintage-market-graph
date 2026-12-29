# Vintage Market Graph

[한국어](README.md) · [English](README.en.md) · [日本語](README.ja.md) · [Español](README.es.md) · [Português (Brasil)](README.pt-BR.md)

Este protocolo de investigación ayuda a quienes gestionan o planean lanzar una marca de ropa vintage en Corea del Sur a evaluar su posición en el mercado y elegir tiendas de referencia. Compara estilos, canales de venta y precios de prendas de la misma categoría. Por separado, examina cuántas cuentas de Instagram siguen a ambas tiendas de cada par.

**El estudio propone un método de comparación que otras marcas pueden repetir.** La cuenta desde la que se consulta la lista y la marca de referencia se registran por separado. En cada ronda se recorre cada lista una sola vez, hasta la última entrada visible. Las tiendas identificadas en esas condiciones son candidatas para analizar su contenido. Para extraer conclusiones sobre todo el mercado hay que verificar por separado el marco de muestreo y la cobertura.

Una marca nueva puede usar el surtido, los canales y los precios previstos. Si las listas de seguidores son parciales, solo se informa del número de cuentas en común que se pudo confirmar y del alcance de la observación. Se omiten los porcentajes y las clasificaciones por coincidencia de seguidores.

[Comprobaciones previas (KO)](docs/readiness.ko.md) · [Medición (KO)](docs/measurement.ko.md) · [Análisis de grafos (KO)](docs/graph-methods.ko.md) · [Estudios previos (KO)](docs/evidence.ko.md) · [Referencias (BibTeX)](references.bib)

El [estudio completo (en coreano)](docs/analysis-run.ko.md) mide productos y publicaciones de 15 tiendas ficticias y compara el posicionamiento, las audiencias compartidas y la estabilidad de los grupos para seleccionar casos de referencia. Los resultados solo describen el ejemplo.

```sh
uv run --locked vmg study-demo
```

`examples/synthetic/results/active-D/study.html`

## Ejecutar el ejemplo sintético

Python 3.11–3.14 · [uv](https://docs.astral.sh/uv/)

```sh
uv sync --locked
uv run --locked vmg demo
```

`examples/synthetic/results/graph.html` · `examples/synthetic/results/summary.json`

Abre el HTML generado en el navegador. El ejemplo usa ocho tiendas ficticias y doce respuestas simuladas. Una respuesta desconocida queda sin determinar. Se pueden comparar atributos comerciales sin datos de seguidores.

Las puntuaciones y clasificaciones del ejemplo son ilustrativas. El cálculo de similitud del ejemplo tiene en cuenta si aparecen personas en las fotos de producto. El protocolo v1.1 evalúa este aspecto por separado. El ejemplo no permite estimar la cobertura del mercado ni las ventas.

[Protocolo (KO)](docs/protocol.ko.md) · [Formato (KO)](docs/schema.md) · [Cuaderno (KO)](notebooks/01-cofollow.ipynb) · [Contribuir](CONTRIBUTING.md) · [INDEX](INDEX.md) · [CITATION.cff](CITATION.cff) · [LICENSE](LICENSING.md)
