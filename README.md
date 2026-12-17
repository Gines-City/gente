# Gente de Gines

Quién vive en cada parte de Gines (Sevilla), con datos públicos: renta, de dónde vienen los
ingresos, desigualdad, trabajo, estudios, edad, hogares y origen, sección censal a sección censal. En
[gentede.gines.city](https://gentede.gines.city) (también [gente.gines.city](https://gente.gines.city)).
Proyecto vecinal e independiente de [gines.city](https://gines.city), no es una web del Ayuntamiento.

Qué es y qué vendrá: [AGENTS.md](AGENTS.md) y [PLAN.md](PLAN.md).

## Datos

Todo sale de tablas públicas del INE, solo totales por sección: nunca datos de una persona.

    python3 -I tools/descargar.py gines        # tablas del INE, recortadas a Gines, en instancias/gines/fuentes/
    python3 -m venv .venv && .venv/bin/pip install -r tools/requirements.txt
    .venv/bin/python -I tools/secciones.py gines   # límites de las secciones, en instancias/gines/secciones.geojson
    python3 -I tools/barrios.py gines          # barrios de OpenStreetMap en cada sección, en instancias/gines/barrios.json
    python3 -I tools/movilidad.py gines        # viajes que salen y entran (Ministerio de Transportes, big data)
    node tools/infoelectoral.mjs .cache/infoelectoral 02202307 …   # ficheros del Ministerio del Interior, con Chrome
    python3 -I tools/elecciones.py gines       # resultados por mesa, sumados por sección
    python3 -I tools/nombres.py gines          # nombres y apellidos (IECA, solo Andalucía) y nombres por década (INE)
    python3 -I tools/construir.py gines        # public/datos.json y todas las páginas

o todo de una vez, diciendo qué ha cambiado (lo hace solo el día 3 de cada mes, en `.github/workflows/mensual.yml`):

    .venv/bin/python -I tools/actualizar.py gines

`descargar.py` busca la primera vez qué tabla del INE es la de la provincia y guarda sus números en
`instancia.json`. De cada tabla provincial se queda solo con las filas del municipio, y apunta en
`fuentes/fuentes.json` la dirección, la fecha y el SHA-256 de la descarga completa, para que cualquiera
pueda comprobar la copia. `construir.py` solo lee esas copias (y el GeoJSON de lugares, si lo hay):
escribe `public/datos.json` y, con `tools/paginas.py`, cada página, con los titulares sacados de los
datos. Los gráficos los dibuja `public/gente.js` en el navegador.

## Otro municipio

Las fuentes son nacionales: el mismo código sirve para cualquier municipio de España.

    mkdir instancias/mipueblo
    echo '{"slug": "mipueblo", "nombre": "Mi Pueblo", "municipio_ine": "41XXX"}' > instancias/mipueblo/instancia.json

y los pasos de arriba con `mipueblo`. El INE solo numera las secciones: `"nombres"` en `instancia.json`
(opcional) les da nombre, a partir de los barrios de `barrios.json`. `"lugares"` (opcional) es un GeoJSON de calles y lugares
para decir qué hay en cada sección; en Gines, el del [Callejero](https://callejero.gines.city).
Los titulares salen de los datos; los textos fijos están en `tools/paginas.py` y `tools/construir.py`.

## Licencia

- **Código:** [GNU AGPL-3.0](LICENSE) o posterior, como Transparencia Ciudadana y el Callejero.
- **Datos derivados** (`public/datos.json`, las copias de `instancias/`): [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
  Los datos originales son del Instituto Nacional de Estadística (INE): cítalo como fuente.
