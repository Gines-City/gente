"""Download the INE tables about a town's people, cut down to its own rows.

    python3 -I tools/descargar.py gines            find the tables (first run) and download them
    python3 -I tools/descargar.py gines --buscar   look the tables up again, ignoring the saved ids

Every source here is national: the same tables exist for every municipality in Spain, one table per
province. The town is described in instancias/<slug>/instancia.json (its INE code is enough); the
first run finds which table covers its province and saves the ids there, so later runs skip that.

For each table the full province CSV is read as it downloads, and only the town's rows are kept,
in instancias/<slug>/fuentes/ine-<id>.csv. fuentes.json records the URL, the date and the SHA-256
of the whole download, so anyone can check a copy against the INE.
"""

import csv
import hashlib
import io
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
TEMPUS = "https://servicios.ine.es/wstempus/js/ES"
CSV = "https://www.ine.es/jaxiT3/files/t/es/csv_bdsc/{id}.csv"

# Statistical operations and the tables used from each. Every name has one table per province.
OPERACIONES = {
    # Atlas de Distribución de Renta de los Hogares: 2015 onwards, down to census section.
    "ADRH": [
        "Indicadores de renta media y mediana",
        "Distribución por fuente de ingresos",
        "Índice de Gini y Distribución de la renta P80/P20",
        "Indicadores demográficos",
        "Porcentaje de población con ingresos por unidad de consumo por debajo/encima de determinados umbrales relativos por sexo",
    ],
    # Censo anual de población: 2021 onwards, down to census section. Also per section, not used
    # yet: age (grupos quinquenales), birthplace, nationality, sector, occupation (see PLAN.md).
    "463": [
        "Población de 15 y más años por sexo y nivel de estudios (agrupado)",
        "Población de 16 y más años por sexo y relación con la actividad (agrupado)",
    ],
}

GEO = {"Provincias", "Municipios", "Distritos", "Secciones"}


def leer_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def provincia_de(tabla_id):
    """The province a table covers, from the INE code of its first series (two digits)."""
    series = leer_json(f"{TEMPUS}/SERIES_TABLA/{tabla_id}?page=1&tip=M&det=1")
    if not isinstance(series, list) or not series:  # an error object, or a table with no series
        return None
    for meta in series[0].get("MetaData", []):
        codigo = meta.get("Codigo") or ""
        if codigo[:2].isdigit():
            return codigo[:2]
    return None


def buscar_tablas(provincia):
    """{table name: id} for this province, looking at every province's table of each name."""
    encontradas = {}
    for operacion, nombres in OPERACIONES.items():
        tablas = leer_json(f"{TEMPUS}/TABLAS_OPERACION/{operacion}")
        pista = None  # where the province's table was in the previous list: usually close by
        for nombre in nombres:
            ids = [t["Id"] for t in tablas if t["Nombre"].strip() == nombre]
            if not ids:
                sys.exit(f"El INE ya no tiene la tabla «{nombre}» ({operacion}): revisa OPERACIONES")
            orden = sorted(range(len(ids)), key=lambda i: abs(i - pista) if pista is not None else i)
            with ThreadPoolExecutor(4) as pool:
                for lote in (orden[j:j + 4] for j in range(0, len(orden), 4)):  # stop at the first match
                    hallada = [i for i, prov in zip(lote, pool.map(lambda i: provincia_de(ids[i]), lote)) if prov == provincia]
                    if hallada:
                        encontradas[nombre], pista = ids[hallada[0]], hallada[0]
                        break
            if nombre not in encontradas:
                sys.exit(f"No encuentro la tabla «{nombre}» de la provincia {provincia}")
            print(f"  {encontradas[nombre]}  {nombre}")
    return encontradas


def descargar(tabla_id, municipio):
    """Read a province CSV and keep the header and the rows of one municipality."""
    req = urllib.request.Request(CSV.format(id=tabla_id), headers={"User-Agent": UA})
    sha = hashlib.sha256()
    filas, cabecera = [], None
    with urllib.request.urlopen(req, timeout=600) as r:
        texto = io.TextIOWrapper(_Hash(r, sha), encoding="utf-8-sig", newline="")
        for fila in csv.reader(texto, delimiter=";"):
            if cabecera is None:
                cabecera = fila
                geo = [i for i, c in enumerate(fila) if c in GEO]
                continue
            if any(fila[i].startswith(municipio) for i in geo):
                filas.append(fila)
    if not filas:
        sys.exit(f"La tabla {tabla_id} no tiene filas del municipio {municipio}")
    return cabecera, filas, sha.hexdigest()


class _Hash(io.RawIOBase):
    """Pass a response through while hashing every byte read."""

    def __init__(self, raw, sha):
        self.raw, self.sha = raw, sha

    def readable(self):
        return True

    def readinto(self, b):
        n = self.raw.readinto(b)
        if n:
            self.sha.update(memoryview(b)[:n])
        return n


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 1:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / args[0]
    ruta = carpeta / "instancia.json"
    instancia = json.loads(ruta.read_text())
    municipio = instancia["municipio_ine"]
    provincia = municipio[:2]

    if "--buscar" in sys.argv or not instancia.get("tablas_ine"):
        print(f"Buscando las tablas de la provincia {provincia}…")
        instancia["tablas_ine"] = buscar_tablas(provincia)
        ruta.write_text(json.dumps(instancia, ensure_ascii=False, indent=2) + "\n")

    fuentes_dir = carpeta / "fuentes"
    fuentes_dir.mkdir(exist_ok=True)
    manifiesto = []
    for nombre, tabla_id in instancia["tablas_ine"].items():
        cabecera, filas, sha = descargar(tabla_id, municipio)
        destino = fuentes_dir / f"ine-{tabla_id}.csv"
        with destino.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, delimiter=";", lineterminator="\n")
            w.writerow(cabecera)
            w.writerows(filas)
        manifiesto.append({
            "tabla": tabla_id,
            "nombre": nombre,
            "url": CSV.format(id=tabla_id),
            "pagina": f"https://www.ine.es/jaxiT3/Tabla.htm?t={tabla_id}",
            "descargado": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            "sha256_provincia": sha,
            "filas": len(filas),
            "fichero": destino.name,
        })
        print(f"  {tabla_id}  {len(filas):>6} filas  {nombre}")
    (fuentes_dir / "fuentes.json").write_text(json.dumps(manifiesto, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
