"""A whole year of trips to and from a town, day by day (Ministerio de Transportes, big data).

    python3 -I tools/movilidad_anual.py gines

Since July 2025 the ministry publishes only sample weeks; before that, under the earlier method (from January
2022 to 30 June 2025), it published every day. The last twelve months of that method, 1 July 2024 to 30 June
2025, give a year in which every day can be compared with every other: the summer, Christmas, Holy Week, the
fairs. They cannot be compared with the newer weeks of tools/movilidad.py (another method).

Each daily file (about 150 MB) is read as it downloads; of the trips that start or end in the town only the
day's totals are kept, in instancias/<slug>/fuentes/movilidad-anual.json, with the SHA-256 of each whole file.
Those days do not change: a day already there is not downloaded again, so the first run is long (about 54 GB)
and the rest take a second.
"""

import json
import sys
import zlib
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import hashlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
from movilidad import BASE, DIARIOS, PAGINA, abrir, listar  # noqa: E402

RAIZ = Path(__file__).resolve().parent.parent
DESDE, HASTA = date(2024, 7, 1), date(2025, 6, 30)


def clave_de(d):
    return f"{DIARIOS}{d:%Y-%m}/{d:%Y%m%d}_Viajes_municipios.csv.gz"


def totales(d, zona):
    """totales_de with retries: a dropped connection starts the day again (and its errors travel back as text)."""
    import time
    for intento in range(4):
        try:
            return totales_de(d, zona)
        except Exception as e:  # noqa: BLE001 — network errors of every kind; the last one is reported
            error = f"{d}: {type(e).__name__}: {e}"
            time.sleep(30 * (intento + 1))
    raise RuntimeError(error)


def totales_de(d, zona):
    """One day's totals for the zone: trips leaving, arriving and within; and from home to work or study."""
    z = zona.encode()
    h = hashlib.sha256()
    descomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
    t = {"salen": 0.0, "entran": 0.0, "dentro": 0.0, "trabajo_salen": 0.0, "trabajo_entran": 0.0, "trabajo_dentro": 0.0}

    def fila(l):
        c = l.split(b"|")
        if len(c) < 15 or (c[2] != z and c[3] != z):
            return
        v = float(c[13])
        trabajo = c[5] == b"casa" and c[6] == b"trabajo_estudio"
        if c[2] == z and c[3] == z:
            t["dentro"] += v
            t["trabajo_dentro"] += v * trabajo
        elif c[2] == z:
            t["salen"] += v
            t["trabajo_salen"] += v * trabajo
        else:
            t["entran"] += v
            t["trabajo_entran"] += v * trabajo

    resto = b""
    with abrir(BASE + clave_de(d), timeout=600) as r:
        while trozo := r.read(1 << 20):
            h.update(trozo)
            lineas = (resto + descomp.decompress(trozo)).split(b"\n")
            resto = lineas.pop()
            for l in lineas:
                fila(l)
    for l in (resto + descomp.flush()).split(b"\n"):
        if l:
            fila(l)
    return d.isoformat(), {k: round(v) for k, v in t.items()}, h.hexdigest()


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    zona = instancia.get("zona_movilidad", instancia["municipio_ine"])
    salida = carpeta / "fuentes" / "movilidad-anual.json"
    previo = json.loads(salida.read_text()) if salida.exists() else {}
    dias = previo.get("dias", {}) if previo.get("zona") == zona else {}

    todos = [DESDE + timedelta(i) for i in range((HASTA - DESDE).days + 1)]
    faltan = [d for d in todos if d.isoformat() not in dias]
    sin_publicar = previo.get("sin_publicar", [])
    if faltan:  # the ministry left a few days out (9, 10 and 26 November 2024…): they are noted, not waited for
        publicados = {c.rsplit("/", 1)[1][:8] for c in listar(DIARIOS) if c.endswith("_Viajes_municipios.csv.gz")}
        sin_publicar = [d.isoformat() for d in todos if f"{d:%Y%m%d}" not in publicados]
        faltan = [d for d in faltan if d.isoformat() not in sin_publicar]
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def guardar():
        datos = {"fuente": "Ministerio de Transportes y Movilidad Sostenible, estudio de movilidad con big data (estudios básicos, por "
                           "municipios), método de enero de 2022 a junio de 2025",
                 "pagina": PAGINA, "url": BASE + DIARIOS, "zona": zona, "desde": DESDE.isoformat(), "hasta": HASTA.isoformat(),
                 "sin_publicar": sin_publicar, "dias": dict(sorted(dias.items()))}
        salida.write_text(json.dumps(datos, ensure_ascii=False, indent=0) + "\n")

    with ProcessPoolExecutor(3) as pool:
        trabajos = [pool.submit(totales, d, zona) for d in faltan]
        for i, f in enumerate(as_completed(trabajos), 1):
            dia, t, sha = f.result()
            dias[dia] = {**t, "sha256": sha, "descargado": hoy}
            print(f"{i}/{len(faltan)} {dia}: salen {t['salen']}", flush=True)
            if i % 10 == 0:
                guardar()  # a long run that stops keeps what it has
    guardar()
    print(f"{len(dias)} días → {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
