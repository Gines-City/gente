"""Build the site from the saved copies: no network unless the instance lists places.

    python3 -I tools/construir.py gines

Reads instancias/<slug>/fuentes/ (from descargar.py) and secciones.geojson (from secciones.py),
writes public/datos.json (every figure, with its table and year) and every page (tools/paginas.py).
If instancia.json has "lugares" (a GeoJSON URL of streets and places, such as the Callejero's),
each section lists the places that fall mostly inside it, and the search box finds them.

Each table is read at the latest year in which it covers exactly the sections on the map: the INE
redraws sections now and then, and a year with a section that is not on the map (or without one
that is) would not match it.
"""

import csv
import gzip
from datetime import date, datetime, timedelta, timezone
import hashlib
import json
import re
import sys
from statistics import median
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # python -I leaves it out
import paginas  # noqa: E402
from movilidad import pascua  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
GEO = {"Provincias", "Municipios", "Distritos", "Secciones"}
G = "gines"  # key of the whole municipality next to the section numbers

T_RENTA = "Indicadores de renta media y mediana"
T_FUENTES = "Distribución por fuente de ingresos"
T_GINI = "Índice de Gini y Distribución de la renta P80/P20"
T_DEMO = "Indicadores demográficos"
T_RELATIVOS = "Porcentaje de población con ingresos por unidad de consumo por debajo/encima de determinados umbrales relativos por sexo"
T_FIJOS = "Porcentaje de población con ingresos por unidad de consumo por debajo de determinados umbrales fijos por sexo"
T_ESTUDIOS = "Población de 15 y más años por sexo y nivel de estudios (agrupado)"
T_ACTIVIDAD = "Población de 16 y más años por sexo y relación con la actividad (agrupado)"
T_EDAD = "Población por sexo y edad (grupos quinquenales)"
T_NACIMIENTO = "Población por sexo y relación entre lugar de nacimiento y lugar de residencia"
T_NACIONALIDAD = "Población por sexo y nacionalidad (española/extranjera)"
T_RAMA = "Ocupados de 16 y más años por sexo y rama de actividad"
T_OCUPACION = "Ocupados de 16 y más años por sexo y ocupación (agregada)"
T_SITUACION = "Ocupados de 16 y más años por sexo y situación profesional (agregada)"


def numero(texto):
    texto = texto.strip()
    if texto in ("", ".", ".."):  # "." is a figure the INE hides; "" a section that did not exist that year
        return None
    return float(texto.replace(".", "").replace(",", "."))


class Tabla:
    """One saved INE table: values[unit][key][period], unit a section number (1..n) or G."""

    def __init__(self, carpeta, entrada, secciones, sexo="Total"):
        self.id, self.nombre = entrada["tabla"], entrada["nombre"]
        self.valores = {}
        with (carpeta / "fuentes" / entrada["fichero"]).open(encoding="utf-8") as f:
            filas = csv.reader(f, delimiter=";")
            cab = next(filas)
            geo = {c: i for i, c in enumerate(cab) if c in GEO}
            dims = [i for i, c in enumerate(cab) if c not in GEO and c not in ("Periodo", "Total", "Sexo")]
            i_sexo = cab.index("Sexo") if "Sexo" in cab else None
            i_per = cab.index("Periodo")
            for fila in filas:
                if i_sexo is not None and fila[i_sexo] != sexo:
                    continue
                codigo = fila[geo["Secciones"]].split(" ")[0] if "Secciones" in geo else ""
                if codigo:
                    unidad = int(codigo[-3:]) if codigo[-3:].isdigit() and codigo[:5] == secciones["municipio"] else None
                elif "Distritos" in geo and fila[geo["Distritos"]]:
                    continue  # district rows: in a one-district town they repeat the municipality
                else:
                    unidad = G
                if unidad is None:
                    continue
                clave = " · ".join(fila[i] for i in dims)
                self.valores.setdefault(unidad, {}).setdefault(clave, {})[fila[i_per]] = numero(fila[-1])
        # The latest period whose sections are exactly the map's.
        mapa = set(secciones["numeros"])
        periodos = sorted({p for u in self.valores.values() for s in u.values() for p in s})
        validos = [p for p in periodos if self._unidades(p) == mapa]
        if not validos:
            sys.exit(f"La tabla {self.id} no tiene ningún año con las secciones del mapa")
        self.ano = validos[-1]
        self.anos = validos  # every period with the map's sections, for the series

    def _unidades(self, periodo):
        return {u for u, claves in self.valores.items() if u != G
                and any(s.get(periodo) is not None for s in claves.values())}

    def claves(self):
        return list(self.valores[G].keys())

    def v(self, unidad, clave, periodo=None):
        return self.valores.get(unidad, {}).get(clave, {}).get(periodo or self.ano)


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


def lugares_por_seccion(url, rasgos):
    """{section number: [place properties]}: each place goes to the section holding most of its points."""
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        lugares = json.load(r)["features"]
    por = {n: [] for n, _ in rasgos}
    for lugar in lugares:
        ps = puntos(lugar["geometry"]["coordinates"])
        cuenta = [sum(en_seccion(p, g) for p in ps) for _, g in rasgos]
        if max(cuenta) > 0:
            por[rasgos[cuenta.index(max(cuenta))][0]].append(lugar["properties"])
    for lista in por.values():
        lista.sort(key=lambda p: (ORDEN_LUGARES.get(p.get("tipo"), 4), p.get("nombre", "")))
    return por


def redondo(x, d=1):
    return None if x is None else round(x, d)


