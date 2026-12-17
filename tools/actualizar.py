"""Download every source again, rebuild the site and say what changed.

    python3 -I tools/actualizar.py gines                  everything
    python3 -I tools/actualizar.py gines --informe f.md   and write the report (Markdown) to f.md too

Runs, in order, the download tools that apply to the town (descargar.py for the INE, barrios.py for
OpenStreetMap, movilidad.py and movilidad_anual.py for the Ministerio de Transportes (not on GitHub: its
server refuses GitHub's machines), nombres.py for the IECA,
only for an Andalusian town that already has fuentes/nombres.json), then construir.py. A source that fails
keeps its previous copy and the rest go on; the report says which failed and the exit code is 1.

A download whose content did not change gets its previous manifest back, so a new download date alone
is not a change: then nothing in the repository moves. The census-section map (secciones.py) is not
downloaded again: when the INE publishes a newer one, the report says so, because changing it means
checking that the sections and their names still match.

Used by .github/workflows/mensual.yml, once a month.
"""

import json
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"


def sin_fechas(x):
    """The manifest without its download dates."""
    if isinstance(x, dict):
        return {k: sin_fechas(v) for k, v in x.items() if k != "descargado"}
    if isinstance(x, list):
        return [sin_fechas(v) for v in x]
    return x


def foto(carpeta):
    """Every file of the town as it is now, to compare after."""
    return {p: p.read_bytes() for p in carpeta.rglob("*") if p.is_file() and not p.name.startswith(".")}


def correr(script, slug):
    print(f"\n== {script}", flush=True)
    r = subprocess.run([sys.executable, "-I", str(RAIZ / "tools" / script), slug], cwd=RAIZ)
    return r.returncode == 0


