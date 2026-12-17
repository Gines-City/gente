"""Build the page data from the saved copies: no network unless the instance lists places.

    python3 -I tools/construir.py gines

Reads instancias/<slug>/fuentes/ (from descargar.py) and secciones.geojson (from secciones.py),
and writes public/datos.json plus public/index.html (the template with the data inside, so the
page works as one file). If instancia.json has "lugares" (a GeoJSON URL of streets and places,
such as the Callejero's), each section lists the places that fall mostly inside it.
"""

import csv
import json
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
GEO = {"Provincias", "Municipios", "Distritos", "Secciones"}

RENTA = "Indicadores de renta media y mediana"
FUENTES = "Distribución por fuente de ingresos"
GINI = "Índice de Gini y Distribución de la renta P80/P20"
DEMO = "Indicadores demográficos"
UMBRALES = "Porcentaje de población con ingresos por unidad de consumo por debajo/encima de determinados umbrales relativos por sexo"
ESTUDIOS = "Población de 15 y más años por sexo y nivel de estudios (agrupado)"
ACTIVIDAD = "Población de 16 y más años por sexo y relación con la actividad (agrupado)"


def numero(texto):
    texto = texto.strip()
    if texto in ("", ".", ".."):  # the INE hides figures too small to publish
        return None
    return float(texto.replace(".", "").replace(",", "."))


def leer(carpeta, manifiesto, nombre):
    """{unit: {key: {period: value}}}, unit being the 3-digit section or "municipio"."""
    entrada = next(m for m in manifiesto if m["nombre"] == nombre)
    datos = {}
    with (carpeta / "fuentes" / entrada["fichero"]).open(encoding="utf-8") as f:
        filas = csv.reader(f, delimiter=";")
        cabecera = next(filas)
        geo = {c: i for i, c in enumerate(cabecera) if c in GEO}
        dims = [i for i, c in enumerate(cabecera) if c not in GEO and c not in ("Periodo", "Total")]
        sexo = [i for i, c in enumerate(cabecera) if c == "Sexo"]
        for fila in filas:
            if any(fila[i] != "Total" for i in sexo):
                continue
            seccion = fila[geo["Secciones"]].split(" ")[0] if "Secciones" in geo else ""
            if seccion:
                unidad = seccion[-3:]
            elif "Distritos" in geo and fila[geo["Distritos"]]:
                continue  # district rows: in a one-district town they repeat the municipality
            else:
                unidad = "municipio"
            clave = fila[dims[-1]]
            periodo = fila[cabecera.index("Periodo")]
            datos.setdefault(unidad, {}).setdefault(clave, {})[periodo] = numero(fila[-1])
    return datos


def ultimo(serie):
    anos = sorted(a for a, v in serie.items() if v is not None)
    return anos[-1] if anos else None


def puntos(coords):
    if isinstance(coords[0], (int, float)):
        return [coords]
    return [p for c in coords for p in puntos(c)]