# Names as people write them. The registers keep them in capitals without accents and drop the
# particles ("MARIA CARMEN" is María del Carmen): the accents of every word, and the particles of the
# compound names that carry one, go here. A word not listed is only capitalised.
ACENTOS = {
    "ADRIAN": "Adrián", "AGUSTIN": "Agustín", "ALVARO": "Álvaro", "ALVAREZ": "Álvarez", "ANDRES": "Andrés", "ANGEL": "Ángel",
    "ANGELA": "Ángela", "ANGELES": "Ángeles", "BELEN": "Belén", "BENITEZ": "Benítez", "CONCEPCION": "Concepción", "CORTES": "Cortés",
    "DIAZ": "Díaz", "DOMINGUEZ": "Domínguez", "ENCARNACION": "Encarnación", "FERNANDEZ": "Fernández", "GOMEZ": "Gómez",
    "GONZALEZ": "González", "GUTIERREZ": "Gutiérrez", "HERNANDEZ": "Hernández", "IVAN": "Iván", "JESUS": "Jesús", "JIMENEZ": "Jiménez",
    "JOAQUIN": "Joaquín", "JOSE": "José", "LEON": "León", "LOPEZ": "López", "LUCIA": "Lucía", "MARIA": "María", "MARIN": "Marín",
    "MARQUEZ": "Márquez", "MARTIN": "Martín", "MARTINEZ": "Martínez", "MIGUEZ": "Míguez", "NICOLAS": "Nicolás", "PEREZ": "Pérez",
    "RAMIREZ": "Ramírez", "RAMON": "Ramón", "RAUL": "Raúl", "ROCIO": "Rocío", "RODRIGUEZ": "Rodríguez", "RUBEN": "Rubén",
    "SANCHEZ": "Sánchez", "SOFIA": "Sofía", "SUAREZ": "Suárez", "VAZQUEZ": "Vázquez", "VICTOR": "Víctor", "INES": "Inés",
    "OSCAR": "Óscar", "SEBASTIAN": "Sebastián", "TOMAS": "Tomás", "JULIAN": "Julián", "FERMIN": "Fermín", "CRISTOBAL": "Cristóbal",
    "ASCENSION": "Ascensión", "ASUNCION": "Asunción", "PURIFICACION": "Purificación", "VERONICA": "Verónica", "MONICA": "Mónica",
    "SALVADOR": "Salvador", "EUGENIA": "Eugenia", "ESTEFANIA": "Estefanía", "NOEMI": "Noemí", "VALERIA": "Valeria", "ANA": "Ana",
    "MARTI": "Martí", "ADAN": "Adán", "IÑIGO": "Íñigo", "ALEJANDRA": "Alejandra", "GARCIA": "García", "MUÑOZ": "Muñoz",
    "GALVEZ": "Gálvez", "BAÑOS": "Baños", "MENDEZ": "Méndez", "NUÑEZ": "Núñez", "IBAÑEZ": "Ibáñez", "VELAZQUEZ": "Velázquez",
    "RODRIGO": "Rodrigo", "LIDIA": "Lidia", "NATIVIDAD": "Natividad", "MILAGROS": "Milagros", "LAZARO": "Lázaro", "ESTEBAN": "Esteban",
}
PARTICULAS = {
    "MARIA CARMEN": "María del Carmen", "MARIA MAR": "María del Mar", "MARIA PILAR": "María del Pilar",
    "MARIA ANGELES": "María de los Ángeles", "MARIA ROCIO": "María del Rocío", "MARIA ROSARIO": "María del Rosario",
    "MARIA VALLE": "María del Valle", "MARIA CONSOLACION": "María de la Consolación", "MARIA REYES": "María de los Reyes",
    "MARIA MERCEDES": "María de las Mercedes", "MARIA LUZ": "María de la Luz", "MARIA ROSA": "María Rosa",
}


def legible(nombre):
    """'MARIA CARMEN' → 'María del Carmen', 'RODRIGUEZ' → 'Rodríguez'."""
    if nombre in PARTICULAS:
        return PARTICULAS[nombre]
    return " ".join(ACENTOS.get(p, p[:1] + p[1:].lower()) for p in nombre.split(" "))


def leer_url(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)


def centro_de(geometria):
    ps = puntos(geometria["coordinates"])
    return [sum(p[0] for p in ps) / len(ps), sum(p[1] for p in ps) / len(ps)]


EPOCAS = [("antes de 1960", None, 1959), ("de 1960 a 1979", 1960, 1979), ("de 1980 a 1999", 1980, 1999), ("de 2000 en adelante", 2000, None)]


