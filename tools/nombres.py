"""Download names and surnames for an Andalusian town: the IECA register and the INE names by decade of birth.

    python3 -I tools/nombres.py gines

Two public sources, saved in instancias/<slug>/fuentes/nombres.json:

- IECA, Estadística de nombres y apellidos de los andaluces (Registro de Población de Andalucía, from
  the municipal padrones): the 50 most common names of each sex and the 50 most common surnames of the
  town, and for each of them how many people carry it in the town and in its province (and the
  province's mean age for a name). Only Andalusian towns: the IECA covers Andalucía alone. It is a web
  form (JSF), driven here as a browser would, one search at a time with a pause between them.
- IECA, Estadística de nombres de los recién nacidos andaluces (yearly since 1996): the province's 100
  commonest names of newborns in some years, and the town's commonest of every year when published.
- INE, Nombres más frecuentes por fecha de nacimiento (annual census): the 20 most common names of
  each sex among people born in the town's province, decade by decade. The workbook is saved as the
  rows of that province, with the SHA-256 of the whole file.

Names stay as the sources write them (capitals, no accents); construir.py writes them for reading.
"""

import hashlib
import html
import http.client
import http.cookiejar
import io
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
UA = "gente/0.1 (+https://gentede.gines.city)"
IECA = "https://www.juntadeandalucia.es"
APP = IECA + "/institutodeestadisticaycartografia/bd/nomApeBD/faces/"
IECA_PAGINA = IECA + "/institutodeestadisticaycartografia/dega/estadistica-de-nombres-y-apellidos-de-los-andaluces"
BEBES = IECA + "/institutodeestadisticaycartografia/bd/nombresBD/"
BEBES_PAGINA = IECA + "/institutodeestadisticaycartografia/dega/estadistica-de-nombres-de-los-recien-nacidos-andaluces"
INE_XLSX = "https://www.ine.es/daco/daco42/nombyapel/nombres_por_fecha.xlsx"
INE_PAGINA = "https://www.ine.es/dyngs/INEbase/es/operacion.htm?c=Estadistica_C&cid=1254736177009&menu=resultados&idp=1254734710990"
ANDALUCIA = {"04", "11", "14", "18", "21", "23", "29", "41"}
PAUSA = 0.6  # seconds between two searches: a public service, not a load test


class Formulario:
    """A browser session on the IECA's JSF (Trinidad) forms: every post carries the page's state token."""

    def __init__(self):
        self.op = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.op.addheaders = [("User-Agent", UA)]

    def _leer(self, req):
        for intento in range(4):
            try:
                with self.op.open(req, timeout=60) as r:
                    return r.read().decode("utf-8", "replace")
            except (OSError, http.client.HTTPException):  # the server cuts a response now and then
                if intento == 3:
                    raise
                time.sleep(5 * (intento + 1))

    def abrir(self, ruta):
        self.pagina = self._leer(APP + ruta)
        return self.pagina

    def campos(self):
        p = self.pagina
        accion = re.search(r'<form[^>]*action="([^"]+)"', p).group(1)
        f = {}
        for m in re.finditer(r"<input([^>]*)>", p):
            a = m.group(1)
            nombre, valor = re.search(r'name="([^"]+)"', a), re.search(r'value="([^"]*)"', a)
            tipo = (re.search(r'type="([^"]+)"', a) or [None, "text"])[1]
            if not nombre or tipo in ("submit", "reset", "button") or (tipo == "radio" and "checked" not in a):
                continue
            f[html.unescape(nombre.group(1))] = html.unescape(valor.group(1)) if valor else ""
        for m in re.finditer(r"<select([^>]*)>(.*?)</select>", p, re.S):
            elegida = re.search(r'<option[^>]*selected[^>]*value="([^"]*)"', m.group(2))
            f[html.unescape(re.search(r'name="([^"]+)"', m.group(1)).group(1))] = elegida.group(1) if elegida else ""
        return IECA + accion, f

    def enviar(self, cambios, fuente):
        """Post the form with some fields changed; fuente is the control that submits (a select, a radio, a button)."""
        accion, f = self.campos()
        f.update(cambios)
        f["source"] = fuente
        # The forms are UTF-8 pages whose field names carry "ñ" ("Año"): Trinidad reads the post as Latin-1.
        datos = urllib.parse.urlencode(f, encoding="latin-1").encode()
        self.pagina = self._leer(urllib.request.Request(accion, datos))
        return self.pagina

    def boton(self, valor="Buscar"):
        return html.unescape(re.search(rf'name="([^"]+)" type="submit" value="{valor}"', self.pagina).group(1))