def dentro(p, anillo):
    x, y = p[0], p[1]
    res = False
    for i in range(len(anillo)):
        x1, y1 = anillo[i]
        x2, y2 = anillo[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            res = not res
    return res


def en_seccion(p, geometria):
    poligonos = [geometria["coordinates"]] if geometria["type"] == "Polygon" else geometria["coordinates"]
    return any(dentro(p, pol[0]) and not any(dentro(p, h) for h in pol[1:]) for pol in poligonos)


ORDEN_LUGARES = {"avenida": 0, "plaza": 1, "parque": 2, "centro educativo": 3, "biblioteca": 3,
                 "ayuntamiento": 3, "centro de salud": 3, "estadio": 3, "calle": 5}


def lugares_por_seccion(url, secciones):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        lugares = json.load(r)["features"]
    por = {s["properties"]["seccion"]: [] for s in secciones}
    for lugar in lugares:
        ps = puntos(lugar["geometry"]["coordinates"])
        cuenta = [sum(en_seccion(p, s["geometry"]) for p in ps) for s in secciones]
        if max(cuenta) > 0:  # the section holding most of its points
            por[secciones[cuenta.index(max(cuenta))]["properties"]["seccion"]].append(lugar["properties"])
    for lista in por.values():
        lista.sort(key=lambda p: (ORDEN_LUGARES.get(p.get("tipo"), 4), p.get("nombre", "")))
    return por


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    manifiesto = json.loads((carpeta / "fuentes" / "fuentes.json").read_text())
    secciones = json.loads((carpeta / "secciones.geojson").read_text())["features"]

    renta, fuentes, gini = (leer(carpeta, manifiesto, n) for n in (RENTA, FUENTES, GINI))
    demo, umbrales = leer(carpeta, manifiesto, DEMO), leer(carpeta, manifiesto, UMBRALES)
    estudios, actividad = leer(carpeta, manifiesto, ESTUDIOS), leer(carpeta, manifiesto, ACTIVIDAD)
    A = ultimo(renta["municipio"]["Renta neta media por persona"])           # Atlas year
    C = ultimo(actividad["municipio"]["Total"])                              # census year

    def ficha(u):
        act = actividad[u]
        parados, ocupados = act["Parado/a"][C], act["Ocupado/a"][C]
        return {
            "renta": renta[u]["Renta neta media por persona"],
            "hogar": renta[u]["Renta neta media por hogar"][A],
            "gini": gini[u]["Índice de Gini"][A],
            "p80p20": gini[u]["Distribución de la renta P80/P20"][A],
            "fuentes": {k.split(": ")[1]: v[A] for k, v in fuentes[u].items()},
            "edad": demo[u]["Edad media de la población"][A],
            "may65": demo[u]["Porcentaje de población de 65 y más años"][A],
            "men18": demo[u]["Porcentaje de población menor de 18 años"][A],
            "unip": demo[u]["Porcentaje de hogares unipersonales"][A],
            "tam": demo[u]["Tamaño medio del hogar"][A],
            "esp": demo[u]["Porcentaje de población española"][A],
            "pob": demo[u]["Población"][A],
            "bajo60": umbrales[u]["Población con ingresos por unidad de consumo por debajo 60% de la mediana"][A],
            "sobre200": umbrales[u]["Población con ingresos por unidad de consumo por encima 200% de la mediana"][A],
            "paro": round(100 * parados / (parados + ocupados), 1),
            "superior": round(100 * estudios[u]["Educación superior"][C] / estudios[u]["Total"][C], 1),
        }

    lugares = lugares_por_seccion(instancia["lugares"], secciones) if instancia.get("lugares") else {}
    salida = {"municipio": instancia["nombre"], "anos": {"atlas": A, "censo": C}, "secciones": []}
    for s in secciones:
        codigo = s["properties"]["seccion"]
        x = ficha(codigo[-3:])
        aqui = lugares.get(codigo, [])
        anillo = s["geometry"]["coordinates"][0] if s["geometry"]["type"] == "Polygon" else s["geometry"]["coordinates"][0][0]
        x.update({
            "id": codigo, "n": int(codigo[-3:]),
            "lugares": [p["nombre"] for p in aqui[:5]], "num_lugares": len(aqui),
            "calles": sorted({p["nombre"] for p in aqui}),  # for the search box
            "geom": [[round(a, 5), round(b, 5)] for a, b in anillo],
        })
        salida["secciones"].append(x)
    salida["gines"] = ficha("municipio")

    publico = RAIZ / "public"
    texto = json.dumps(salida, ensure_ascii=False, separators=(",", ":"))
    (publico / "datos.json").write_text(texto + "\n")
    plantilla = (publico / "plantilla.html").read_text()
    (publico / "index.html").write_text(plantilla.replace("__DATOS__", texto.replace("</", "<\\/")))
    print(f"{len(salida['secciones'])} secciones · Atlas {A} · censo {C} → public/index.html")


if __name__ == "__main__":
    main()