def casas_y_calles(base, rasgos, lugares, numeros):
    """Homes, pools and streets per section, from the Callejero (base URL): every building and pool goes to the section
    its centre falls in; the street figures (shade, trees, noise, heat) are averaged over the section's streets,
    weighted by their length. Returns (indicators, compositions) in the shape of the INE ones, with their source."""
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    edificios = leer_url(base + "/capas/edificios.geojson")
    piscinas = leer_url(base + "/capas/piscinas.geojson")
    calles = leer_url(base + "/calles.json")
    U = numeros + [G]

    def seccion_de(geometria):
        c = centro_de(geometria)
        return next((n for n, g in rasgos if en_seccion(c, g)), None)

    viv = {u: {"viviendas": 0, "casas": 0, "m2": 0, "m2_viv": 0, "antes1980": 0, "con_anio": 0, "epocas": [0] * len(EPOCAS),
               "piscinas_casa": 0, "piscinas": 0} for u in U}
    for f in edificios["features"]:
        pr = f["properties"]
        n = seccion_de(f["geometry"])
        if n is None or not pr.get("viviendas"):
            continue
        for u in (n, G):
            v = viv[u]
            v["viviendas"] += pr["viviendas"]
            if pr["viviendas"] == 1:
                v["casas"] += 1
            if pr.get("m2") and pr.get("uso") == "residencial":
                v["m2"] += pr["m2"]
                v["m2_viv"] += pr["viviendas"]
            if pr.get("anio"):
                v["con_anio"] += pr["viviendas"]
                v["antes1980"] += pr["viviendas"] if pr["anio"] < 1980 else 0
                for i, (_, desde, hasta) in enumerate(EPOCAS):
                    if (desde is None or pr["anio"] >= desde) and (hasta is None or pr["anio"] <= hasta):
                        v["epocas"][i] += pr["viviendas"]
    for f in piscinas["features"]:
        n = seccion_de(f["geometry"])
        if n is None:
            continue
        for u in (n, G):
            viv[u]["piscinas"] += 1
            viv[u]["piscinas_casa"] += f["properties"].get("tipo") == "casa"

    seccion_calle = {p["id"]: n for n, props in lugares.items() for p in props if p.get("id")}
    medias = {}
    for campo in ("sombra_tarde_pct", "arboles_aceras_pct", "ruido_55db_pct", "calor_suelo_c"):
        suma, peso = {u: 0.0 for u in U}, {u: 0.0 for u in U}
        for c in calles["calles"]:
            n, v, l = seccion_calle.get(c["id"]), c.get(campo), c.get("longitud_m")
            if n is None or v is None or not l:
                continue
            for u in (n, G):
                suma[u] += v * l
                peso[u] += l
        medias[campo] = {str(u): (round(suma[u] / peso[u], 1) if peso[u] else None) for u in U}

    catastro = {"t": f"Catastro, consultado el {hoy}", "url": base + "/cifras", "nombre": "Callejero de Gines"}
    lidar = {"t": "LiDAR del IGN, 2024", "url": base + "/cifras", "nombre": "Callejero de Gines"}
    pct = lambda a, b: round(100 * a / b, 1) if b else None
    ind = {}

    def poner(k, t, corto, u, v, fuente, nota="", n=None, de=None, quien=None, base_eje=None):
        d = {"tema": "casas", "t": t, "corto": corto, "u": u, "ano": "", "tabla": None, "fuente": fuente, "nota": nota,
             "v": {str(x): v(x) for x in U}}
        if n:
            d.update({"n": {str(x): n(x) for x in U}, "de": {str(x): de(x) for x in U}, "quien": quien})
        if base_eje is not None:
            d["base"] = base_eje
        ind[k] = d

    poner("viviendas", "Viviendas", "Viviendas", "num", lambda u: viv[u]["viviendas"], catastro,
          nota="Viviendas de cada edificio según el Catastro.")
    poner("casas_pct", "Viviendas que son casas", "Casas", "pct", lambda u: pct(viv[u]["casas"], viv[u]["viviendas"]), catastro,
          nota="Edificios de una sola vivienda, entre todas las viviendas; el resto son pisos.",
          n=lambda u: viv[u]["casas"], de=lambda u: viv[u]["viviendas"], quien="casas")
    poner("antes1980", "Viviendas de antes de 1980", "Antes de 1980", "pct", lambda u: pct(viv[u]["antes1980"], viv[u]["con_anio"]), catastro,
          nota="Por el año de construcción de su edificio.", n=lambda u: viv[u]["antes1980"], de=lambda u: viv[u]["con_anio"], quien="viviendas")
    poner("m2_vivienda", "Superficie construida por vivienda", "m² por vivienda", "m2",
          lambda u: round(viv[u]["m2"] / viv[u]["m2_viv"]) if viv[u]["m2_viv"] else None, catastro,
          nota="Metros cuadrados construidos de los edificios de viviendas, entre sus viviendas: incluye muros, escaleras y zonas comunes.")
    poner("piscinas_casas", "Piscinas por cada 100 casas", "Piscinas por 100 casas", "dec",
          lambda u: round(100 * viv[u]["piscinas_casa"] / viv[u]["casas"], 1) if viv[u]["casas"] else None, catastro,
          nota="Piscinas de casas particulares, entre las casas; las de comunidad no cuentan.")
    poner("sombra", "Aceras a la sombra en las tardes de julio", "Sombra en julio", "pct", lambda u: medias["sombra_tarde_pct"][str(u)], lidar,
          nota="Media de sus calles, según lo largas que son: parte de las aceras a la sombra el 15 de julio de 15:00 a 20:00.")
    poner("arboles", "Aceras bajo los árboles", "Bajo árboles", "pct", lambda u: medias["arboles_aceras_pct"][str(u)], lidar,
          nota="Media de sus calles, según lo largas que son: parte de las aceras bajo la copa de un árbol.")
    poner("ruido", "Calle con más de 55 dB de tráfico", "Ruido de tráfico", "pct", lambda u: medias["ruido_55db_pct"][str(u)],
          {"t": "mapas de ruido de carreteras", "url": base + "/entorno", "nombre": "Callejero de Gines"},
          nota="Parte del largo de sus calles con más de 55 dB de media de día, tarde y noche, según los mapas estratégicos de ruido de la A-49 y de las carreteras de la Junta.")
    poner("calor", "Temperatura del suelo en julio", "Calor del suelo", "c", lambda u: medias["calor_suelo_c"][str(u)],
          {"t": "Landsat 8 y 9, julios de 2021 a 2026", "url": base + "/entorno", "nombre": "Callejero de Gines"},
          nota="Media de sus calles: temperatura de la superficie a mediodía en julio, medida desde satélite. No es la del aire.", base_eje=40)

    comp = {"epocas": {"tema": "casas", "t": "Cuándo se hicieron sus viviendas", "ano": "", "tabla": None, "fuente": catastro, "quien": "viviendas",
                       "nota": "Por el año de construcción de su edificio.",
                       "partes": [{"k": t, "t": t[0].upper() + t[1:]} for t, _, _ in EPOCAS],
                       "v": {str(u): {t: pct(viv[u]["epocas"][i], viv[u]["con_anio"]) for i, (t, _, _) in enumerate(EPOCAS)} for u in U},
                       "n": {str(u): {t: viv[u]["epocas"][i] for i, (t, _, _) in enumerate(EPOCAS)} for u in U},
                       "total": {str(u): viv[u]["con_anio"] for u in U}}}
    return ind, comp


def nombre_zona(codigo, nombres):
    """The ministry's zone names as people say them: 'Algaba, La' → 'La Algaba'; grouped small towns; abroad."""
    if codigo == "externo":
        return "Fuera de España"
    if codigo.startswith("PT"):
        return "Portugal"
    t = nombres.get(codigo, codigo)
    t = t.replace(" agregacion de municipios", " y pueblos cercanos")
    m = re.match(r"^(.*), (El|La|Los|Las)( y pueblos cercanos)?$", t)
    if m:
        t = f"{m.group(2)} {m.group(1)}{m.group(3) or ''}"
    return t


def movilidad_de(carpeta, municipio):
    """Trips to and from the town (fuentes/movilidad.json, from tools/movilidad.py), per day: totals, hours, where
    people go to work or study and where those who come to work or study here come from, Sundays and long trips.
    The ministry's figures are estimates from mobile phones: totals are rounded to hundreds and the rest to tens."""
    fichero = carpeta / "fuentes" / "movilidad.json"
    if not fichero.exists():
        return None
    M = json.loads(fichero.read_text())
    Z, N = M["zona"], M["nombres"]

    def filas(grupo):
        for d in M["grupos"][grupo]:
            with gzip.open(carpeta / "fuentes" / M["dias"][d]["fichero"], "rt", encoding="utf-8") as f:
                for r in csv.DictReader(f, delimiter="|"):
                    r["v"] = float(r["viajes"])
                    yield r

    cien = lambda x: int(round(x, -2))
    diez = lambda x: int(round(x, -1))
    totales, horas, datos = {}, {}, {}
    for g, dias in M["grupos"].items():
        if not dias:
            continue
        R = list(filas(g))
        k = len(dias)
        datos[g] = (R, k)
        sal = sum(r["v"] for r in R if r["origen"] == Z != r["destino"]) / k
        ent = sum(r["v"] for r in R if r["destino"] == Z != r["origen"]) / k
        den = sum(r["v"] for r in R if r["origen"] == r["destino"] == Z) / k
        totales[g] = {"salen": cien(sal), "entran": cien(ent), "dentro": cien(den)}
        hs, he = [0.0] * 24, [0.0] * 24
        for r in R:
            h = int(r["periodo"])
            if r["origen"] == Z != r["destino"]:
                hs[h] += r["v"] / k
            if r["destino"] == Z != r["origen"]:
                he[h] += r["v"] / k
        horas[g] = {"salen": [diez(x) for x in hs], "entran": [diez(x) for x in he]}

    def ranking(grupo, cond, clave, cuantos=10):
        R, k = datos[grupo]
        c = {}
        for r in R:
            if cond(r):
                c[r[clave]] = c.get(r[clave], 0) + r["v"] / k
        total = sum(c.values())
        orden = sorted(c.items(), key=lambda x: -x[1])
        lista = [{"t": nombre_zona(z, N), "v": diez(v), "pct": round(100 * v / total, 1)} for z, v in orden[:cuantos]]
        otros = sum(v for _, v in orden[cuantos:])
        return {"total": diez(total), "lista": lista, "otros": diez(otros), "otros_pct": round(100 * otros / total, 1) if total else 0}

    casa_trabajo = lambda r: r["actividad_origen"] == "casa" and r["actividad_destino"] == "trabajo_estudio"
    trabajo_casa = lambda r: r["actividad_destino"] == "trabajo_estudio" and r["actividad_origen"] == "casa"
    # Within the town counts apart: it is neither going out nor coming in.
    dentro_trabajo = sum(r["v"] for r in datos["laborable"][0] if r["origen"] == r["destino"] == Z and casa_trabajo(r)) / datos["laborable"][1]
    dias = sorted({d for ds in M["grupos"].values() for d in ds})
    return {
        "pagina": M["pagina"], "fuente": M["fuente"], "grupos": M["grupos"], "dias": dias,
        "descargado": max(d["descargado"] for d in M["dias"].values()),
        "totales": totales, "horas": horas,
        "trabajo_fuera": ranking("laborable", lambda r: r["origen"] == Z != r["destino"] and casa_trabajo(r), "destino"),
        "trabajo_dentro": diez(dentro_trabajo),
        "trabajo_vienen": ranking("laborable", lambda r: r["destino"] == Z != r["origen"] and trabajo_casa(r), "origen"),
        "domingo": ranking("domingo", lambda r: r["origen"] == Z != r["destino"], "destino") if "domingo" in datos else None,
        "lejos": ranking("laborable", lambda r: r["origen"] == Z != r["destino"] and r["distancia"] == ">50", "destino", 8),
    }


