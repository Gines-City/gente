"""Outline of every census section of the town, from the INE's section map.

    python3 -m venv .venv && .venv/bin/pip install -r tools/requirements.txt
    .venv/bin/python -I tools/secciones.py gines

Downloads the national map of census sections (about 60 MB, ETRS89 UTM 30N), keeps the town's
sections and writes them in longitude/latitude to instancias/<slug>/secciones.geojson. The year
of the map is SECCIONADO below: sections are redrawn now and then, so it should match the data.
"""

import io
import json
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import shapefile  # pyshp
from pyproj import Transformer

RAIZ = Path(__file__).resolve().parent.parent
SECCIONADO = 2025
URL = f"https://www.ine.es/prodyser/cartografia/seccionado_{SECCIONADO}.zip"
UA = "gente/0.1 (+https://gentede.gines.city)"


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    municipio = json.loads((carpeta / "instancia.json").read_text())["municipio_ine"]

    req = urllib.request.Request(URL, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=600) as r:
        zipf = zipfile.ZipFile(io.BytesIO(r.read()))
    with tempfile.TemporaryDirectory() as tmp:
        zipf.extractall(tmp)
        shp = next(Path(tmp).rglob("SECC_CE_*.shp"))
        cpg = shp.with_suffix(".cpg")  # cp1252 up to 2025, UTF-8 from 2026: the .cpg says which
        codif = cpg.read_text().strip().lower().replace("utf_8", "utf-8") if cpg.exists() else "cp1252"
        lector = shapefile.Reader(str(shp), encoding=codif)
        utm = Transformer.from_crs(25830, 4326, always_xy=True)

        def anillo(puntos):
            return [[round(c, 6) for c in utm.transform(x, y)] for x, y in puntos]

        rasgos = []
        for forma in lector.iterShapeRecords():
            datos = forma.record.as_dict()
            if str(datos["CUMUN"]) != municipio:
                continue
            g = forma.shape.__geo_interface__
            if g["type"] == "Polygon":
                coords = [anillo(a) for a in g["coordinates"]]
            else:
                coords = [[anillo(a) for a in p] for p in g["coordinates"]]
            rasgos.append({
                "type": "Feature",
                "properties": {"seccion": datos["CUSEC"], "distrito": datos["CUDIS"]},
                "geometry": {"type": g["type"], "coordinates": coords},
            })
    if not rasgos:
        sys.exit(f"El seccionado {SECCIONADO} no tiene secciones del municipio {municipio}")
    rasgos.sort(key=lambda f: f["properties"]["seccion"])
    salida = {"type": "FeatureCollection", "fuente": URL, "features": rasgos}
    (carpeta / "secciones.geojson").write_text(json.dumps(salida, ensure_ascii=False) + "\n")
    print(f"{len(rasgos)} secciones en {carpeta / 'secciones.geojson'}")


if __name__ == "__main__":
    main()
