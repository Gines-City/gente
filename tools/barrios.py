"""Which named neighbourhoods and estates of OpenStreetMap fall in each census section.

    python3 -I tools/barrios.py gines

Asks Overpass for place=neighbourhood/suburb/quarter/locality and named residential areas inside the
municipality (by its INE code, ine:municipio), puts each in the section that holds its centre, and
writes instancias/<slug>/barrios.json. The names of the sections themselves are chosen by hand in
instancia.json ("nombres"), from these: this file is what they are checked against.
Data © OpenStreetMap contributors, ODbL.
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
SERVIDORES = [  # the same mirrors as the Callejero: from GitHub's machines some of them are unreachable
    "https://overpass-api.de/api/interpreter",
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
]
CONSULTA = """[out:json][timeout:90];
area["ine:municipio"="{ine}"]->.a;
(
  nwr(area.a)["place"~"^(neighbourhood|suburb|quarter|locality|hamlet)$"]["name"];
  nwr(area.a)["landuse"="residential"]["name"];
);
out center tags;"""


def pedir(consulta):
    datos = urllib.parse.urlencode({"data": consulta}).encode()
    for intento in range(6):
        for url in SERVIDORES:
            try:
                req = urllib.request.Request(url, data=datos, headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=150) as r:
                    return json.load(r)
            except (OSError, ValueError) as e:
                print(f"  {url}: {e}", file=sys.stderr)
        time.sleep(15 * (intento + 1))
    sys.exit("Overpass no responde")


def dentro(p, anillo):
    x, y = p
    res = False
    for i in range(len(anillo)):
        x1, y1 = anillo[i]
        x2, y2 = anillo[i - 1]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            res = not res
    return res


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    geo = json.loads((carpeta / "secciones.geojson").read_text())
    elementos = pedir(CONSULTA.format(ine=instancia["municipio_ine"]))["elements"]
    por = {}
    for e in elementos:
        c = e.get("center") or {"lat": e.get("lat"), "lon": e.get("lon")}
        p = (c["lon"], c["lat"])
        for f in geo["features"]:
            g = f["geometry"]
            poligonos = [g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]
            if any(dentro(p, pol[0]) and not any(dentro(p, h) for h in pol[1:]) for pol in poligonos):
                por.setdefault(str(int(f["properties"]["seccion"][-3:])), set()).add(e["tags"]["name"])
                break
    salida = {"fuente": "© colaboradores de OpenStreetMap (ODbL), vía Overpass",
              "secciones": {n: sorted(v, key=str.lower) for n, v in sorted(por.items(), key=lambda x: int(x[0]))}}
    (carpeta / "barrios.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1) + "\n")
    for n, v in salida["secciones"].items():
        print(n, ", ".join(v))


if __name__ == "__main__":
    main()