def festivos_de(desde, hasta):
    """National holidays, Andalusia's day and Holy Week between two dates: they explain the odd days of the year."""
    nombres = {(1, 1): "Año Nuevo", (1, 6): "Reyes", (2, 28): "Día de Andalucía", (5, 1): "Primero de mayo",
               (8, 15): "La Asunción", (10, 12): "Fiesta Nacional", (11, 1): "Todos los Santos", (12, 6): "Día de la Constitución",
               (12, 8): "La Inmaculada", (12, 24): "Nochebuena", (12, 25): "Navidad", (12, 31): "Nochevieja"}
    out = {}
    d = date.fromisoformat(desde)
    while d <= date.fromisoformat(hasta):
        if (d.month, d.day) in nombres:
            out[d.isoformat()] = nombres[(d.month, d.day)]
        d += timedelta(1)
    for ano in range(date.fromisoformat(desde).year, date.fromisoformat(hasta).year + 1):
        p = pascua(ano)
        for dias, t in ((-7, "Domingo de Ramos"), (-3, "Jueves Santo"), (-2, "Viernes Santo"), (0, "Domingo de Resurrección")):
            x = (p + timedelta(dias)).isoformat()
            if desde <= x <= hasta:
                out[x] = t
    return out


def movilidad_anual_de(carpeta):
    """A year day by day (fuentes/movilidad-anual.json, from tools/movilidad_anual.py): each day against the usual
    day of the same weekday (the median of that weekday over the year), weekday averages by month, the oddest days."""
    fichero = carpeta / "fuentes" / "movilidad-anual.json"
    if not fichero.exists():
        return None
    A = json.loads(fichero.read_text())
    dias = sorted(A["dias"].items())
    if len(dias) + len(A.get("sin_publicar", [])) < 365:  # not the whole year yet
        return None
    por_dia = {}
    for d, t in dias:
        por_dia.setdefault(date.fromisoformat(d).weekday(), []).append(t["salen"])
    normal = {k: median(v) for k, v in por_dia.items()}
    festivos = festivos_de(A["desde"], A["hasta"])
    lista = []
    for d, t in dias:
        wd = date.fromisoformat(d).weekday()
        lista.append([d, int(round(t["salen"], -1)), int(round(t["entran"], -1)), int(round(t["dentro"], -1)),
                      int(round(t["trabajo_salen"], -1)), round(100 * (t["salen"] / normal[wd] - 1))])
    meses = {}
    for d, t in dias:
        x = date.fromisoformat(d)
        if x.weekday() in (1, 2, 3) and d not in festivos:
            meses.setdefault(d[:7], []).append(t)
    meses = [{"mes": m, "salen": int(round(sum(t["salen"] for t in ts) / len(ts), -1)),
              "trabajo": int(round(sum(t["trabajo_salen"] for t in ts) / len(ts), -1)), "n": len(ts)} for m, ts in sorted(meses.items())]
    return {"fuente": A["fuente"], "pagina": A["pagina"], "desde": A["desde"], "hasta": A["hasta"],
            "normal": {str(k): int(round(v, -1)) for k, v in sorted(normal.items())},
            "festivos": festivos, "dias": lista, "meses": meses, "sin_publicar": A.get("sin_publicar", []),
            "descargado": max(t["descargado"] for _, t in dias)}


# Parties: the colour each one uses (so the charts read at a glance) and a tidy short name. The rest are grey.
COLOR_PARTIDO = [  # (start of the official acronym, upper case; colour)
    ("PSOE", "#d81e2a"), ("PP", "#1f78c8"), ("P.P.", "#1f78c8"), ("VOX", "#5aaa1e"), ("CS", "#f07c1a"), ("C'S", "#f07c1a"),
    ("C´S", "#f07c1a"), ("PODEMOS", "#6d2f86"), ("UP", "#6d2f86"), ("ADELANTE", "#6d2f86"), ("SUMAR", "#e0457b"),
    ("CON ANDALUC", "#e0457b"), ("MÁS PAÍS", "#0fa38a"), ("IULV", "#a3233c"), ("IU", "#a3233c"), ("IMAGINES", "#0f8f8a"),
    ("PA", "#2e7d4f"), ("PACMA", "#b49a2c"), ("AGRUPACIÓN DE ELECTORES \"SE ACABÓ", "#6b5544"), ("UPYD", "#d13b8f"),
]
SIGLAS = {"P.P.": "PP", "C´s": "Cs", "C's": "Cs", "CS": "Cs", "AGRUPACIÓN DE ELECTORES \"SE ACABÓ LA FIESTA\"": "Se Acabó La Fiesta",
          "PODEMOS-IU-": "Podemos-IU", "PODEMOS-IU": "Podemos-IU", "PODEMOS-IU LV CA": "Podemos-IU", "IULV-CA, UP": "IULV-CA",
          "MÁS PAÍS-AN": "Más País", "SUMAR ANDALUCÍA": "Sumar", "CON ANDALUCÍA": "Con Andalucía", "ADELANTE": "Adelante",
          "IMAGINES": "Imagines", "PODEMOS": "Podemos", "SUMAR": "Sumar"}
