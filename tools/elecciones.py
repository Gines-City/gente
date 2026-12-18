"""Election results of a town, polling station by polling station (Ministerio del Interior, infoelectoral).

    python3 -I tools/elecciones.py gines

The ministry publishes, for every election, a ZIP per process with the results of every polling station (mesa) in
Spain: fixed-width files described in the FICHEROS.doc inside it. Each mesa belongs to a census section, so adding
up the mesas gives the results of each section. Only the town's rows are kept, in
instancias/<slug>/fuentes/elecciones.json, with the SHA-256 of each ZIP.

The ZIPs are read from .cache/infoelectoral/ (not in the repository). The ministry's site answers 403 to scripts:
for a missing ZIP this tool tries anyway and, if refused, says which command fetches it with a real browser
(tools/infoelectoral.mjs).

Generales (Congreso), municipales and europeas: the ones whose files have mesas. Autonómicas are not on infoelectoral.
The voters abroad (CERA) are not in any mesa, as in the ministry's own municipal totals.
"""

import hashlib
import json
import sys
import urllib.error
import urllib.request
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
CACHE = RAIZ / ".cache" / "infoelectoral"
UA = "gente/0.1 (+https://gentede.gines.city)"
BASE = "https://infoelectoral.interior.gob.es/estaticos/docxl/apliextr/"
PAGINA = "https://infoelectoral.interior.gob.es/es/elecciones-celebradas/area-de-descargas/"
TIPOS = {"02": "generales", "04": "municipales", "07": "europeas"}
# Every election since the 2015 municipales: <tipo><año><mes>. An instance can list its own in "elecciones".
ELECCIONES = ["04201505", "02201512", "02201606", "02201904", "04201905", "07201905", "02201911", "04202305", "02202307",
              "07202406", "02202611"]


def leer(zf, nombre):
    return zf.read(nombre).decode("latin-1").splitlines()


def proceso(zf, codigo, provincia, municipio):
    t, a, m = codigo[:2], codigo[4:6], codigo[6:8]
    f = lambda nn: f"{nn}{t}{a}{m}.DAT"  # noqa: E731 — the ZIP may hold other processes (provincial councils) too
    ident = leer(zf, f("02"))[0]
    fecha = f"{ident[16:20]}-{ident[14:16]}-{ident[12:14]}"
    candidaturas = {l[8:14]: {"siglas": l[14:64].strip(), "nombre": l[64:214].strip()} for l in leer(zf, f("03"))}
    pm = provincia + municipio
    mesas = {}
    for l in leer(zf, f("09")):
        if l[11:16] != pm or l[8] != "1":
            continue
        clave = (l[16:18], l[18:22].strip(), l[22])
        mesas[clave] = {"distrito": l[16:18], "seccion": l[18:22].strip(), "mesa": l[22], "censo": int(l[30:37]),
                        "blanco": int(l[65:72]), "nulos": int(l[72:79]), "a_candidaturas": int(l[79:86]), "votos": {}}
    for l in leer(zf, f("10")):
        if l[11:16] != pm or l[8] != "1":
            continue
        v = int(l[29:36])
        if v:
            mesas[(l[16:18], l[18:22].strip(), l[22])]["votos"][l[23:29]] = v
    if not mesas:
        sys.exit(f"{codigo}: ninguna mesa de {pm}")
    # The ministry's own files now and then disagree with themselves by a few votes (in a mesa, the votes of each
    # candidatura do not add up to its "votes to candidaturas"): the votes are kept as published and it is noted.
    avisos = [f"Mesa {me['seccion']} {me['mesa']}: las candidaturas suman {sum(me['votos'].values())} votos y el total dice "
              f"{me['a_candidaturas']}" for me in mesas.values() if sum(me["votos"].values()) != me["a_candidaturas"]]
    # Seats, in municipales: the town is the constituency.
    concejales, escanos = {}, None
    if t == "04":
        for l in leer(zf, f("05")):
            if l[11:16] == pm and l[16:18] == "99":
                escanos = int(l[213:216])
        for l in leer(zf, f("06")):
            if l[9:14] == pm and l[14:16] == "99" and int(l[30:33]):
                concejales[l[16:22]] = int(l[30:33])
    usadas = {c for me in mesas.values() for c in me["votos"]} | set(concejales)
    return {"codigo": codigo, "tipo": TIPOS[t], "fecha": fecha,
            "candidaturas": {c: candidaturas[c] for c in sorted(usadas)},
            "mesas": sorted(mesas.values(), key=lambda me: (me["distrito"], me["seccion"], me["mesa"])),
            **({"escanos": escanos, "concejales": concejales} if t == "04" else {}), "avisos": avisos}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    provincia, municipio = instancia["municipio_ine"][:2], instancia["municipio_ine"][2:]
    codigos = instancia.get("elecciones", ELECCIONES)
    CACHE.mkdir(parents=True, exist_ok=True)

    faltan, sin_publicar = [], []
    for c in codigos:
        zipf = CACHE / f"{c}_MESA.zip"
        if zipf.exists():
            continue
        if (CACHE / f"{c}_MESA.404").exists():  # infoelectoral.mjs found no file: not published yet
            sin_publicar.append(c)
            continue
        try:
            req = urllib.request.Request(BASE + zipf.name, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=300) as r:
                zipf.write_bytes(r.read())
        except urllib.error.HTTPError:
            faltan.append(c)
    for c in sin_publicar:
        print(f"{c}: el ministerio aún no lo ha publicado (se queda fuera; infoelectoral.mjs lo vuelve a intentar)")
    codigos = [c for c in codigos if c not in sin_publicar]
    if faltan:
        sys.exit(f"El Ministerio del Interior no deja descargar con un script. Con Chrome:\n\n"
                 f"    node tools/infoelectoral.mjs .cache/infoelectoral {' '.join(faltan)}\n\ny otra vez este.")

    salida = carpeta / "fuentes" / "elecciones.json"
    previo = {e["codigo"]: e for e in json.loads(salida.read_text())["elecciones"]} if salida.exists() else {}
    elecciones = []
    for c in codigos:
        crudo = (CACHE / f"{c}_MESA.zip").read_bytes()
        sha = hashlib.sha256(crudo).hexdigest()
        if c in previo and previo[c]["sha256"] == sha:
            elecciones.append(previo[c])
            continue
        with zipfile.ZipFile(CACHE / f"{c}_MESA.zip") as zf:
            e = proceso(zf, c, provincia, municipio)
        elecciones.append({**e, "url": BASE + f"{c}_MESA.zip", "sha256": sha})
        print(f"{c} {e['tipo']} {e['fecha']}: {len(e['mesas'])} mesas, {len(e['candidaturas'])} candidaturas")
    elecciones.sort(key=lambda e: e["fecha"])
    datos = {"fuente": "Ministerio del Interior, resultados electorales por mesa (infoelectoral)", "pagina": PAGINA,
             "elecciones": elecciones}
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n")
    print(f"{len(elecciones)} elecciones → {salida.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