def seccionado_nuevo():
    """Is there an INE section map newer than the one secciones.py uses?"""
    texto = (RAIZ / "tools" / "secciones.py").read_text()
    ano = int(texto.split("SECCIONADO = ", 1)[1].split()[0])
    req = urllib.request.Request(f"https://www.ine.es/prodyser/cartografia/seccionado_{ano + 1}.zip", method="HEAD",
                                 headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return ano + 1 if r.status == 200 else None
    except (urllib.error.URLError, TimeoutError):
        return None


def miles(n):
    s = f"{abs(n):,.0f}".replace(",", ".")
    return ("−" if n < 0 else "") + (s.replace(".", "") if abs(n) < 10000 else s)


def cambios(viejo, nuevo, slug):
    """What a reader would notice: new periods, the town's figures, the mobility days, the names' date."""
    out = []
    M = nuevo.get("municipio", "")
    for k, d in nuevo.get("ind", {}).items():
        a = viejo.get("ind", {}).get(k)
        clave = slug if slug in d["v"] else None
        v = d["v"].get(clave) if clave else None
        if a is None:
            out.append(f"Nuevo indicador: {d['t']}")
            continue
        va = a["v"].get(clave) if clave else None
        if a.get("ano") != d.get("ano"):
            out.append(f"{d['t']}: datos de {d['ano']} (antes {a['ano']})" + (f", {M} {va} → {v}" if v != va else ""))
        elif v != va:
            out.append(f"{d['t']}: {M} {va} → {v}")
        elif a["v"] != d["v"]:
            out.append(f"{d['t']}: cambia alguna sección")
    for k in viejo.get("ind", {}):
        if k not in nuevo.get("ind", {}):
            out.append(f"Ya no está: {viejo['ind'][k]['t']}")
    if viejo.get("pir", {}).get("ano") != nuevo.get("pir", {}).get("ano"):
        out.append(f"Pirámide de edades: {nuevo.get('pir', {}).get('ano')}")
    mv, mn = viejo.get("movilidad") or {}, nuevo.get("movilidad") or {}
    if mv.get("grupos") != mn.get("grupos") and mn:
        t = mn["totales"]["laborable"]
        out.append(f"Movilidad: días {', '.join(mn['dias'])}; salen {miles(t['salen'])} viajes un laborable"
                   + (f" (antes {miles(mv['totales']['laborable']['salen'])})" if mv else ""))
    nv, nn = viejo.get("nombres") or {}, nuevo.get("nombres") or {}
    if nn and nv.get("ieca", {}).get("fecha") != nn.get("ieca", {}).get("fecha"):
        out.append(f"Nombres y apellidos (IECA): padrón a {nn['ieca'].get('fecha')}")
    if nn and (nv.get("bebes") or {}).get("ano") != (nn.get("bebes") or {}).get("ano"):
        out.append(f"Nombres de los recién nacidos: {nn['bebes'].get('ano')}")
    return out


def main():
    informe_f = sys.argv[sys.argv.index("--informe") + 1] if "--informe" in sys.argv else None
    args = [a for a in sys.argv[1:] if not a.startswith("--") and a != informe_f]
    if len(args) != 1:
        sys.exit(__doc__)
    slug = args[0]
    carpeta = RAIZ / "instancias" / slug
    instancia = json.loads((carpeta / "instancia.json").read_text())
    datos_f = RAIZ / "public" / "datos.json"
    datos_antes = json.loads(datos_f.read_text()) if datos_f.exists() else {}
    antes = foto(carpeta)

    # The ministry's server answers 403 to GitHub's machines: there, mobility is left for a run by hand.
    en_github = bool(os.environ.get("GITHUB_ACTIONS"))
    pasos = ["descargar.py", "barrios.py"]
    if not en_github:
        pasos.append("movilidad.py")
        if (carpeta / "fuentes" / "movilidad-anual.json").exists():
            pasos.append("movilidad_anual.py")
    if (carpeta / "fuentes" / "nombres.json").exists():
        pasos.append("nombres.py")
    fallos = [p for p in pasos if not correr(p, slug)]

    # A manifest that only changed its download date goes back as it was.
    for p, contenido in antes.items():
        if p.suffix == ".json" and p.exists() and p.read_bytes() != contenido:
            try:
                if sin_fechas(json.loads(p.read_text())) == sin_fechas(json.loads(contenido)):
                    p.write_bytes(contenido)
            except json.JSONDecodeError:
                pass
    despues = foto(carpeta)
    tocados = sorted(str(p.relative_to(carpeta)) for p in set(antes) | set(despues) if antes.get(p) != despues.get(p))

    construido = correr("construir.py", slug)
    if not construido:
        fallos.append("construir.py")
    datos_despues = json.loads(datos_f.read_text()) if datos_f.exists() else {}

    lineas = [f"# Actualización de {instancia['nombre']}", ""]
    if fallos:
        lineas += ["Fallaron (se queda la copia anterior): " + ", ".join(f"`{f}`" for f in fallos), ""]
    if en_github and (carpeta / "fuentes" / "movilidad.json").exists():
        lineas += ["La movilidad no se descarga desde GitHub (el Ministerio de Transportes no lo deja): "
                   "`tools/movilidad.py` a mano cuando publique semanas nuevas.", ""]
    nuevo = seccionado_nuevo()
    if nuevo:
        lineas += [f"El INE ya tiene el seccionado de {nuevo}: hay que revisar `tools/secciones.py` a mano.", ""]
    hechos = cambios(datos_antes, datos_despues, slug) if construido else []
    if hechos:
        lineas += ["Cambios:", ""] + [f"- {h}" for h in hechos] + [""]
    if tocados:
        lineas += ["Ficheros de fuentes que cambian:", ""] + [f"- `{t}`" for t in tocados] + [""]
    if not (hechos or tocados or fallos or nuevo):
        lineas += ["Sin cambios en las fuentes.", ""]
    informe = "\n".join(lineas)
    print("\n" + informe)
    if informe_f:
        Path(informe_f).write_text(informe)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(informe + "\n")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