NOMBRE_ELECCION = {"generales": "Generales", "municipales": "Municipales", "europeas": "Europeas"}
MESES_ES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def color_partido(siglas):
    t = siglas.upper()
    for ini, c in sorted(COLOR_PARTIDO, key=lambda x: -len(x[0])):  # the longest match first: PACMA before PA
        if t == ini or t.startswith(ini + "-") or t.startswith(ini + " ") or (len(ini) > 3 and t.startswith(ini)):
            return c
    return None


def elecciones_de(carpeta, numeros, unidas):
    """Results by section (fuentes/elecciones.json, from tools/elecciones.py): the mesas of each section added up.
    A section the INE created after the map's (unidas: new number → the map section it was cut from) counts inside its old one."""
    fichero = carpeta / "fuentes" / "elecciones.json"
    if not fichero.exists():
        return None
    E = json.loads(fichero.read_text())
    mismos_anos = {}
    for e in E["elecciones"]:
        mismos_anos.setdefault((e["tipo"], e["fecha"][:4]), []).append(e)
    lista = []
    for e in E["elecciones"]:
        ano, mes = e["fecha"][:4], int(e["fecha"][5:7])
        t = f"{NOMBRE_ELECCION[e['tipo']]} {ano}"
        if len(mismos_anos[(e["tipo"], ano)]) > 1:  # two generales in 2019
            t = f"{NOMBRE_ELECCION[e['tipo']]} {MESES_ES[mes - 1][:3]}. {ano}"
        por, juntas = {}, {}
        for me in e["mesas"]:
            n = str(int(me["seccion"]))
            if n in unidas:
                juntas[n] = str(unidas[n])
                n = str(unidas[n])
            if int(n) not in numeros:
                sys.exit(f"{e['codigo']}: la sección {me['seccion']} no está en el mapa; si salió de una que sí está, "
                         f"ponlo en «secciones_unidas» de instancia.json")
            for clave in (n, "gines"):
                x = por.setdefault(clave, {"censo": 0, "blanco": 0, "nulos": 0, "v": {}})
                x["censo"] += me["censo"]
                x["blanco"] += me["blanco"]
                x["nulos"] += me["nulos"]
                for k, v in me["votos"].items():
                    x["v"][k] = x["v"].get(k, 0) + v
        for x in por.values():
            cand = sum(x["v"].values())
            x["validos"] = cand + x["blanco"]
            x["votantes"] = x["validos"] + x["nulos"]
            x["part"] = round(100 * x["votantes"] / x["censo"], 1)
        G = por["gines"]
        orden = sorted(G["v"], key=lambda k: -G["v"][k])
        conc = e.get("concejales", {})
        grandes = [k for k in orden if 100 * G["v"][k] / G["validos"] >= 1 or k in conc]
        pequenos = [k for k in orden if k not in grandes]
        partidos = []
        for k in grandes:
            c = e["candidaturas"][k]
            sig = SIGLAS.get(c["siglas"], c["siglas"])
            color = color_partido(c["siglas"])
            if not color and 100 * G["v"][k] / G["validos"] >= 3:
                print(f"aviso: {t}: «{c['siglas']}» ({c['nombre']}) no tiene color propio (COLOR_PARTIDO); sale en gris")
            partidos.append({"k": k, "s": sig, "n": c["nombre"], "c": color or "#8b95a8"})
        if pequenos:
            partidos.append({"k": "otras", "s": "Otras", "n": ", ".join(SIGLAS.get(e["candidaturas"][k]["siglas"], e["candidaturas"][k]["siglas"]) for k in pequenos),
                             "c": "#aab1bd"})
        partidos.append({"k": "blanco", "s": "En blanco", "n": "Votos en blanco", "c": "#d9dde3"})
        secc = {}
        for clave, x in por.items():
            v = {pa["k"]: x["v"].get(pa["k"], 0) for pa in partidos if pa["k"] not in ("otras", "blanco")}
            v["otras"] = sum(x["v"].get(k, 0) for k in pequenos)
            v["blanco"] = x["blanco"]
            secc[clave] = {"censo": x["censo"], "votantes": x["votantes"], "part": x["part"], "nulos": x["nulos"], "validos": x["validos"],
                           "v": v, "p": {k: round(100 * n / x["validos"], 1) for k, n in v.items()}}
        lista.append({"id": e["codigo"], "tipo": e["tipo"], "t": t, "fecha": e["fecha"], "partidos": partidos, "secc": secc,
                      "mesas": len(e["mesas"]), "url": e["url"], **({"unidas": juntas} if juntas else {}), "sha256": e["sha256"], "avisos": e.get("avisos", []),
                      **({"escanos": e["escanos"], "concejales": conc} if e["tipo"] == "municipales" else {})})
    return {"fuente": E["fuente"], "pagina": E["pagina"], "lista": lista}


