"""Download the trips to and from a town: the Ministerio de Transportes mobility study (big data from mobile phones).

    python3 -I tools/movilidad.py gines

The ministry publishes, day by day, every trip between two zones of Spain, hour by hour, with its distance, what the
traveller does at each end (home, work or study, other places) and their age band, sex and income band. A
municipality of a few thousand people or more is a zone of its own (Gines is "41047"); smaller ones are grouped.

Only days of the current method are used (1 July 2025 on: the ministry warns of a break in the series there). From
the newest ordinary week it publishes in full (not July, August, December, Holy Week or a week with a holiday), Tuesday to Thursday make the working day (the usual choice in mobility
studies: no Monday or Friday effects, no holiday bridges), and its Saturday and Sunday are kept apart. The working
days of the newest August, if any, give the summer. Each daily file (about 100 MB) is read as it downloads and only
the rows that start or end in the town are kept, in instancias/<slug>/fuentes/movilidad/<date>.csv.gz, with the
SHA-256 of the whole file in movilidad.json. The zone names come from the ministry's own list.
"""

import csv
import gzip
import hashlib
import io
import json
import re
import sys
import time
import urllib.error
import urllib.request
import zlib
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
BASE = "https://movilidad-opendata.mitma.es/"
DIARIOS = "estudios_basicos/por-municipios/viajes/ficheros-diarios/"
PAGINA = "https://www.transportes.gob.es/ministerio/proyectos-singulares/estudios-de-movilidad-con-big-data/opendata-movilidad"
DESDE = date(2025, 7, 1)  # the current method (see LEEME_CambioMetodología… in the bucket)
# National holidays that fall on a weekday: a day like that is not a working day.
FESTIVOS = {(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)}


def abrir(url, timeout=120):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for intento in range(4):
        try:
            return urllib.request.urlopen(req, timeout=timeout)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as e:
            if intento == 3 or (isinstance(e, urllib.error.HTTPError) and e.code < 500):
                raise
            time.sleep(5 * (intento + 1))


def listar(prefijo):
    """Every key under a prefix of the bucket (S3 listing, 1000 at a time)."""
    claves, marca = [], ""
    while True:
        with abrir(f"{BASE}?prefix={prefijo}&marker={marca}") as r:
            xml = r.read().decode()
        nuevas = re.findall(r"<Key>([^<]+)</Key>", xml)
        claves += nuevas
        if "<IsTruncated>true</IsTruncated>" not in xml or not nuevas:
            return claves
        marca = nuevas[-1]


def dias_publicados():
    dias = {}
    for clave in listar(DIARIOS):
        m = re.search(r"/(\d{8})_Viajes_municipios\.csv\.gz$", clave)
        if m:
            d = datetime.strptime(m.group(1), "%Y%m%d").date()
            if d >= DESDE:
                dias[d] = clave
    return dias


def pascua(ano):
    """Easter Sunday (anonymous Gregorian algorithm): Holy Week is not an ordinary week."""
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    return date(ano, mes, (h + l - 7 * m + 114) % 31 + 1)


def corriente(lunes):
    """An ordinary week: not in July, August or December, no national holiday in it, not Holy Week."""
    semana = [lunes + timedelta(i) for i in range(7)]
    p = pascua(lunes.year)
    return (all(d.month not in (7, 8, 12) for d in semana) and not any((d.month, d.day) in FESTIVOS for d in semana)
            and not any(p - timedelta(7) <= d <= p + timedelta(1) for d in semana))


def elegir(dias):
    """The newest ordinary full week (Monday to Sunday), and the working days of the newest August."""
    lunes = sorted(d for d in dias if d.weekday() == 0 and all(d + timedelta(i) in dias for i in range(7)))
    if not lunes:
        sys.exit("El ministerio no tiene ninguna semana completa con el método actual")
    l = ([x for x in lunes if corriente(x)] or lunes)[-1]
    laborables = [l + timedelta(i) for i in (1, 2, 3) if (l + timedelta(i)).month * 100 + (l + timedelta(i)).day not in
                  {m * 100 + d for m, d in FESTIVOS}]
    agostos = [d for d in dias if d.month == 8]
    verano = []
    if agostos:
        ano = max(d.year for d in agostos)
        verano = sorted(d for d in agostos if d.year == ano and d.weekday() < 5 and (d.month, d.day) not in FESTIVOS)
    return {"laborable": laborables, "sabado": [l + timedelta(5)], "domingo": [l + timedelta(6)], "verano": verano}