def texto(p):
    p = re.sub(r"<script.*?</script>|<style.*?</style>", " ", p, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", p))).strip()


def numero(t):
    return float(t.replace(".", "").replace(",", "."))


def fecha_ieca(t):
    m = re.search(r"Fecha de referencia: (\d\d/\d\d/\d{4})", t)
    if not m:
        sys.exit("La página del IECA ya no dice su fecha de referencia: ¿ha cambiado el formulario?")
    return m.group(1)


def lista(t, cabecera, hasta):
    """[(name, per mil)] from the text of a ranking: 'N° de orden <cabecera> ‰ 1 MARIA CARMEN 35,14 2 …'."""
    trozo = t.split(cabecera, 1)[1].split("‰", 1)[1]
    trozo = re.split(hasta, trozo, maxsplit=1)[0]
    filas = [(n.strip(), numero(v)) for _, n, v in re.findall(r"(\d+) ([A-ZÑÇÜ' .\-]+?) (\d+,\d+)", trozo)]
    return sorted(filas, key=lambda x: (-x[1], x[0]))  # the IECA lists ties in any order: alphabetical, so a rerun is equal


def frecuentes(tipo, provincia, municipio):
    """The IECA's ranking for one town: tipo 'n' names by sex, 'a' surnames."""
    w = Formulario()
    w.abrir(f"frecuentes.xhtml?t={tipo}")
    w.enviar({"mainForm3:ambito": "muni"}, "mainForm3:ambito")
    w.enviar({"mainForm3:ambito": "muni", "mainForm3:provincia": provincia}, "mainForm3:provincia")
    p = w.enviar({"mainForm3:ambito": "muni", "mainForm3:provincia": provincia, "mainForm3:municipio": municipio}, w.boton())
    t = texto(p)
    if "N° de orden" not in t:
        sys.exit(f"El IECA no devolvió la lista de {'nombres' if tipo == 'n' else 'apellidos'}: {t[:300]}")
    return t


def busca(tipo, literal, provincia, municipio_nombre):
    """One name or surname in the province and in each of its towns: counts, per mil, and the mean age (names)."""
    w = Formulario()
    w.abrir(f"buscaNomApe.xhtml?t={tipo}")
    p = w.enviar({"mainForm3:literal": literal, "mainForm3:ambito": "prov", "mainForm3:provincia": provincia}, w.boton())
    t = texto(p)
    prov = re.search(r"Ámbito Frecuencia ‰ (.+?) ([\d.]+) (\d+,\d+)", t)
    if not prov:
        return None
    d = {"n_prov": int(numero(prov.group(2))), "pm_prov": numero(prov.group(3))}
    aqui = re.search(rf"(?<![\w]){re.escape(municipio_nombre)} ([\d.]+) (\d+,\d+)", t[prov.end():])
    d["n"], d["pm"] = (int(numero(aqui.group(1))), numero(aqui.group(2))) if aqui else (None, None)
    edad = re.search(r"tienen una media de (\d+) años", t)
    if edad:
        d["edad_media_prov"] = int(edad.group(1))
    return d


def leer_latin1(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    for intento in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read().decode("latin-1")
        except (OSError, http.client.HTTPException):
            if intento == 3:
                raise
            time.sleep(5 * (intento + 1))


def codigos_anos(pagina, campo):
    """{year: code} of a year select: each page of the IECA numbers the years its own way."""
    trozo = pagina.split(f"name='{campo}'", 1)[1].split("</select>", 1)[0]
    return {int(a): c for c, a in re.findall(r"<option value='(\d+)'[^>]*>\s*(\d{4})\s*(?=<|$)", trozo)}


def bebes(provincia, municipio):
    """Newborns' names (IECA, by year since 1996): the province's 100 commonest for the latest year, ten and twenty
    years before; and for the town, its commonest name of each year when the IECA publishes it
    (only when at least five babies got it)."""
    p = leer_latin1(BEBES + "frecuentes.jsp")
    anos = codigos_anos(p, "c_anio")
    ultimo = max(anos)
    elegidos = sorted({ultimo, ultimo - 10, ultimo - 20} & set(anos))
    provincia_anos = {}
    for a in elegidos:
        t = texto(leer_latin1(f"{BEBES}tablaFrecuentes.jsp?c_ambterr={provincia}&c_anio={anos[a]}&sexo=ambos&orden=frec"))
        if f"Año {a}" not in t:
            sys.exit(f"El IECA no devolvió los nombres de los recién nacidos de {a}")
        partes = {}
        for sexo, trozo in (("m", t.split(" NIÑAS ", 1)[1].split(" NIÑOS ", 1)[0]), ("h", t.split(" NIÑOS ", 1)[1])):
            partes[sexo] = [[n.strip(), int(numero(f)), numero(pc)]
                            for _, n, f, pc in re.findall(r"(\d+) ([A-ZÑÇÜ' .\-]+?) (\d[\d.]*) (\d+,\d+) \d+,\d+", trozo)]
        provincia_anos[str(a)] = partes
        time.sleep(PAUSA)
    municipio_anos = {}
    for a, c in sorted(codigos_anos(leer_latin1(BEBES + "frecuentesMunicipios.jsp"), "c_anio").items()):
        p = leer_latin1(f"{BEBES}frecuentesMunicipios.jsp?c_ambprov={provincia}&c_ambmuni={municipio}&c_anio={c}&noscript=S")
        t = texto(p).split("Los nombres más frecuentes de", 1)[1]
        d = {}
        for sexo, trozo in (("m", t.split("NIÑAS", 1)[1].split("NIÑOS", 1)[0]), ("h", t.split("NIÑOS", 1)[1])):
            d[sexo] = [[n.strip(), int(numero(f)), numero(pc.replace("%", ""))]
                       for n, f, pc in re.findall(r"([A-ZÑÇÜ][A-ZÑÇÜ' .\-]*?) (\d+) (\d+,\d+)%", trozo)]
        municipio_anos[str(a)] = d
        time.sleep(PAUSA)
    return {"fuente": "IECA, Estadística de nombres de los recién nacidos andaluces", "pagina": BEBES_PAGINA,
            "provincia": provincia_anos, "municipio": municipio_anos}


def decadas_ine(codigo_provincia):
    """The INE workbook: for each decade of birth, the 20 most common names of each sex born in the province."""
    import openpyxl  # tools/requirements.txt

    req = urllib.request.Request(INE_XLSX, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=120) as r:
        crudo = r.read()
    libro = openpyxl.load_workbook(io.BytesIO(crudo), read_only=True)
    fecha = None
    decadas = []
    for hoja in libro.sheetnames:
        if not hoja.startswith("NACIDOS"):
            continue
        filas = list(libro[hoja].iter_rows(values_only=True))
        fecha = fecha or re.search(r"(\d\d/\d\d/\d{4})", filas[1][0]).group(1)
        titulo = filas[0][0]
        if "antes de" in titulo:
            desde, hasta = None, int(re.search(r"antes de (\d{4})", titulo).group(1)) - 1
        else:
            desde, hasta = map(int, re.search(r"(\d{4})-(\d{4})", titulo).groups())
        bloques = [i for i, f in enumerate(filas) if f[0] in ("Hombres", "Mujeres")]
        d = {"desde": desde, "hasta": hasta, "hoja": hoja}
        for i in bloques:
            sexo = "h" if filas[i][0] == "Hombres" else "m"
            col = next(j for j, c in enumerate(filas[i]) if isinstance(c, str) and c.startswith(codigo_provincia + " -"))
            if filas[i + 1][col] != "NOMBRE":
                sys.exit(f"La hoja {hoja} del INE ya no tiene NOMBRE en la columna de la provincia")
            nombres = []
            for f in filas[i + 2:]:
                if not isinstance(f[0], int):
                    break
                if f[col]:
                    nombres.append([f[col], int(f[col + 1]), float(f[col + 2])])
            d[sexo] = nombres
            d["provincia"] = filas[i][col]
        decadas.append(d)
    return {"url": INE_XLSX, "pagina": INE_PAGINA, "fecha": fecha, "sha256": hashlib.sha256(crudo).hexdigest(),
            "provincia": decadas[0]["provincia"], "decadas": decadas}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    carpeta = RAIZ / "instancias" / sys.argv[1]
    instancia = json.loads((carpeta / "instancia.json").read_text())
    muni = instancia["municipio_ine"]
    prov = muni[:2]
    if prov not in ANDALUCIA:
        sys.exit(f"{instancia['nombre']} no está en Andalucía: el IECA solo tiene nombres y apellidos de municipios andaluces.")
    hoy = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    print("IECA: nombres más frecuentes…", flush=True)
    tn = frecuentes("n", prov, muni)
    nombres = {"m": lista(tn, "Nombres de mujer", r"N° de orden"), "h": lista(tn, "Nombres de hombre", r"Ver mapa|\"‰\"")}
    print("IECA: apellidos más frecuentes…", flush=True)
    ta = frecuentes("a", prov, muni)
    apellidos = {"primero": lista(ta, "Primer apellido", r"N° de orden"), "segundo": lista(ta, "Segundo apellido", r"N° de orden"),
                 "cualquiera": lista(ta, "Indistinto", r"Ver mapa|\"‰\"")}
    fecha = fecha_ieca(tn)
    if fecha_ieca(ta) != fecha:
        sys.exit("Los nombres y los apellidos del IECA tienen fechas distintas")

    # Searches already made survive a failed run: they are kept in a partial file until the end.
    parcial = carpeta / "fuentes" / ".nombres-parcial.json"
    detalle = json.loads(parcial.read_text()) if parcial.exists() else {"nombres": {}, "apellidos": {}}
    anterior = carpeta / "fuentes" / "nombres.json"
    if not parcial.exists() and anterior.exists():  # same IECA date: the searches of the last run still hold
        previo = json.loads(anterior.read_text())["ieca"]
        if previo["fecha"] == fecha:
            detalle = {**previo["detalle"], "fecha": fecha}
    if detalle.get("fecha") not in (None, fecha):
        detalle = {"nombres": {}, "apellidos": {}}
    detalle["fecha"] = fecha
    pendientes = [("n", "nombres", n) for n in dict.fromkeys(x for s in nombres.values() for x, _ in s)]
    pendientes += [("a", "apellidos", a) for a in dict.fromkeys(x for s in apellidos.values() for x, _ in s)]
    for i, (tipo, clave, literal) in enumerate(pendientes, 1):
        if literal in detalle[clave]:
            continue
        print(f"IECA: {i}/{len(pendientes)} {literal}", flush=True)
        detalle[clave][literal] = busca(tipo, literal, prov, instancia["nombre"])
        parcial.write_text(json.dumps(detalle, ensure_ascii=False))
        time.sleep(PAUSA)
    del detalle["fecha"]

    print("IECA: nombres de los recién nacidos…", flush=True)
    recien = bebes(prov, muni)

    print("INE: nombres por década de nacimiento…", flush=True)
    ine = decadas_ine(prov)

    salida = {
        "ieca": {"fuente": "Instituto de Estadística y Cartografía de Andalucía, Estadística de nombres y apellidos de los andaluces",
                 "pagina": IECA_PAGINA, "fecha": fecha, "descargado": hoy, "municipio": muni,
                 "nombres": nombres, "apellidos": apellidos, "detalle": detalle},
        "bebes": {**recien, "descargado": hoy},
        "ine": {"fuente": "INE, Nombres más frecuentes por fecha de nacimiento y provincia de nacimiento", "descargado": hoy, **ine},
    }
    (carpeta / "fuentes" / "nombres.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1) + "\n")
    parcial.unlink(missing_ok=True)
    print(f"{len(nombres['m'])} + {len(nombres['h'])} nombres, {len(apellidos['cualquiera'])} apellidos, "
          f"{len(ine['decadas'])} décadas del INE ({ine['provincia']}) → instancias/{sys.argv[1]}/fuentes/nombres.json")


if __name__ == "__main__":
    main()