def nombres_de(carpeta, pir):
    """Names and surnames (fuentes/nombres.json, from tools/nombres.py), or None if the town has none."""
    fichero = carpeta / "fuentes" / "nombres.json"
    if not fichero.exists():
        return None
    N = json.loads(fichero.read_text())
    ieca, ine = N["ieca"], N["ine"]
    det_n, det_a = ieca["detalle"]["nombres"], ieca["detalle"]["apellidos"]

    def nombre(t, pm):
        d = det_n.get(t) or {}
        return {"t": legible(t), "pm": pm, "n": d.get("n"), "pm_prov": d.get("pm_prov"), "edad_prov": d.get("edad_media_prov")}

    def apellido(t, pm):
        d = det_a.get(t) or {}
        return {"t": legible(t), "pm": pm, "n": d.get("n"), "n_prov": d.get("n_prov"), "pm_prov": d.get("pm_prov")}

    # Each decade of birth, with the age groups of the census pyramid it falls in (ages at 1 January of the pyramid's year).
    ano = int(pir["ano"])
    inicios = [5 * i for i in range(len(pir["grupos"]))]  # 0, 5, … 85 (the last one is 85 and over)
    decadas = []
    for d in ine["decadas"]:
        joven, viejo = ano - d["hasta"] - 1, (ano - d["desde"] - 1 if d["desde"] else 200)
        grupos = [i for i, a in enumerate(inicios) if joven <= a <= viejo or (i == len(inicios) - 1 and viejo >= a)]
        if d["desde"] is None:
            etiqueta = f"Antes de {d['hasta'] + 1}"
        elif d["desde"] < 2000:
            etiqueta = f"Años {str(d['desde'])[2:]}"
        else:
            etiqueta = f"Años {d['desde']}"
        decadas.append({"k": str(d["desde"] or "antes"), "t": etiqueta, "desde": d["desde"], "hasta": d["hasta"], "grupos": grupos,
                        "h": [[legible(n), f, pm] for n, f, pm in d["h"]], "m": [[legible(n), f, pm] for n, f, pm in d["m"]]})
    provincia = ine["provincia"].split(" - ", 1)[1].title()
    bebes = None
    if N.get("bebes"):
        B = N["bebes"]
        anos = sorted(B["provincia"], key=int)
        ultimo, antes = anos[-1], anos[:-1]
        puesto = {a: {s: {n: i for i, (n, *_) in enumerate(B["provincia"][a][s], 1)} for s in ("m", "h")} for a in antes}
        bebes = {"ano": ultimo, "antes": antes, "pagina": B["pagina"], "descargado": B["descargado"],
                 "anos_municipio": [min(B["municipio"], key=int), max(B["municipio"], key=int)],
                 "provincia": {s: [{"t": legible(n), "n": f, "pct": pc, "antes": {a: puesto[a][s].get(n) for a in antes}}
                                   for n, f, pc in B["provincia"][ultimo][s]] for s in ("m", "h")},
                 "municipio": [{"ano": a, "sexo": s, "t": legible(n), "n": f, "pct": pc}
                               for a in sorted(B["municipio"], key=int) for s in ("m", "h") for n, f, pc in B["municipio"][a][s]]}
    return {
        "ieca": {"fecha": ieca["fecha"], "ano": ieca["fecha"][-4:], "pagina": ieca["pagina"], "descargado": ieca["descargado"]},
        "ine": {"fecha": ine["fecha"], "ano": ine["fecha"][-4:], "pagina": ine["pagina"], "url": ine["url"], "sha256": ine["sha256"],
                "descargado": ine["descargado"], "provincia": provincia},
        "nombres": {s: [nombre(t, pm) for t, pm in ieca["nombres"][s]] for s in ("m", "h")},
        "apellidos": {k: [apellido(t, pm) for t, pm in v] for k, v in ieca["apellidos"].items()},
        "decadas": decadas,
        "bebes": bebes,
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    manifiesto = {m["nombre"]: m for m in json.loads((carpeta / "fuentes" / "fuentes.json").read_text())}
    geo = json.loads((carpeta / "secciones.geojson").read_text())
    rasgos = sorted(((int(f["properties"]["seccion"][-3:]), f["geometry"]) for f in geo["features"]), key=lambda x: x[0])
    numeros = [n for n, _ in rasgos]
    secc = {"municipio": instancia["municipio_ine"], "numeros": numeros}
    U = numeros + [G]

    def tabla(nombre, sexo="Total"):
        return Tabla(carpeta, manifiesto[nombre], secc, sexo)

    renta, fuentes, gini, demo = tabla(T_RENTA), tabla(T_FUENTES), tabla(T_GINI), tabla(T_DEMO)
    relativos, fijos = tabla(T_RELATIVOS), tabla(T_FIJOS)
    estudios, actividad = tabla(T_ESTUDIOS), tabla(T_ACTIVIDAD)
    edad, edad_h, edad_m = tabla(T_EDAD), tabla(T_EDAD, "Hombres"), tabla(T_EDAD, "Mujeres")
    nacimiento, nacionalidad = tabla(T_NACIMIENTO), tabla(T_NACIONALIDAD)
    rama, ocupacion, situacion = tabla(T_RAMA), tabla(T_OCUPACION), tabla(T_SITUACION)

    ind, comp = {}, {}

    def indicador(clave, tema, titulo, unidad, t, valor, serie=False, nota="", corto=None, quien="personas"):
        """valor(u, periodo) → number or None, for every section and the town. When the table counts people
        (the census), valor.cuenta(u) gives how many the percentage is, and valor.de(u) out of how many."""
        d = {"tema": tema, "t": titulo, "corto": corto or titulo, "u": unidad, "ano": t.ano, "tabla": t.id, "nota": nota,
             "v": {str(u): redondo(valor(u, t.ano), 1 if unidad != "eur" else 0) for u in U}}
        if serie:
            d["serie"] = {str(u): {p: redondo(valor(u, p), 1 if unidad != "eur" else 0) for p in t.anos} for u in U}
        if hasattr(valor, "cuenta"):
            entero = lambda x: None if x is None else int(round(x))
            d["n"] = {str(u): entero(valor.cuenta(u)) for u in U}
            d["de"] = {str(u): entero(valor.de(u)) for u in U}
            d["quien"] = quien
        ind[clave] = d

    def reparto(clave, tema, titulo, t, partes, total, nota=""):
        """Shares (%) of each part over the total, per section and town. partes: [(key in table, label)]."""
        v = {}
        for u in U:
            tot = t.v(u, total)
            v[str(u)] = {k: (None if tot in (None, 0) or t.v(u, k) is None else round(100 * t.v(u, k) / tot, 1)) for k, _ in partes}
        comp[clave] = {"tema": tema, "t": titulo, "ano": t.ano, "tabla": t.id, "nota": nota,
                       "partes": [{"k": k, "t": e} for k, e in partes], "v": v}
        if total is not None:  # a census table: counts of people, not only shares
            comp[clave]["n"] = {str(u): {k: (None if t.v(u, k) is None else int(t.v(u, k))) for k, _ in partes} for u in U}
            comp[clave]["total"] = {str(u): (None if t.v(u, total) is None else int(t.v(u, total))) for u in U}

    def cuota(t, parte, total):
        f = lambda u, p: (None if not t.v(u, total, p) or t.v(u, parte, p) is None else 100 * t.v(u, parte, p) / t.v(u, total, p))
        f.cuenta = lambda u: t.v(u, parte)
        f.de = lambda u: t.v(u, total)
        return f

    # Renta (Atlas)
    indicador("renta_persona", "renta", "Renta neta media por persona", "eur", renta,
              lambda u, p: renta.v(u, "Renta neta media por persona", p), serie=True, corto="Renta por persona")
    indicador("renta_hogar", "renta", "Renta neta media por hogar", "eur", renta,
              lambda u, p: renta.v(u, "Renta neta media por hogar", p), serie=True, corto="Renta por hogar")
    indicador("mediana_uc", "renta", "Mediana de la renta por unidad de consumo", "eur", renta,
              lambda u, p: renta.v(u, "Mediana de la renta por unidad de consumo", p), serie=True, corto="Renta mediana por unidad de consumo",
              nota="La mitad de la gente vive en hogares con más renta por unidad de consumo, y la otra mitad con menos.")
    indicador("bajo60", "renta", "Por debajo del 60 % de la mediana española", "pct", relativos,
              lambda u, p: relativos.v(u, "Población con ingresos por unidad de consumo por debajo 60% de la mediana", p),
              corto="Bajo el 60 % de la mediana",
              nota="Parte de la población con ingresos por unidad de consumo por debajo del 60 % de la mediana de toda España.")
    indicador("sobre200", "renta", "Por encima del doble de la mediana española", "pct", relativos,
              lambda u, p: relativos.v(u, "Población con ingresos por unidad de consumo por encima 200% de la mediana", p),
              corto="Sobre el doble de la mediana",
              nota="Parte de la población con ingresos por unidad de consumo por encima del 200 % de la mediana de toda España.")
    indicador("bajo10000", "renta", "Con menos de 10.000 € por unidad de consumo", "pct", fijos,
              lambda u, p: fijos.v(u, "Población con ingresos por unidad de consumo por debajo de 10.000 Euros", p), serie=True,
              corto="Menos de 10.000 € por unidad de consumo",
              nota="Parte de la población. Un umbral fijo en euros, sin descontar la subida de los precios.")
    indicador("gini", "renta", "Desigualdad dentro de cada sección (índice de Gini)", "dec", gini,
              lambda u, p: gini.v(u, "Índice de Gini", p), serie=True, corto="Índice de Gini",
              nota="De 0 (todos con la misma renta) a 100 (uno solo con toda la renta).")
    reparto("fuentes", "renta", "De dónde vienen los ingresos", fuentes,
            [("Fuente de ingreso: salario", "Salarios"), ("Fuente de ingreso: pensiones", "Pensiones"),
             ("Fuente de ingreso: prestaciones por desempleo", "Prestaciones por desempleo"),
             ("Fuente de ingreso: otras prestaciones", "Otras prestaciones"), ("Fuente de ingreso: otros ingresos", "Otros ingresos")],
            None, nota="Parte de la renta bruta de cada sección que viene de cada fuente.")
    # The Atlas already gives these as % of gross income: keep its own figures.
    for u in U:
        comp["fuentes"]["v"][str(u)] = {k["k"]: redondo(fuentes.v(u, k["k"])) for k in comp["fuentes"]["partes"]}
    indicador("pensiones_renta", "renta", "Parte de la renta que son pensiones", "pct", fuentes,
              lambda u, p: fuentes.v(u, "Fuente de ingreso: pensiones", p), corto="Pensiones en la renta")

    # Trabajo (census)
    ACT = "Total"
    def activos(u, p=None):
        par, ocu = actividad.v(u, "Parado/a", p), actividad.v(u, "Ocupado/a", p)
        return None if par is None or ocu is None else par + ocu
    tasa_paro = lambda u, p: None if not activos(u, p) else 100 * actividad.v(u, "Parado/a", p) / activos(u, p)
    tasa_paro.cuenta, tasa_paro.de = (lambda u: actividad.v(u, "Parado/a")), activos
    indicador("paro", "trabajo", "Paro", "pct", actividad, tasa_paro, quien="en paro",
              serie=True, nota="Parados entre ocupados y parados de 16 y más años, según el censo (registros administrativos).")
    indicador("ocupados", "trabajo", "Con trabajo", "pct", actividad, cuota(actividad, "Ocupado/a", ACT), serie=True, quien="con trabajo",
              nota="Ocupados entre toda la población de 16 y más años.")
    indicador("pensionistas", "trabajo", "Con pensión de jubilación o incapacidad", "pct", actividad,
              cuota(actividad, "Perceptor/a pensión de incapacidad, jubilación, prejubilación", ACT), corto="Con pensión", quien="pensionistas",
              nota="Entre toda la población de 16 y más años.")
    indicador("cuenta_propia", "trabajo", "Trabajan por cuenta propia", "pct", situacion,
              cuota(situacion, "Trabajador por cuenta propia", "Total"), serie=True, corto="Por cuenta propia", quien="por cuenta propia",
              nota="Autónomos y otros trabajadores por cuenta propia, entre los ocupados.")
    indicador("directivos", "trabajo", "Directivos, profesionales y técnicos", "pct", ocupacion,
              cuota(ocupacion, "Directores/gerentes y profesionales/técnicos de nivel medio o alto", "Total"), corto="Directivos y profesionales",
              nota="Entre los ocupados.")
    reparto("actividad", "trabajo", "Qué hace la gente de 16 años o más", actividad,
            [("Ocupado/a", "Trabaja"), ("Parado/a", "En paro"), ("Perceptor/a pensión de incapacidad, jubilación, prejubilación", "Pensionista"),
             ("Estudiante", "Estudia"), ("Otra situación de inactividad", "Otra situación")], ACT)
    reparto("rama", "trabajo", "En qué sector trabajan", rama,
            [("Servicios", "Servicios"), ("Industria", "Industria"), ("Construcción", "Construcción"),
             ("Agricultura, ganadería y pesca", "Agricultura"), ("No consta", "No consta")], "Total CNAE", nota="Entre los ocupados.")
    reparto("ocupacion", "trabajo", "Qué tipo de trabajo", ocupacion,
            [("Directores/gerentes y profesionales/técnicos de nivel medio o alto", "Directivos, profesionales y técnicos"),
             ("Trabajadores cualificados y oficiales/operarios de nivel bajo", "Cualificados y oficios"),
             ("Ocupaciones elementales", "Ocupaciones elementales"), ("No consta", "No consta")], "Total", nota="Entre los ocupados.")

    # Estudios (census)
    indicador("superior", "estudios", "Con estudios superiores", "pct", estudios, cuota(estudios, "Educación superior", "Total"), serie=True,
              nota="Universidad o FP de grado superior, entre la población de 15 y más años.")
    indicador("primaria", "estudios", "Con primaria o menos", "pct", estudios, cuota(estudios, "Educación primaria e inferior", "Total"),
              serie=True, nota="Entre la población de 15 y más años.")
    reparto("estudios", "estudios", "Hasta dónde llegaron en los estudios", estudios,
            [("Educación superior", "Superiores"),
             ("Segunda etapa de Educación Secundaria y Educación Postsecundaria no Superior", "Bachillerato o FP de grado medio"),
             ("Primera etapa de Educación Secundaria y similar", "ESO o similar"),
             ("Educación primaria e inferior", "Primaria o menos")], "Total", nota="Población de 15 y más años.")

    # Edad y hogares (Atlas demographics, census ages)
    indicador("poblacion", "edad", "Habitantes", "num", edad, lambda u, p: edad.v(u, "Todas las edades", p), serie=True)
    indicador("edad_media", "edad", "Edad media", "anos", demo, lambda u, p: demo.v(u, "Edad media de la población", p), serie=True)
    indicador("menores", "edad", "Menores de 18 años", "pct", demo, lambda u, p: demo.v(u, "Porcentaje de población menor de 18 años", p),
              serie=True, corto="Menores de 18")
    indicador("mayores", "edad", "Con 65 años o más", "pct", demo, lambda u, p: demo.v(u, "Porcentaje de población de 65 y más años", p),
              serie=True, corto="65 años o más")
    indicador("tam_hogar", "edad", "Personas por hogar", "dec", demo, lambda u, p: demo.v(u, "Tamaño medio del hogar", p), serie=True)
    indicador("solos", "edad", "Hogares de una sola persona", "pct", demo, lambda u, p: demo.v(u, "Porcentaje de hogares unipersonales", p),
              serie=True, corto="Hogares de una persona", nota="Entre todos los hogares.")

    # Origen (census)
    NAC_TOTAL = "Total"
    reparto("nacimiento", "origen", "Dónde nacieron", nacimiento,
            [("Mismo municipio al de residencia", f"En {instancia['nombre']}"),
             ("Distinto municipio de la misma provincia", f"En otro pueblo de la provincia"),
             ("Distinta provincia de la misma comunidad", "En otra provincia andaluza" if instancia["municipio_ine"][:2] in
              ("04", "11", "14", "18", "21", "23", "29", "41") else "En otra provincia de la comunidad"),
             ("Distinta comunidad", "En otra comunidad"),
             ("Nacido en el extranjero o en antiguos territorios españoles", "En el extranjero")], NAC_TOTAL)
    indicador("nacidos_aqui", "origen", f"Nacidos en {instancia['nombre']}", "pct", nacimiento,
              cuota(nacimiento, "Mismo municipio al de residencia", NAC_TOTAL), serie=True, nota="Entre toda la población.")
    indicador("nacidos_fuera", "origen", "Nacidos en el extranjero", "pct", nacimiento,
              cuota(nacimiento, "Nacido en el extranjero o en antiguos territorios españoles", NAC_TOTAL), serie=True,
              nota="Entre toda la población; muchos tienen nacionalidad española.")
    indicador("extranjeros", "origen", "Con nacionalidad extranjera", "pct", nacionalidad,
              cuota(nacionalidad, "Extranjera", "Total"), serie=True, corto="Nacionalidad extranjera")

    # Age pyramid: 5-year groups, 85 and over together; % of each unit's population, by sex.
    GRUPOS = [f"De {a} a {a + 4} años" for a in range(0, 85, 5)]
    MAYORES = [f"De {a} a {a + 4} años" for a in range(85, 100, 5)] + ["100 y más años"]
    etiquetas = [f"{a}–{a + 4}" for a in range(0, 85, 5)] + ["85+"]
    pir = {"ano": edad.ano, "tabla": edad.id, "grupos": etiquetas, "v": {}}
    for u in U:
        tot = edad.v(u, "Todas las edades")
        fila = {}
        for nombre, t in (("h", edad_h), ("m", edad_m)):
            vals = [t.v(u, g) for g in GRUPOS] + [sum(t.v(u, g) or 0 for g in MAYORES)]
            fila[nombre] = [None if (v is None or not tot) else round(100 * v / tot, 2) for v in vals]
            fila["n" + nombre] = [None if v is None else int(v) for v in vals]
        pir["v"][str(u)] = fila

    # Places, outlines
    lugares = lugares_por_seccion(instancia["lugares"], rasgos) if instancia.get("lugares") else {}
    barrios = {}
    if (carpeta / "barrios.json").exists():
        barrios = json.loads((carpeta / "barrios.json").read_text())["secciones"]
    codigos = {int(f["properties"]["seccion"][-3:]): f["properties"]["seccion"] for f in geo["features"]}
    secciones = []
    for n, g in rasgos:
        anillo = g["coordinates"][0] if g["type"] == "Polygon" else max((p[0] for p in g["coordinates"]), key=len)
        aqui = lugares.get(n, [])
        secciones.append({"n": n, "id": codigos[n], "nombre": instancia.get("nombres", {}).get(str(n)),
            "barrios": barrios.get(str(n), []),
            "geom": [[round(a, 5), round(b, 5)] for a, b in anillo],
            "lugares": [p["nombre"] for p in aqui[:5]], "num_lugares": len(aqui),
            "calles": sorted({p["nombre"] for p in aqui}, key=lambda s: s.lower())})

    # Homes and streets, from the Callejero (only where the instance names one)
    if instancia.get("callejero"):
        ind_c, comp_c = casas_y_calles(instancia["callejero"], rasgos, lugares, numeros)
        ind.update(ind_c)
        comp.update(comp_c)

    # A part that is zero or missing everywhere (such as "No consta" in some tables) says nothing.
    for c in comp.values():
        c["partes"] = [p for p in c["partes"] if any(c["v"][str(u)].get(p["k"]) for u in U)]

    # Sections redrawn after the map's year: the first later period of the age table whose sections differ.
    cambio = None
    for p in sorted(p for s in edad.valores[G].values() for p in s if p > edad.ano):
        unidades = edad._unidades(p)
        if unidades != set(numeros):
            cambio = {"ano": p, "nuevas": {str(n): edad.v(n, "Todas las edades", p) for n in sorted(unidades - set(numeros))},
                      "quitadas": sorted(set(numeros) - unidades), "tabla": edad.id}
            break

    fuentes_lista = sorted(manifiesto.values(), key=lambda m: m["tabla"])
    tablas_usadas = {t.id: {"ano": t.ano, "anos": t.anos} for t in
                     (renta, fuentes, gini, demo, relativos, fijos, estudios, actividad, edad, nacimiento, nacionalidad, rama, ocupacion, situacion)}
    datos = {
        "municipio": instancia["nombre"], "web": instancia.get("web", ""), "seccionado": geo.get("fuente", ""),
        "secciones": secciones, "ind": ind, "comp": comp, "pir": pir, "cambio_secciones": cambio,
        "nombres": nombres_de(carpeta, pir),
        "elecciones": elecciones_de(carpeta, {s_["n"] for s_ in secciones},
                                    {k: v for k, v in instancia.get("secciones_unidas", {}).items()}),
        "movilidad": movilidad_de(carpeta, instancia["nombre"]),
        "movilidad_anual": movilidad_anual_de(carpeta),
        "fuentes": [{**m, **tablas_usadas.get(m["tabla"], {})} for m in fuentes_lista],
    }
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":"))
    publico = RAIZ / "public"
    (publico / "datos.json").write_text(texto + "\n")
    version = hashlib.sha256((texto + "".join((publico / f).read_text() for f in ("gente.js", "gente.css", "shell.css"))).encode()).hexdigest()[:10]
    escritas = paginas.escribir(publico, datos, version)
    print(f"{len(secciones)} secciones · {len(ind)} indicadores · {len(comp)} repartos · {len(escritas)} páginas")


if __name__ == "__main__":
    main()