def filtrar(clave, zona, destino):
    """Stream one daily file and keep only the rows that start or end in the zone."""
    h = hashlib.sha256()
    descomp = zlib.decompressobj(16 + zlib.MAX_WBITS)
    resto, filas, cab = b"", [], None
    with abrir(BASE + clave, timeout=300) as r:
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            h.update(trozo)
            datos = resto + descomp.decompress(trozo)
            lineas = datos.split(b"\n")
            resto = lineas.pop()
            for l in lineas:
                if cab is None:
                    cab = l
                    continue
                c = l.split(b"|", 4)
                if c[2] == zona or c[3] == zona:
                    filas.append(l)
    datos = resto + descomp.flush()
    for l in datos.split(b"\n"):
        if l:
            c = l.split(b"|", 4)
            if c[2] == zona or c[3] == zona:
                filas.append(l)
    with gzip.GzipFile(destino, "wb", mtime=0) as f:  # no date inside: the same rows give the same file
        f.write(cab + b"\n" + b"\n".join(filas) + b"\n")
    return h.hexdigest(), len(filas)


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    zona = instancia.get("zona_movilidad", instancia["municipio_ine"])
    salida = carpeta / "fuentes" / "movilidad"
    salida.mkdir(parents=True, exist_ok=True)
    manifiesto_f = carpeta / "fuentes" / "movilidad.json"
    previo = json.loads(manifiesto_f.read_text()) if manifiesto_f.exists() else {"dias": {}}

    print("Ministerio de Transportes: días publicados…", flush=True)
    dias = dias_publicados()
    grupos = elegir(dias)
    todos = sorted({d for ds in grupos.values() for d in ds})
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    manifiesto = {"fuente": "Ministerio de Transportes y Movilidad Sostenible, estudio de movilidad con big data (estudios básicos, por municipios)",
                  "pagina": PAGINA, "zona": zona, "grupos": {k: [d.isoformat() for d in v] for k, v in grupos.items()}, "dias": {}}
    for d in todos:
        clave = dias[d]
        fichero = salida / f"{d.isoformat()}.csv.gz"
        viejo = previo["dias"].get(d.isoformat())
        if viejo and fichero.exists():
            manifiesto["dias"][d.isoformat()] = viejo
            continue
        print(f"{d}: descargando y filtrando…", flush=True)
        sha, n = filtrar(clave, zona.encode(), fichero)
        manifiesto["dias"][d.isoformat()] = {"url": BASE + clave, "sha256": sha, "filas": n, "descargado": hoy, "fichero": f"movilidad/{fichero.name}"}
    for f in salida.glob("*.csv.gz"):
        if f.name.removesuffix(".csv.gz") not in manifiesto["dias"]:
            f.unlink()

    # Zone names (the ministry's list): only those that appear.
    usadas = set()
    for d in manifiesto["dias"].values():
        with gzip.open(carpeta / "fuentes" / d["fichero"], "rt", encoding="utf-8") as f:
            for fila in csv.DictReader(f, delimiter="|"):
                usadas.update((fila["origen"], fila["destino"]))
    with abrir(BASE + "zonificacion/zonificacion_municipios/nombres_municipios.csv") as r:
        texto = r.read().decode("utf-8")
    nombres = {}
    for fila in list(csv.reader(io.StringIO(texto), delimiter="|"))[1:]:
        if len(fila) >= 3 and fila[1] in usadas:
            nombres[fila[1]] = fila[2]
    manifiesto["nombres"] = dict(sorted(nombres.items()))
    manifiesto_f.write_text(json.dumps(manifiesto, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(manifiesto['dias'])} días ({', '.join(f'{k}: {len(v)}' for k, v in grupos.items())}) → instancias/{sys.argv[1]}/fuentes/movilidad/")


if __name__ == "__main__":
    main()
