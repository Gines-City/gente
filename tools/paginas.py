"""Every page of the site, from public/datos.json (built by construir.py).

The pages are static HTML: the shell of transparencia.gines.city and callejero.gines.city (side
menu, top bar, phone tab bar), headlines and key figures written here from the data, and empty
chart cards that public/gente.js draws from /datos.json. Headlines never carry hand-written
numbers: rebuild with new data and they say what the new data says.
"""

from html import escape
from pathlib import Path

ORIGEN = "https://gentede.gines.city"
SITIO = "Gente de Gines"
G = "gines"

ICONOS = {
    "inicio": "M3 11.5 12 4l9 7.5M5.5 9.5V20h4.5v-5.5h4V20h4.5V9.5",
    "renta": "M12 21a8.5 8.5 0 1 0 0-17 8.5 8.5 0 0 0 0 17zM15 9.2a3.5 3.5 0 1 0 0 5.6M7.5 11h6M7.5 13.5h6",
    "trabajo": "M4 8h16v11H4zM9 8V5.5h6V8M4 13h16",
    "estudios": "M2.5 9 12 4.5 21.5 9 12 13.5zM6.5 11v4.5c0 1.5 2.5 3 5.5 3s5.5-1.5 5.5-3V11M21.5 9v5",
    "edad": "M9 11a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7zM3 20v-.5A5.5 5.5 0 0 1 8.5 14h1a5.5 5.5 0 0 1 5.5 5.5v.5M16 4.3a3.5 3.5 0 0 1 0 6.4M21 20v-.5a5.5 5.5 0 0 0-3.5-5.1",
    "origen": "M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM3 12h18M12 3c2.5 2.5 3.5 5.5 3.5 9s-1 6.5-3.5 9c-2.5-2.5-3.5-5.5-3.5-9s1-6.5 3.5-9z",
    "seccion": "M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11zM12 12.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z",
    "temas": "M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z",
    "fuentes": "M12 8.5c4.1 0 7.5-1.3 7.5-3S16.1 2.5 12 2.5 4.5 3.8 4.5 5.5s3.4 3 7.5 3zM4.5 5.5v13c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3v-13M4.5 12c0 1.7 3.4 3 7.5 3s7.5-1.3 7.5-3",
    "codigo": "M8.5 7 3.5 12l5 5M15.5 7l5 5-5 5",
    "transparencia": "M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12zM12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6z",
    "callejero": "M9 4.5 3.5 6.5v13L9 17.5l6 2 5.5-2v-13L15 6.5zM9 4.5v13M15 6.5v13",
    "proyectos": "M4 4h6.5v6.5H4zM13.5 4H20v6.5h-6.5zM4 13.5h6.5V20H4zM13.5 13.5H20V20h-6.5z",
    "buscar": "M10.5 17.5a7 7 0 1 0 0-14 7 7 0 0 0 0 14zM15.6 15.6 21 21",
    "menu": "M4 6.5h16M4 12h16M4 17.5h16",
    "cerrar": "M6 6l12 12M18 6 6 18",
    "nombres": "M3.5 6.5h11l6 5.5-6 5.5h-11zM7.5 12h4",
    "movilidad": "M4 7h13l-3-3M20 17H7l3 3",
    "elecciones": "M4 11h16v9H4zM8 11l4-7 5 3-2.3 4M9 15.5h6",
    "casas": "M3.5 11 12 4l8.5 7M6 9v11h12V9M10 20v-5h4v5",
}

TEMAS = [  # (key, path, menu label)
    ("renta", "/renta", "Renta"),
    ("trabajo", "/trabajo", "Trabajo"),
    ("estudios", "/estudios", "Estudios"),
    ("edad", "/edad", "Edad y hogares"),
    ("origen", "/origen", "Origen"),
]
MOVILIDAD_TEMA = ("movilidad", "/movilidad", "Idas y venidas")  # only with the ministry's mobility data
CASAS_TEMA = ("casas", "/casas", "Casas y calles")  # only where the instance has a Callejero
NOMBRES_TEMA = ("nombres", "/nombres", "Nombres y apellidos")  # only where the town has them (Andalucía, IECA)
COLORES = {"renta", "trabajo", "estudios", "edad", "origen", "casas", "movilidad", "nombres", "elecciones"}
ELECCIONES_TEMA = ("elecciones", "/elecciones", "Elecciones")  # only with the Ministerio del Interior's results  # [data-tema] in gente.css

BOTON_TEMA = ('<button class="theme-toggle" type="button" aria-label="Cambiar entre modo claro y oscuro"><svg class="icon-moon" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><path d="M20 14.5A8 8 0 0 1 9.5 4a8 8 0 1 0 10.5 10.5Z" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linejoin="round"/></svg>'
              '<svg class="icon-sun" viewBox="0 0 24 24" width="20" height="20" aria-hidden="true"><circle cx="12" cy="12" r="4.2" fill="none" stroke="currentColor" stroke-width="2.1"/><path d="M12 2.5v2.2M12 19.3v2.2M4.6 4.6l1.6 1.6M17.8 17.8l1.6 1.6M2.5 12h2.2M19.3 12h2.2M4.6 19.4l1.6-1.6M17.8 6.2l1.6-1.6" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/></svg></button>')


def icono(nombre, tam=20):
    return (f'<svg class="v2-icon" viewBox="0 0 24 24" width="{tam}" height="{tam}" aria-hidden="true"><path d="{ICONOS[nombre]}" '
            'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>')


# ----- numbers, written as the pages and gente.js write them -----

def miles(n):
    """Spanish grouping: 1948 but 12.593 (four-digit numbers are not grouped)."""
    s = f"{abs(n):,}".replace(",", ".") if abs(n) >= 10000 else str(abs(n))
    return ("-" if n < 0 else "") + s


def decimal(v, d=1):
    entero, _, frac = f"{abs(v):.{d}f}".partition(".")
    s = miles(int(entero)) + ("," + frac if d else "")
    return ("-" if v < 0 else "") + s


def fmt(v, u):
    if v is None:
        return "—"
    if u == "eur":
        return f"{miles(round(v))} €"
    if u == "pct":
        return f"{decimal(v)} %"
    if u == "anos":
        return f"{decimal(v)} años"
    if u == "num":
        return miles(round(v))
    if u == "m2":
        return f"{miles(round(v))} m²"
    if u == "c":
        return f"{decimal(v)} °C"
    return decimal(v)


class Datos:
    def __init__(self, d):
        self.d = d
        self.M = d["municipio"]
        self.ns = [s["n"] for s in d["secciones"]]
        self.secc = {s["n"]: s for s in d["secciones"]}

    def i(self, k):
        return self.d["ind"][k]

    def val(self, k, u):
        return self.i(k)["v"][str(u)]

    def f(self, k, u):
        return fmt(self.val(k, u), self.i(k)["u"])

    def n(self, k, u):
        """How many people a percentage is, when the table counts them: '143 en paro'."""
        d = self.i(k)
        if "n" not in d or d["n"][str(u)] is None:
            return ""
        return f"{miles(d['n'][str(u)])} {d['quien']}"

    def extremos(self, k):
        """(section with the lowest value, section with the highest) among those with a value."""
        con = [n for n in self.ns if self.val(k, n) is not None]
        return min(con, key=lambda n: self.val(k, n)), max(con, key=lambda n: self.val(k, n))

    def nom(self, n):
        """'Villanueva', or 'la sección 3' where the instance names no sections."""
        return self.secc[n].get("nombre") or f"la sección {n}"

    def Nom(self, n):
        t = self.nom(n)
        return t[0].upper() + t[1:]

    def titulo(self, n):
        """'Villanueva (sección 3)' or 'Sección 3'."""
        return f"{self.secc[n]['nombre']} (sección {n})" if self.secc[n].get("nombre") else f"Sección {n}"

    def rango(self, k):
        """'de 12.593 € en la sección 1 a 21.440 € en la 7' (del … al … for percentages)."""
        a, b = self.extremos(k)
        de, a_ = ("del", "al") if self.i(k)["u"] == "pct" else ("de", "a")
        return f"{de} {self.f(k, a)} en {self.nom(a)} {a_} {self.f(k, b)} en {self.nom(b)}"

    def rango_corto(self, k):
        a, b = self.extremos(k)
        de, a_ = ("Del", "al") if self.i(k)["u"] == "pct" else ("De", "a")
        return f"{de} {self.f(k, a)} {a_} {self.f(k, b)}"


# ----- the shell -----

def menu_lateral(ruta):
    def enlace(ic, href, texto, externo=False):
        actual = ' aria-current="page"' if href == ruta else ""
        rel = ' rel="noopener"' if externo else ""
        return f'<li><a class="v2-nav-link" href="{href}"{actual}{rel}>{icono(ic)}<span>{escape(texto)}</span></a></li>'

    def grupo(i, titulo, items):
        return (f'<div class="v2-nav-group"><p class="v2-nav-title" id="v2-g{i}">{titulo}</p>'
                f'<ul aria-labelledby="v2-g{i}">{"".join(enlace(*x) for x in items)}</ul></div>')

    grupos = [
        ("Temas", [(k, href, t) for k, href, t in TEMAS]),
        ("Secciones", [("seccion", f"/seccion/{n}", f"{n} · {NOMBRES[n]}" if NOMBRES.get(n) else f"Sección {n}") for n in SECCIONES]),
        ("Sobre esta web", [("fuentes", "/fuentes", "Fuentes y método"), ("codigo", "https://github.com/Gines-City/gente", "Código abierto", True)]),
        ("gines.city", [("transparencia", "https://transparencia.gines.city/", "Transparencia Ciudadana", True),
                        ("callejero", "https://callejero.gines.city/", "Callejero de Gines", True),
                        ("proyectos", "https://gines.city/", "Todos los proyectos", True)]),
    ]
    return f"""<aside class="v2-side" id="v2-side" aria-label="Menú principal">
  <div class="v2-side-head">
    <a class="v2-brand" href="/" aria-label="{SITIO}: inicio"><img src="/companera.svg" width="76" height="38" alt=""><span><strong>Gente</strong><small>de Gines</small></span></a>
    <button class="v2-icon-btn v2-close" type="button" data-v2-close aria-label="Cerrar el menú">{icono("cerrar")}</button>
  </div>
  <nav class="v2-nav" aria-label="Secciones del sitio">
    <ul class="v2-nav-main">{enlace("inicio", "/", "Inicio")}</ul>
    {"".join(grupo(i, t, items) for i, (t, items) in enumerate(grupos))}
    <div class="v2-side-card"><p class="v2-side-card-title">{icono("seccion", 18)} ¿En qué sección vives?</p><p>Escribe tu calle en el buscador y te lo decimos.</p><div class="v2-pills"><a class="v2-pill" href="#buscar" data-buscar>Buscar mi calle</a></div></div>
  </nav>
</aside>"""


def barra_superior():
    return f"""<header class="v2-top">
  <div class="v2-top-inner">
    <button class="v2-icon-btn v2-menu" type="button" aria-controls="v2-side" aria-expanded="false" aria-label="Abrir el menú">{icono("menu", 22)}</button>
    <a class="v2-top-brand" href="/" aria-label="{SITIO}: inicio"><img src="/logo.png?v=2" width="34" height="34" alt=""></a>
    <form class="v2-search" id="buscar" role="search" aria-label="Buscar tu calle">
      {icono("buscar", 18)}
      <input type="search" id="q" name="calle" list="calles" placeholder="Escribe tu calle y te decimos su sección…" aria-label="Buscar tu calle" autocomplete="off">
      <datalist id="calles"></datalist>
      <kbd aria-hidden="true">/</kbd>
    </form>
    <div class="v2-top-actions">{BOTON_TEMA}</div>
  </div>
</header>"""


def pestanas(ruta):
    def tab(ic, href, texto, extra=""):
        actual = ' aria-current="page"' if href == ruta else ""
        return f'<a class="v2-tab" href="{href}"{actual}{extra}>{icono(ic, 22)}<span>{texto}</span></a>'
    return ('<nav class="v2-tabbar" aria-label="Accesos rápidos">'
            + tab("inicio", "/", "Inicio") + tab("temas", "/#temas", "Temas")
            + tab("seccion", "/#secciones", "Mi sección", ' id="mi-seccion"')
            + tab("buscar", "#buscar", "Buscar", " data-buscar")
            + f'<button class="v2-tab v2-menu" type="button" aria-controls="v2-side" aria-expanded="false">{icono("menu", 22)}<span>Menú</span></button></nav>')


PIE = """<footer class="pie">
  <p>Proyecto vecinal e independiente de <a href="https://gines.city">gines.city</a>: no es una web del Ayuntamiento de Gines.</p>
  <p>Datos públicos, solo totales: Instituto Nacional de Estadística (INE), Ministerio del Interior, Ministerio de Transportes e
  Instituto de Estadística y Cartografía de Andalucía (IECA). Calles: <a href="https://callejero.gines.city">Callejero de Gines</a>, con datos de © colaboradores de <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>.
  <a href="/fuentes">Fuentes y método</a> · <a href="/datos.json">datos.json</a> (CC BY 4.0) · <a href="https://github.com/Gines-City/gente">código</a> (AGPL).</p>
</footer>"""


def marco(ruta, titulo, descripcion, cuerpo, version, seccion=None):
    titulo_completo = SITIO if titulo == SITIO else f"{titulo} · {SITIO}"
    url = ORIGEN + ("" if ruta == "/" else ruta)
    fija = f' data-seccion="{seccion}"' if seccion else ""
    if ruta.strip("/") in COLORES:  # every topic has its own colour (gente.css)
        fija += f' data-tema="{ruta.strip("/")}"'
    return f"""<!doctype html>
<html lang="es" class="v2" data-v="{version}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(titulo_completo)}</title>
<meta name="description" content="{escape(descripcion)}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITIO}">
<meta property="og:locale" content="es_ES">
<meta property="og:title" content="{escape(titulo)}">
<meta property="og:description" content="{escape(descripcion)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{ORIGEN}/og.png?v=2">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Mapa de las secciones censales de Gines">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0d1638">
<link rel="icon" href="/favicon-32.png?v=3" sizes="32x32">
<link rel="apple-touch-icon" href="/apple-touch-icon.png?v=3">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Inter:wght@500..800&family=Instrument+Sans:ital,wght@0,400..700;1,400&display=swap">
<link rel="stylesheet" href="/shell.css?v={version}">
<link rel="stylesheet" href="/gente.css?v={version}">
<script src="/theme.js?v={version}"></script>
<script type="module" src="/menu.js?v={version}"></script>
<script type="module" src="/gente.js?v={version}"></script>
</head>
<body class="v2-body"{fija}>
<a class="skip-link" href="#contenido">Saltar al contenido</a>
<div class="v2-app">
{menu_lateral(ruta)}
<div class="v2-scrim" data-v2-close hidden></div>
<div class="v2-column">
{barra_superior()}
<div id="contenido" class="v2-contenido">
<main class="pagina">
{cuerpo}
</main>
{PIE}
</div>
</div>
</div>
{pestanas(ruta)}
</body>
</html>
"""


# ----- pieces of a page -----

def nota_fuente(D, d):
    """'Atlas de renta 2024 · INE, tabla 31205' with the link; for the Callejero's figures, their own source."""
    if d.get("fuente"):
        f = d["fuente"]
        return f'{escape(f["t"][0].upper() + f["t"][1:])} · <a href="{escape(f["url"])}">{escape(f["nombre"])}</a>'
    nombre = "Atlas de renta" if str(d["tabla"]).startswith(("31", "37")) else "Censo anual"
    return f'{nombre} {d["ano"]} · <a href="https://www.ine.es/jaxiT3/Tabla.htm?t={d["tabla"]}">INE, tabla {d["tabla"]}</a>'


def tarjeta(D, tipo, clave, ancha=False, titulo=None, solo=None, extra=""):
    """A chart card: title, note with the source, and the empty canvas gente.js fills."""
    d = D.d["pir"] if tipo == "piramide" else D.d["comp"][clave] if tipo == "pilas" else D.i(clave)
    t = titulo or d.get("t", "")
    if tipo == "evolucion":
        anos = sorted(d["serie"][G].keys())
        t = titulo or f"{d['t']}, {anos[0]}–{anos[-1]}"
        fuente = nota_fuente(D, d).replace(f" {d['ano']} ·", f" {anos[0]}–{anos[-1]} ·")
    else:
        fuente = nota_fuente(D, d)
    nota = d.get("nota", "")
    if tipo == "barras":
        if d["u"] != "num":  # a count: the town is the sum, drawn as a total, not as a line
            nota = (nota + " " if nota else "") + f"La raya marca {D.M} entero."
        if d.get("base"):
            nota += f" Las barras empiezan en {fmt(d['base'], d['u'])}."
    attrs = f'data-grafico="{tipo}" data-clave="{clave}"' + (f' data-solo="{solo}"' if solo else "")
    leyenda = '<ul class="leyenda"></ul>' if tipo in ("pilas", "piramide") else ""
    return f"""<figure class="caja tarjeta{' ancha' if ancha else ''}"{extra}>
  <h3>{escape(t)}</h3>
  <p class="nota">{escape(nota) + ' ' if nota else ''}{fuente}</p>
  <div class="lienzo" {attrs}></div>
  {leyenda}
</figure>"""


def mapa(D, claves, ir=False, solo=None, titulo=None):
    """The map of the sections, coloured by the first of claves (buttons switch between them)."""
    botones = ""
    if len(claves) > 1:
        botones = '<div class="cambiar" role="group" aria-label="Qué colorea el mapa">' + "".join(
            f'<button type="button" data-ind="{k}" aria-pressed="{"true" if i == 0 else "false"}">{escape(D.i(k)["corto"])}</button>'
            for i, k in enumerate(claves)) + "</div>"
    if claves:
        d = D.i(claves[0])
        h3, nota = f"Mapa: {d['corto'][0].lower() + d['corto'][1:]}", nota_fuente(D, d)
    else:
        h3, nota = titulo or f"Las {len(D.ns)} secciones de {D.M}", "Pulsa una sección para ver su ficha."
    attrs = f'data-grafico="mapa" data-claves="{",".join(claves)}"' + (' data-ir="1"' if ir else "") + (f' data-solo="{solo}"' if solo else "")
    return f"""<figure class="caja tarjeta mapa">
  <h3>{escape(h3)}</h3>
  {botones}
  <p class="nota">{nota}</p>
  <div class="lienzo" {attrs}></div>
  <ul class="leyenda"></ul>
</figure>"""


def tu_seccion(D):
    botones = "".join(f'<button type="button" data-n="{n}" aria-pressed="false" title="{escape(D.titulo(n))}">{n}'
                      + (f'<span class="tu-nom"> {escape(D.secc[n]["nombre"].split(" y ")[0])}</span>' if D.secc[n].get("nombre") else "")
                      + '</button>' for n in D.ns)
    return (f'<div class="tu" role="group" aria-label="Marcar tu sección en los gráficos"><span>Marca tu sección:</span>'
            f'<div class="tu-botones">{botones}</div><span class="tu-ayuda">o búscala por tu calle arriba.</span></div>')


def cifras(items):
    return '<div class="cifras">' + "".join(f'<div class="caja cifra"><b>{escape(b)}</b><span>{escape(s)}</span></div>' for b, s in items) + "</div>"


def metodo(parrafos):
    return ('<section><details class="caja metodo" id="metodo"><summary><h2>Cómo se calcula</h2><span>De dónde sale cada cifra</span></summary>'
            + "".join(f"<p>{p}</p>" for p in parrafos) + '<p><a href="/fuentes">Todas las fuentes y el método</a></p></details></section>')


def cabecera(antetitulo, h1, lead):
    return f'<p class="antetitulo">{antetitulo}</p>\n<h1>{escape(h1)}</h1>\n<p class="lead">{lead}</p>'


def evolucion_texto(D, k, sujeto):
    """'Desde 2015 ha subido entre un 43 % y un 50 % según la sección; la sección 1 es la más baja todos los años.'
    Percentages change in points, not in percent of themselves."""
    serie = D.i(k)["serie"]
    pct = D.i(k)["u"] == "pct"
    anos = sorted(serie[G].keys())
    a0, a1 = anos[0], anos[-1]
    cambios = []
    for n in D.ns:
        x0, x1 = serie[str(n)].get(a0), serie[str(n)].get(a1)
        if x0 is not None and x1 is not None and (pct or x0):
            cambios.append(x1 - x0 if pct else 100 * (x1 - x0) / x0)
    if not cambios:
        return ""
    lo, hi = min(cambios), max(cambios)
    d = 1 if pct else 0
    if pct:
        cuanto = lambda a, b: f"entre {decimal(a, d)} y {decimal(b, d)} puntos"
    else:
        cuanto = lambda a, b: f"entre un {decimal(a, d)} % y un {decimal(b, d)} %"
    if lo >= 0:
        frase = f"Desde {a0} {sujeto} ha subido {cuanto(lo, hi)} según la sección"
    elif hi <= 0:
        frase = f"Desde {a0} {sujeto} ha bajado {cuanto(-hi, -lo)} según la sección"
    else:
        unidad = " puntos" if pct else " %"
        frase = (f"Desde {a0} {sujeto} ha cambiado poco: de {decimal(-lo, d)}{unidad} menos a {decimal(hi, d)}{unidad} más, según la sección")
    def puesto(f):
        return [f(D.ns, key=lambda n: serie[str(n)].get(a) if serie[str(n)].get(a) is not None else (float("inf") if f is min else float("-inf"))) for a in anos]
    bajos, altos = set(puesto(min)), set(puesto(max))
    extra = []
    if len(bajos) == 1:
        extra.append(f"{D.nom(next(iter(bajos)))} es la más baja todos los años")
    elif len(bajos) == 2:
        x, y = sorted(bajos)
        extra.append(f"la más baja es siempre {D.nom(x)} o {D.nom(y)}")
    if len(altos) == 1:
        extra.append(f"{D.nom(next(iter(altos)))}, la más alta" if extra else f"{D.nom(next(iter(altos)))} es la más alta todos los años")
    elif len(altos) == 2:
        x, y = sorted(altos)
        extra.append(f"la más alta, {D.nom(x)} o {D.nom(y)}" if extra else f"la más alta es siempre {D.nom(x)} o {D.nom(y)}")
    return frase + ("; " + ", y ".join(extra) if extra else "") + "."


# ----- the pages -----

def inicio(D):
    pob = "poblacion"
    a, b = D.extremos(pob)
    temas = []
    r_a, r_b = D.extremos("renta_persona")
    veces = D.val("renta_persona", r_b) / D.val("renta_persona", r_a)
    temas.append(("renta", "/renta", "Renta", f"{decimal(veces)} veces",
                  f"más renta por persona en {D.nom(r_b)} que en {D.nom(r_a)}"))
    temas.append(("trabajo", "/trabajo", "Trabajo", D.rango_corto("paro"), "de paro, según la sección"))
    temas.append(("estudios", "/estudios", "Estudios", D.rango_corto("superior"), "con estudios superiores, según la sección"))
    temas.append(("edad", "/edad", "Edad y hogares", D.rango_corto("edad_media"), "de edad media, según la sección"))
    temas.append(("origen", "/origen", "Origen", D.f("nacidos_aqui", G), f"de los vecinos nació en {D.M}"))
    if D.d.get("elecciones"):
        L = D.d["elecciones"]["lista"]
        ug = [e for e in L if e["tipo"] == "generales"][-1]
        temas.append(("elecciones", "/elecciones", "Elecciones", f"{decimal(ug['secc']['gines']['part'], 1)} %",
                      f"votó en las {ug['t'].lower()}. Qué votó cada sección, en diez elecciones"))
    if D.d.get("movilidad"):
        T = D.d["movilidad"]["totales"]["laborable"]
        temas.append(("movilidad", "/movilidad", "Idas y venidas", miles(T["salen"]), f"viajes salen de {D.M} cada día laborable. ¿Adónde?"))
    if "casas_pct" in D.d["ind"]:
        temas.append(("casas", "/casas", "Casas y calles", D.rango_corto("casas_pct"), "de las viviendas son casas, según la sección"))
    if D.d.get("nombres"):
        N = D.d["nombres"]
        temas.append(("nombres", "/nombres", "Nombres y apellidos", f"{N['nombres']['h'][0]['t']} y {N['nombres']['m'][0]['t']}",
                      f"los nombres más comunes de {D.M}, y los apellidos que son de aquí"))
    tarjetas_temas = "".join(
        f'<a class="caja tema" href="{href}" data-tema="{k}"><span class="tema-t">{icono(k, 22)}{t}</span><b>{escape(b_)}</b><span>{escape(s)}</span><span class="ir">Ver {t.lower()} →</span></a>'
        for k, href, t, b_, s in temas)
    secciones = "".join(
        f'<a class="caja tema" href="/seccion/{n}"><span class="tema-t">{icono("seccion", 22)}{escape(D.secc[n].get("nombre") or f"Sección {n}")}</span>'
        f'<span class="tema-sub">Sección {n}</span>'
        f'<span>{escape(D.f("poblacion", n))} habitantes · {escape(D.f("renta_persona", n))} por persona</span>'
        f'<span>{escape(", ".join(D.secc[n]["lugares"][:3]))}</span><span class="ir">Ver la sección →</span></a>'
        for n in D.ns)
    ano_pob = D.i(pob)["ano"]
    cuerpo = f"""<div class="hero" id="mapa">
  <div>
    <h1>{escape(D.M)} en {len(D.ns)} partes</h1>
    <p class="lead">El INE divide {escape(D.M)} en {len(D.ns)} secciones censales, de entre {D.f(pob, a)} y {D.f(pob, b)} habitantes en {ano_pob}. Sus datos cuentan lo que no se ve desde la calle: de qué vive la gente de cada parte del pueblo, qué ha estudiado, qué edad tiene y dónde nació.</p>
    <p class="lead">Escribe tu calle en el buscador de arriba para saber en qué sección vives, o pulsa una en el mapa.</p>
    <div class="azulejos" aria-hidden="true"></div>
  </div>
  {mapa(D, [], ir=True)}
</div>
{cien(D)}
<section id="temas">
  <h2>Por temas</h2>
  <p class="intro">Cada tema compara las {len(D.ns)} secciones entre sí y con {escape(D.M)} entero.</p>
  <div class="temas">{tarjetas_temas}</div>
</section>
<section id="secciones">
  <h2>Sección a sección</h2>
  <p class="intro">Todas las cifras de una sección en una página, con sus calles.</p>
  <div class="temas">{secciones}</div>
</section>"""
    return cuerpo


def cien(D):
    """Gines as 100 neighbours: 100 figures coloured by age, birthplace, activity or education (drawn by gente.js)."""
    temas = [("edad", "Edad"), ("nacimiento", "Dónde nacieron"), ("actividad", "Trabajo"), ("estudios", "Estudios")]
    botones = "".join(f'<button type="button" data-cien="{k}" aria-pressed="{"true" if i == 0 else "false"}">{t}</button>'
                      for i, (k, t) in enumerate(temas))
    opciones = f'<option value="{G}">{escape(D.M)} entero</option>' + "".join(
        f'<option value="{n}">{escape(D.titulo(n))}</option>' for n in D.ns)
    return f"""<section id="cien">
  <h2>Si {escape(D.M)} fuera 100 vecinos</h2>
  <p class="intro">Los {D.f("poblacion", G)} vecinos de {escape(D.M)}, en 100 figuras: cada una vale por unas {miles(round(D.val("poblacion", G) / 100))} personas. Cambia de tema o mira solo una sección.</p>
  <figure class="caja tarjeta ancha cien">
    <h3 class="cien-frase" aria-live="polite">{escape(D.M)} en 100 vecinos</h3>
    <div class="cien-mandos">
      <div class="cambiar" role="group" aria-label="Qué mirar">{botones}</div>
      <label class="cien-donde">Dónde <select id="cien-donde">{opciones}</select></label>
    </div>
    <p class="nota"></p>
    <div class="cien-cuerpo">
      <div class="lienzo" data-grafico="cien" data-tema="edad" data-donde="{G}"></div>
      <ul class="cien-leyenda"></ul>
    </div>
  </figure>
</section>"""


def renta(D):
    k = "renta_persona"
    a, b = D.extremos(k)
    A = D.i(k)["ano"]
    h1 = f"La renta por persona va {D.rango(k)}"
    lead = (f"Lo que ingresan los hogares de cada sección según el Atlas de renta del INE, hecho con los datos de Hacienda y "
            f"otros registros. Cifras de {A}, netas: después de impuestos y cotizaciones.")
    c = cifras([
        (D.f(k, G), f"renta neta media por persona en {D.M}"),
        (f"{decimal(D.val(k, b) / D.val(k, a))} veces", f"más en {D.nom(b)} que en {D.nom(a)}"),
        (D.rango_corto("bajo60"), "por debajo del 60 % de la mediana española"),
        (D.f("pensiones_renta", G), "de la renta son pensiones"),
    ])
    graficos = "".join([
        tarjeta(D, "barras", "renta_persona"), tarjeta(D, "barras", "renta_hogar"),
        tarjeta(D, "evolucion", "renta_persona", ancha=True),
        tarjeta(D, "barras", "bajo60"), tarjeta(D, "barras", "sobre200"),
        tarjeta(D, "pilas", "fuentes", ancha=True),
        tarjeta(D, "barras", "mediana_uc"), tarjeta(D, "barras", "bajo10000"),
        tarjeta(D, "barras", "gini"), tarjeta(D, "evolucion", "gini"),
    ])
    met = metodo([
        f"<strong>Fuente.</strong> El Atlas de Distribución de Renta de los Hogares del INE, que cruza el padrón con los datos de la Agencia Tributaria "
        f"y las haciendas forales. Se publica unos dos años después: el de {A} salió en otoño de {int(A) + 2}.",
        "<strong>Renta neta.</strong> Lo que queda después de pagar el IRPF y las cotizaciones a la Seguridad Social. La renta bruta, antes de pagarlos, "
        "es la que se reparte por fuentes (salarios, pensiones, prestaciones y otros ingresos).",
        "<strong>Por unidad de consumo.</strong> Para comparar hogares de distinto tamaño, el primer adulto cuenta 1, cada persona de 14 años o más 0,5 "
        "y cada menor de 14 0,3 (la escala de la OCDE modificada). La renta del hogar se divide entre esas unidades.",
        "<strong>Por debajo del 60 % de la mediana.</strong> La parte de la población cuya renta por unidad de consumo no llega al 60 % de la mediana de "
        "toda España. Desde el Atlas de 2023 esa mediana es la de toda España; antes era la de las comunidades de régimen fiscal común. Por ese cambio "
        "aquí no se compara con años anteriores.",
        "<strong>Índice de Gini.</strong> Mide la desigualdad dentro de cada sección: 0 si todos tuvieran la misma renta, 100 si uno solo la tuviera toda. "
        "No compara una sección con otra.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Renta', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["renta_persona", "renta_hogar", "mediana_uc", "bajo60", "sobre200", "gini"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">{escape(evolucion_texto(D, k, "la renta por persona"))}</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


def trabajo(D):
    k = "paro"
    C = D.i(k)["ano"]
    h1 = f"El paro va {D.rango(k)}"
    lead = (f"Quién trabaja, quién está en paro y en qué trabaja, según el censo anual del INE. El censo se hace con registros administrativos, "
            f"no con una encuesta. Cifras de {C}.")
    c = cifras([
        (miles(D.i(k)["n"][G]), f"personas en paro en {D.M}: el {D.f(k, G)} de quienes trabajan o buscan trabajo"),
        (D.f("ocupados", G), "de los mayores de 16 años trabaja"),
        (D.f("cuenta_propia", G), "de quienes trabajan lo hacen por cuenta propia"),
        (D.rango_corto("directivos"), "son directivos, profesionales o técnicos, según la sección"),
    ])
    graficos = "".join([
        tarjeta(D, "barras", "paro"), tarjeta(D, "evolucion", "paro"),
        tarjeta(D, "pilas", "actividad", ancha=True),
        tarjeta(D, "barras", "ocupados"), tarjeta(D, "barras", "pensionistas"),
        tarjeta(D, "pilas", "ocupacion", ancha=True),
        tarjeta(D, "barras", "directivos"), tarjeta(D, "barras", "cuenta_propia"),
        tarjeta(D, "pilas", "rama", ancha=True),
    ])
    met = metodo([
        f"<strong>Fuente.</strong> El censo anual de población del INE, que desde 2021 se hace cada año con registros administrativos (padrón, Seguridad "
        f"Social, prestaciones, pensiones…) en lugar de con cuestionarios. Las cifras de trabajo llegan hasta {C}.",
        "<strong>Paro.</strong> Parados entre la suma de ocupados y parados de 16 años o más. Sale de los registros, así que no es la tasa de paro de la "
        "Encuesta de Población Activa (EPA) ni el paro registrado del SEPE, y no se puede comparar con ellas.",
        "<strong>Qué hace la gente.</strong> Cada persona de 16 años o más está en un solo grupo: trabaja, en paro, cobra una pensión de jubilación o "
        "incapacidad, estudia u otra situación (por ejemplo, quien se dedica a su casa).",
        "<strong>Sector y tipo de trabajo.</strong> Solo entre quienes trabajan. Los tipos de trabajo agrupan la Clasificación Nacional de Ocupaciones: "
        "directivos, profesionales y técnicos; trabajadores cualificados, oficios y operarios; y ocupaciones elementales.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Trabajo', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["paro", "ocupados", "pensionistas", "cuenta_propia", "directivos"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">{escape(evolucion_texto(D, k, "el paro"))}</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


def estudios(D):
    k = "superior"
    C = D.i(k)["ano"]
    h1 = f"Los estudios superiores van {D.rango(k)}"
    lead = f"Hasta dónde llegó en los estudios la gente de 15 años o más de cada sección, según el censo anual del INE. Cifras de {C}."
    c = cifras([
        (miles(D.i(k)["n"][G]), f"vecinos con estudios superiores: el {D.f(k, G)} de los mayores de 15 años"),
        (D.rango_corto(k), "según la sección"),
        (D.f("primaria", G), "llegó como mucho a primaria"),
    ])
    graficos = "".join([
        tarjeta(D, "barras", "superior"), tarjeta(D, "barras", "primaria"),
        tarjeta(D, "pilas", "estudios", ancha=True),
        tarjeta(D, "evolucion", "superior", ancha=True),
    ])
    met = metodo([
        "<strong>Fuente.</strong> El censo anual de población del INE, hecho con registros administrativos (entre ellos, los títulos del Ministerio de "
        "Educación y de las universidades).",
        "<strong>Niveles.</strong> Superiores: grados y licenciaturas universitarias, máster, doctorado y FP de grado superior. Bachillerato o FP de grado "
        "medio: la segunda etapa de secundaria. ESO o similar: la primera etapa de secundaria. Primaria o menos: hasta la primaria, incluido quien no "
        "terminó ningún estudio.",
        "<strong>Quién cuenta.</strong> Toda la población de 15 años o más, también quien aún está estudiando: una sección con muchos jóvenes tiene más "
        "gente que todavía no ha terminado.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Estudios', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["superior", "primaria"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">{escape(evolucion_texto(D, k, "la parte con estudios superiores"))}</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


def edad(D):
    k = "edad_media"
    A = D.i(k)["ano"]
    P = D.d["pir"]["ano"]
    h1 = f"La edad media va {D.rango(k)}"
    lead = (f"Cuánta gente vive en cada sección, qué edad tiene y cómo son sus hogares. La edad media y los hogares son del Atlas de renta del INE "
            f"({A}); los habitantes y la pirámide, del censo anual ({P}).")
    c = cifras([
        (D.f("poblacion", G), f"habitantes en {D.M} ({D.i('poblacion')['ano']})"),
        (D.f(k, G), "de edad media"),
        (D.f("mayores", G), "tiene 65 años o más"),
        (D.f("solos", G), "de los hogares son de una sola persona"),
    ])
    graficos = "".join([
        tarjeta(D, "piramide", "pir", ancha=True, titulo="Pirámide de edad"),
        tarjeta(D, "barras", "edad_media"), tarjeta(D, "barras", "poblacion"),
        tarjeta(D, "barras", "menores"), tarjeta(D, "barras", "mayores"),
        tarjeta(D, "barras", "tam_hogar"), tarjeta(D, "barras", "solos"),
        tarjeta(D, "evolucion", "mayores", ancha=True),
    ])
    met = metodo([
        f"<strong>Fuentes.</strong> La edad media, los menores, los mayores y los hogares salen de los indicadores demográficos del Atlas de renta del INE "
        f"({A}). Los habitantes y la pirámide, del censo anual de población ({P}), que cuenta a quien vive en cada sección a 1 de enero. Por eso los "
        f"habitantes del censo y los del Atlas no coinciden del todo.",
        "<strong>Pirámide.</strong> Cada barra es la parte de la población de la sección que tiene esa edad y ese sexo, en grupos de cinco años; los de 85 "
        f"años o más, juntos. La línea marca la pirámide de {escape(D.M)} entero, para comparar.",
        "<strong>Hogares.</strong> Un hogar es la gente que vive en la misma vivienda. Los de una sola persona son, sobre todo, de gente mayor o joven que "
        "vive sola.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Edad y hogares', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["edad_media", "mayores", "menores", "solos", "tam_hogar", "poblacion"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">{escape(evolucion_texto(D, "mayores", "la parte de mayores de 65"))}</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


def origen(D):
    C = D.d["comp"]["nacimiento"]
    v = C["v"][G]
    partes = C["partes"]
    aqui = partes[0]
    mayor = max(partes, key=lambda p: v[p["k"]] or 0)
    h1 = f"El {decimal(v[aqui['k']])} % de los vecinos nació en {D.M}"
    if mayor is not aqui:
        h1 += f"; el {decimal(v[mayor['k']])} %, {mayor['t'][0].lower() + mayor['t'][1:]}"
    lead = f"Dónde nació la gente que vive en cada sección y qué nacionalidad tiene, según el censo anual del INE. Cifras de {C['ano']}."
    c = cifras([
        (D.rango_corto("nacidos_aqui"), f"nacidos en {D.M}, según la sección"),
        (miles(D.i("nacidos_aqui")["n"][G]), f"vecinos nacieron en {D.M}"),
        (miles(D.i("nacidos_fuera")["n"][G]), f"nacieron en el extranjero: el {D.f('nacidos_fuera', G)}"),
        (miles(D.i("extranjeros")["n"][G]), f"tienen nacionalidad extranjera: el {D.f('extranjeros', G)}"),
    ])
    graficos = "".join([
        tarjeta(D, "pilas", "nacimiento", ancha=True),
        tarjeta(D, "barras", "nacidos_aqui"), tarjeta(D, "barras", "nacidos_fuera"),
        tarjeta(D, "barras", "extranjeros"), tarjeta(D, "evolucion", "nacidos_aqui"),
    ])
    met = metodo([
        "<strong>Fuente.</strong> El censo anual de población del INE, que toma el lugar de nacimiento y la nacionalidad del padrón.",
        f"<strong>Dónde nacieron.</strong> Se compara el lugar de nacimiento con el de residencia: en {escape(D.M)}, en otro pueblo de la misma provincia "
        "(también la capital), en otra provincia de la misma comunidad, en otra comunidad o en el extranjero. Quien nació en el hospital de otro pueblo "
        "cuenta como nacido allí, aunque su familia viviera aquí: por eso los nacidos en el propio pueblo suelen ser pocos en los pueblos sin hospital.",
        "<strong>Nacidos en el extranjero y extranjeros.</strong> No son lo mismo: muchos nacidos fuera tienen nacionalidad española, y algunos "
        "extranjeros nacieron en España.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Origen', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["nacidos_aqui", "nacidos_fuera", "extranjeros"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">{escape(evolucion_texto(D, "nacidos_aqui", "la parte de nacidos en el pueblo"))}</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


GRUPOS_FICHA = [
    ("renta", "Renta", ["renta_persona", "renta_hogar", "mediana_uc", "bajo60", "sobre200", "gini", "pensiones_renta"]),
    ("trabajo", "Trabajo", ["paro", "ocupados", "pensionistas", "cuenta_propia", "directivos"]),
    ("estudios", "Estudios", ["superior", "primaria"]),
    ("edad", "Edad y hogares", ["poblacion", "edad_media", "menores", "mayores", "tam_hogar", "solos"]),
    ("origen", "Origen", ["nacidos_aqui", "nacidos_fuera", "extranjeros"]),
    ("casas", "Casas y calles", ["viviendas", "casas_pct", "antes1980", "m2_vivienda", "piscinas_casas", "sombra", "arboles", "ruido", "calor"]),
]


def diferencia(D, k, n):
    v, g = D.val(k, n), D.val(k, G)
    u = D.i(k)["u"]
    if v is None or g is None:
        return ""
    if u == "num":
        return f"{decimal(100 * v / g)} % de {D.M}"
    d = v - g
    if abs(d) < 0.03 * abs(g) or (u == "pct" and abs(d) < 0.5):
        return f"como {D.M}"
    if u == "pct":
        mag = f"{decimal(abs(d))} punto{'s' if round(abs(d), 1) != 1 else ''}"
    else:
        mag = fmt(abs(d), u)
    return f"{mag} {'más' if d > 0 else 'menos'}"


def cuantos(D, k, u):
    t = D.n(k, u)
    return f'<br><span class="difer">{escape(t)}</span>' if t else ""


def seccion(D, n):
    s = D.secc[n]
    filas = []
    for tema, nombre, claves in GRUPOS_FICHA:
        claves = [k for k in claves if k in D.d["ind"]]
        if not claves:
            continue
        href = next(h for k, h, _ in TEMAS if k == tema)
        filas.append(f'<tr class="grupo"><th colspan="4" scope="colgroup">{nombre}<a href="{href}">Ver el tema →</a></th></tr>')
        for k in claves:
            d = D.i(k)
            filas.append(f'<tr><th scope="row">{escape(d["t"])}' + (f' <span class="difer">({d["ano"]})</span>' if d["ano"] else "") + '</th>'
                         f'<td class="n"><b>{escape(D.f(k, n))}</b>{cuantos(D, k, n)}</td><td class="n">{escape(D.f(k, G))}{cuantos(D, k, G)}</td>'
                         f'<td class="difer">{escape(diferencia(D, k, n))}</td></tr>')
    calles = "".join(f"<li>{escape(c)}</li>" for c in s["calles"])
    anterior = f'<a href="/seccion/{n - 1}">← Sección {n - 1}</a>' if n - 1 in D.secc else "<span></span>"
    siguiente = f'<a href="/seccion/{n + 1}">Sección {n + 1} →</a>' if n + 1 in D.secc else "<span></span>"
    lugares = (f"Por aquí: {', '.join(s['lugares'])} y {s['num_lugares'] - len(s['lugares'])} lugares más." if s["lugares"] else "")
    barrios = s.get("barrios") or []
    en = f"Sección {n} del INE, con {', '.join(barrios[:-1]) + ' y ' + barrios[-1] if len(barrios) > 1 else barrios[0]}. " if barrios else ""
    lead = f"{escape(en)}{D.f('poblacion', n)} habitantes ({D.i('poblacion')['ano']}). {escape(lugares)}"
    c = cifras([
        (D.f("renta_persona", n), f"renta por persona ({D.f('renta_persona', G)} en {D.M})"),
        (D.f("paro", n), f"de paro ({D.f('paro', G)} en {D.M})"),
        (D.f("superior", n), f"con estudios superiores ({D.f('superior', G)})"),
        (D.f("edad_media", n), f"de edad media ({D.f('edad_media', G)})"),
    ])
    graficos = "".join([
        tarjeta(D, "piramide", "pir", titulo=f"Pirámide de edad de {D.nom(n)}", solo=n),
        tarjeta(D, "pilas", "fuentes", solo=n),
        tarjeta(D, "pilas", "actividad", solo=n),
        tarjeta(D, "pilas", "estudios", solo=n),
        tarjeta(D, "pilas", "nacimiento", solo=n),
        tarjeta(D, "pilas", "ocupacion", solo=n),
    ])
    return f"""<p class="antetitulo"><a href="/#secciones">Secciones</a> · Sección {n} · {escape(s["id"])}</p>
<div class="hero">
  <div>
    <h1>{escape(D.secc[n].get("nombre") or f"Sección {n}")}</h1>
    <p class="lead">{lead}</p>
    <p class="encontrada" id="encontrada" role="status" hidden></p>
    <p><button type="button" class="v2-pill-claro" id="es-mia" aria-pressed="false">Es mi sección</button></p>
    {c}
  </div>
  {mapa(D, [], ir=True, solo=n, titulo=f"Dónde está {D.nom(n)}")}
</div>
<section>
  <h2>Todas las cifras</h2>
  <p class="intro">Cada cifra de {escape(D.nom(n))} junto a la de {escape(D.M)} entero. Entre paréntesis, el año de cada dato.</p>
  <div class="caja scroll"><table class="ficha-datos">
    <thead><tr><th scope="col">Cifra</th><th scope="col" class="n">Sección {n}</th><th scope="col" class="n">{escape(D.M)}</th><th scope="col">Diferencia</th></tr></thead>
    <tbody>{"".join(filas)}</tbody>
  </table></div>
</section>{fuentes_casas(D)}{fuentes_movilidad(D)}{fuentes_elecciones(D)}{fuentes_nombres(D)}
<section>
  <h2>Cómo es por dentro</h2>
  <div class="tarjetas">{graficos}</div>
</section>
<section>
  <h2>Sus calles y lugares</h2>
  <p class="intro">Del Callejero de Gines. Cada calle está en la sección por la que pasa la mayor parte de su recorrido: una calle larga puede
  cruzar a otra sección.</p>
  <div class="caja texto"><ul class="calles">{calles}</ul></div>
  <nav class="navsecc" aria-label="Otras secciones">{anterior}{siguiente}</nav>
</section>"""


# ----- names and surnames (IECA and INE; only in Andalusian towns) -----

def pct_mil(pm):
    """Per mil to a percentage as the pages write it: 35.14 ‰ → '3,5 %'."""
    return f"{decimal(pm / 10)} %"


def uno_de_cada(pm):
    return f"1 de cada {miles(round(1000 / pm))}"


def locales(N, minimo=3):
    """Surnames far more common in the town than in its province: (surname, times more common), most local first."""
    con = [a for a in N["apellidos"]["cualquiera"] if a.get("pm_prov") and a.get("n")]
    return sorted(((a, a["pm"] / a["pm_prov"]) for a in con if a["pm"] / a["pm_prov"] >= minimo), key=lambda x: -x[1])


def ranking(items, cuantos, quien):
    """A list with bars: name, share and how many people. items: dicts with t, pm and n."""
    items = items[:cuantos]
    tope = max(x["pm"] for x in items)
    filas = "".join(
        f'<li><span class="r-i">{i}</span><span class="r-t">{escape(x["t"])}</span>'
        f'<span class="r-b" aria-hidden="true"><i style="width:{100 * x["pm"] / tope:.1f}%"></i></span>'
        f'<span class="r-v">{pct_mil(x["pm"])}' + (f'<small>{miles(x["n"])} {quien}</small>' if x.get("n") else "") + '</span></li>'
        for i, x in enumerate(items, 1))
    return f'<ol class="ranking">{filas}</ol>'


MESES = ["enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]


def fecha(dma):
    """'01/01/2026' → '1 de enero de 2026'."""
    d, m, a = dma.split("/")
    return f"{int(d)} de {MESES[int(m) - 1]} de {a}"


def nota_ieca(N):
    return (f'IECA, Estadística de nombres y apellidos de los andaluces, a {fecha(N["ieca"]["fecha"])} · '
            f'<a href="{escape(N["ieca"]["pagina"])}">Junta de Andalucía</a>')


def nota_ine(N):
    return (f'INE, nombres más frecuentes por fecha de nacimiento, censo a {fecha(N["ine"]["fecha"])} · '
            f'<a href="{escape(N["ine"]["pagina"])}">INE</a>')


DIAS_SEMANA = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]
GRUPOS_MOV = {"laborable": "Día laborable", "sabado": "Sábado", "domingo": "Domingo", "verano": "Laborable de agosto"}


def fecha_iso(d, con_dia=False):
    from datetime import date
    x = date.fromisoformat(d)
    t = f"{x.day} de {MESES[x.month - 1]}"
    return (DIAS_SEMANA[x.weekday()] + " " if con_dia else "") + t


def dias_texto(ds):
    """'14, 15 y 16 de octubre de 2025'."""
    from datetime import date
    xs = [date.fromisoformat(d) for d in ds]
    if len({(x.month, x.year) for x in xs}) == 1:
        nums = [str(x.day) for x in xs]
        return (", ".join(nums[:-1]) + " y " + nums[-1] if len(nums) > 1 else nums[0]) + f" de {MESES[xs[0].month - 1]} de {xs[0].year}"
    return ", ".join(fecha_iso(d) for d in ds) + f" de {xs[-1].year}"


def ranking_mov(r, quien="viajes"):
    """A list of places with bars: trips a day and their share."""
    tope = max(x["v"] for x in r["lista"])
    filas = "".join(
        f'<li><span class="r-i">{i}</span><span class="r-t">{escape(x["t"])}</span>'
        f'<span class="r-b" aria-hidden="true"><i style="width:{100 * x["v"] / tope:.1f}%"></i></span>'
        f'<span class="r-v">{decimal(x["pct"], 0)} %<small>unos {miles(x["v"])} {quien}</small></span></li>'
        for i, x in enumerate(r["lista"], 1))
    if r["otros"]:
        filas += (f'<li class="r-otros"><span class="r-i"></span><span class="r-t">Otros sitios</span><span class="r-b"></span>'
                  f'<span class="r-v">{decimal(r["otros_pct"], 0)} %<small>unos {miles(r["otros"])} {quien}</small></span></li>')
    return f'<ol class="ranking">{filas}</ol>'


def horas_texto(V):
    """'Un día laborable, la hora con más salidas es de 7 a 8 y la de más llegadas, de 14 a 15.' From the data."""
    h = V["horas"]["laborable"]
    s = max(range(24), key=lambda i: h["salen"][i])
    e = max(range(24), key=lambda i: h["entran"][i])
    return f"Un día laborable, la hora con más salidas es de {s} a {s + 1} y la de más llegadas, de {e} a {e + 1}."


def ano_texto(A, M):
    """What stands out in the year, from the data: the quietest working month against the busiest, the oddest day."""
    from datetime import date
    meses = A["meses"]
    lo, hi = min(meses, key=lambda m: m["salen"]), max(meses, key=lambda m: m["salen"])
    nombre_mes = lambda m: MESES[int(m["mes"][5:]) - 1]
    menos = min(A["dias"], key=lambda d: d[5])
    x = date.fromisoformat(menos[0])
    fest = A["festivos"].get(menos[0])
    return (f"Entre semana, el mes más tranquilo es {nombre_mes(lo)}: salen unos {miles(lo['salen'])} viajes al día, un "
            f"{round(100 * (1 - lo['salen'] / hi['salen']))} % menos que en {nombre_mes(hi)}, el de más. El día más raro del año fue el "
            f"{DIAS_SEMANA[x.weekday()]} {x.day} de {MESES[x.month - 1]} de {x.year}{' (' + fest + ')' if fest else ''}: "
            f"un {-menos[5]} % menos viajes que un {DIAS_SEMANA[x.weekday()]} normal.")


def dias_raros(A, cuantos=8, mas=False):
    """The days furthest from the usual day of their weekday: below it, or above it with mas."""
    from datetime import date
    filas = ""
    for d in sorted(A["dias"], key=lambda d: -d[5] if mas else d[5])[:cuantos]:
        x = date.fromisoformat(d[0])
        fest = A["festivos"].get(d[0])
        filas += (f'<li><span class="r-t">{DIAS_SEMANA[x.weekday()].capitalize()} {x.day} de {MESES[x.month - 1]} de {x.year}'
                  f'{"<small>" + escape(fest) + "</small>" if fest else ""}</span>'
                  f'<span class="r-v">{("+" if d[5] > 0 else "") + str(d[5]).replace("-", "−")} %<small>unos {miles(d[1])} viajes</small></span></li>')
    return f'<ol class="ranking raros">{filas}</ol>'


def meses_lista(A):
    """Each month against the typical month (the median of all): a bar left when quieter, right when busier."""
    from statistics import median
    med = median(m["salen"] for m in A["meses"])
    rel = [100 * (m["salen"] / med - 1) for m in A["meses"]]
    tope = max(abs(r) for r in rel) or 1
    filas = []
    for m, r in zip(A["meses"], rel):
        ancho = 50 * abs(r) / tope
        lado = f"left:50%;width:{ancho:.1f}%" if r >= 0 else f"right:50%;width:{ancho:.1f}%"
        signo = "+" if r >= 0.5 else "−" if r <= -0.5 else "±"
        filas.append(
            f'<li><span class="r-i"></span><span class="r-t">{MESES[int(m["mes"][5:]) - 1].capitalize()} de {m["mes"][:4]}</span>'
            f'<span class="r-b div" aria-hidden="true"><i class="{"mas" if r >= 0 else "menos"}" style="{lado}"></i></span>'
            f'<span class="r-v">{miles(m["salen"])}<small>{signo}{decimal(abs(r), 0)} % · {m["n"]} días</small></span></li>')
    return (f'<p class="nota">La barra, frente a un mes típico (la mediana de los {len(rel)}: unos {miles(int(round(med, -1)))} viajes): '
            f'a la izquierda, menos viajes; a la derecha, más.</p><ol class="ranking meses">{"".join(filas)}</ol>')


def seccion_ano(D):
    A = D.d.get("movilidad_anual")
    if not A:
        return ""
    M = D.M
    nota = f'Ministerio de Transportes, estudio de movilidad con big data · <a href="{escape(A["pagina"])}">datos abiertos</a>'
    periodo = f"de {fecha_iso(A['desde'])} de {A['desde'][:4]} a {fecha_iso(A['hasta'])} de {A['hasta'][:4]}"
    sp = A.get("sin_publicar") or []
    sin = (f'<p class="nota">Los cuadros vacíos son días que el ministerio no publicó: '
           f'{escape(", ".join(fecha_iso(d) + " de " + d[:4] for d in sp))}.</p>') if sp else ""
    return f"""
<section id="ano">
  <h2>Un año, día a día</h2>
  <p class="intro">{escape(ano_texto(A, M))}</p>
  <figure class="caja tarjeta ancha">
    <h3>Viajes que salen de {escape(M)} cada día, {escape(periodo)}</h3>
    <p class="nota">Cada cuadro es un día. El color dice cuánto se aparta de un día normal de la misma semana (la mediana de todos los
    lunes, de todos los martes…). Pasa por encima para ver la cifra. {nota}</p>
    <div class="lienzo calendario" data-grafico="calendario"></div>
    <ul class="leyenda"></ul>
  </figure>
  <div class="tarjetas" style="margin-top:16px">
    <figure class="caja tarjeta"><h3>Entre semana, mes a mes</h3><p class="nota">Viajes que salen de {escape(M)} un martes, miércoles o jueves, de media, sin contar festivos. {nota}</p>{meses_lista(A)}</figure>
    <figure class="caja tarjeta"><h3>Los días más tranquilos</h3><p class="nota">Los días con menos viajes frente a un día normal de la misma semana. {nota}</p>{dias_raros(A)}</figure>
    <figure class="caja tarjeta"><h3>Los días con más movimiento</h3><p class="nota">Los días con más viajes frente a un día normal de la misma semana. {nota}</p>{dias_raros(A, 5, mas=True)}</figure>
  </div>
  {sin}<p class="nota">Estos días son del método anterior del ministerio y no se pueden comparar con las cifras de arriba, que son del actual.</p>
</section>"""


def movilidad(D):
    V = D.d["movilidad"]
    M = D.M
    T = V["totales"]
    L, Gr = T["laborable"], V["grupos"]
    tf, tv = V["trabajo_fuera"], V["trabajo_vienen"]
    primero = tf["lista"][0]
    pob = D.val("poblacion", G)
    nota = f'Ministerio de Transportes, estudio de movilidad con big data · <a href="{escape(V["pagina"])}">datos abiertos</a>'
    lab = dias_texto(Gr["laborable"])
    h1 = f"Cada día laborable salen de {M} unos {miles(L['salen'])} viajes"
    lead = (f"Y entran otros tantos, para un pueblo de {miles(round(pob))} vecinos. Adónde va la gente, a qué hora y de dónde viene quien "
            f"viene, según los datos de teléfonos móviles del Ministerio de Transportes. El día laborable es la media del martes, el miércoles y el "
            f"jueves {lab}.")
    cambio = lambda g: round(100 * (T[g]["salen"] - L["salen"]) / L["salen"])
    cif = [
        (f"{miles(L['salen'])}", f"viajes salen de {M} un día laborable, y {miles(L['entran'])} entran"),
        (f"{decimal(primero['pct'], 0)} %", f"de los que salen de casa al trabajo o a estudiar van a {primero['t']}"),
        (f"{miles(V['trabajo_dentro'])}", f"van de casa al trabajo o a estudiar sin salir de {M}"),
    ]
    if "domingo" in T:
        cif.append((f"{-cambio('domingo')} % menos" if cambio("domingo") < 0 else f"{cambio('domingo')} % más", "viajes salen el domingo que un día laborable"))
    filas_dias = "".join(
        f'<tr><th scope="row">{GRUPOS_MOV[g]}<br><span class="difer">{escape(dias_texto(Gr[g]) if g != "laborable" else "media de " + lab)}</span></th>'
        f'<td class="n"><b>{miles(T[g]["salen"])}</b></td><td class="n">{miles(T[g]["entran"])}</td><td class="n">{miles(T[g]["dentro"])}</td>'
        f'<td class="difer">{"" if g == "laborable" else (str(cambio(g)) + " % que un laborable").replace("-", "−")}</td></tr>'
        for g in GRUPOS_MOV if g in T)
    botones = "".join(f'<button type="button" data-grupo="{g}" aria-pressed="{"true" if g == "laborable" else "false"}">{GRUPOS_MOV[g]}</button>'
                      for g in GRUPOS_MOV if g in V["horas"])
    domingo = ""
    if V.get("domingo"):
        domingo = f"""<figure class="caja tarjeta"><h3>Adónde van el domingo</h3><p class="nota">Todos los viajes que salen de {escape(M)} el {escape(fecha_iso(Gr["domingo"][0], True))}, por destino. {nota}</p>{ranking_mov(V["domingo"])}</figure>"""
    met = metodo([
        "<strong>Fuente.</strong> El estudio de movilidad con big data del Ministerio de Transportes y Movilidad Sostenible, hecho con los registros "
        "de los teléfonos móviles de un operador y llevado al total de la población. Son estimaciones, no recuentos: aquí se redondean a la centena "
        "los totales y a la decena el resto.",
        "<strong>Qué es un viaje.</strong> Un desplazamiento de más de 500 metros entre dos sitios donde alguien se queda un rato. Los paseos cortos "
        "dentro del pueblo no cuentan. Un viaje que sale de " + escape(M) + " lo puede hacer un vecino o alguien que estaba de visita y vuelve a su casa.",
        "<strong>Casa, trabajo o estudios.</strong> El ministerio deduce qué hace cada uno en cada sitio por dónde pasa la noche y dónde está "
        "las mañanas laborables, una y otra vez. Un viaje de casa al trabajo o a estudiar es el que empieza donde esa persona duerme y acaba donde "
        "pasa las mañanas.",
        f"<strong>Qué días.</strong> Solo los del método actual del ministerio, desde el 1 de julio de 2025 (cambió la forma de filtrar la muestra y "
        f"la serie no es comparable con la de antes). De su última semana completa, la media de martes a jueves ({lab}) es el día laborable, como "
        f"se hace en los estudios de movilidad; el sábado y el domingo, aparte. Agosto, con los laborables que publica: {dias_texto(Gr['verano'])}."
        if Gr.get("verano") else "",
        f"<strong>Zonas.</strong> {escape(M)} es una zona propia en el estudio. Los pueblos pequeños van agrupados («y pueblos cercanos»).",
        (f"<strong>Un año, día a día.</strong> Desde julio de 2025 el ministerio solo publica algunas semanas sueltas. Con el método "
         f"anterior publicaba todos los días, hasta el 30 de junio de 2025: el año de julio de 2024 a junio de 2025 sale de esos días, "
         f"cada uno comparado con la mediana de su día de la semana en ese año. Los festivos que se señalan son los nacionales, el Día "
         f"de Andalucía y la Semana Santa.") if D.d.get("movilidad_anual") else "",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Idas y venidas', h1, lead) + cifras(cif) + f"""
<section>
  <h2>A qué hora</h2>
  <p class="intro">Viajes que salen de {escape(M)} y que llegan, hora a hora. {escape(horas_texto(V))}</p>
  <figure class="caja tarjeta ancha">
    <h3>Viajes por hora</h3>
    <div class="cambiar" role="group" aria-label="Qué día">{botones}</div>
    <p class="nota">Por la hora en que empieza el viaje. {nota}</p>
    <div class="lienzo" data-grafico="horas" data-grupo="laborable"></div>
    <ul class="leyenda"></ul>
  </figure>
</section>
<section>
  <h2>A trabajar o a estudiar</h2>
  <p class="intro">Viajes de casa al trabajo o a estudiar en un día laborable: unos {miles(tf["total"])} salen de {escape(M)}, unos {miles(tv["total"])} llegan, y unos {miles(V["trabajo_dentro"])} se quedan dentro.</p>
  <div class="tarjetas">
    <figure class="caja tarjeta"><h3>Adónde van los de {escape(M)}</h3><p class="nota">Viajes que salen de casa en {escape(M)} hacia el trabajo o los estudios fuera. {nota}</p>{ranking_mov(tf)}</figure>
    <figure class="caja tarjeta"><h3>De dónde vienen a {escape(M)}</h3><p class="nota">Viajes de casa, fuera de {escape(M)}, al trabajo o los estudios en {escape(M)}. {nota}</p>{ranking_mov(tv)}</figure>
  </div>
</section>
<section>
  <h2>Entre semana, el fin de semana y en verano</h2>
  <div class="caja scroll"><table class="ficha-datos">
    <thead><tr><th scope="col">Día</th><th scope="col" class="n">Salen</th><th scope="col" class="n">Entran</th><th scope="col" class="n">Dentro de {escape(M)}</th><th scope="col"></th></tr></thead>
    <tbody>{filas_dias}</tbody>
  </table></div>
  <div class="tarjetas" style="margin-top:16px">
    {domingo}
    <figure class="caja tarjeta"><h3>Lejos: a más de 50 km</h3><p class="nota">Viajes que salen de {escape(M)} un día laborable hacia sitios a más de 50 km: unos {miles(V["lejos"]["total"])} al día. {nota}</p>{ranking_mov(V["lejos"])}</figure>
  </div>
</section>
{seccion_ano(D)}
{met}"""


def unidas_texto(L):
    """' En las generales 2026 la sección 8, nueva, cuenta dentro de la 2, de la que salió: …' From the data, or ''."""
    con = [e for e in L if e.get("unidas")]
    if not con:
        return ""
    pares = sorted({(n, v) for e in con for n, v in e["unidas"].items()})
    que = " y ".join(f"la sección {n} cuenta dentro de la {v}" for n, v in pares)
    cuando = " y ".join(e["t"].replace("Generales", "las generales").replace("Municipales", "las municipales").replace("Europeas", "las europeas")
                        for e in con)
    return (f" En {cuando}, {que}: el INE la creó partiendo aquella en dos, y juntas son la sección de antes. Así se pueden "
            f"comparar todas las elecciones en el mismo mapa.")


def elecciones(D):
    E = D.d["elecciones"]
    L, M = E["lista"], D.M
    ug = [e for e in L if e["tipo"] == "generales"][-1]
    um = [e for e in L if e["tipo"] == "municipales"][-1]
    G = ug["secc"]["gines"]
    nombre = lambda e: e["t"].replace("Generales", "generales").replace("Municipales", "municipales").replace("Europeas", "europeas")  # noqa: E731
    h1 = f"En las {nombre(ug)} votó el {decimal(G['part'], 1)} % de {M}"
    lead = (f"Lo que votó {escape(M)} en las elecciones generales, municipales y europeas desde 2015, sección a sección: los resultados "
            f"oficiales de cada mesa electoral, del Ministerio del Interior, sumados por sección censal.")
    parts = [ug["secc"][str(n)]["part"] for n in D.ns]
    primero = next(p for p in ug["partidos"] if p["k"] not in ("otras", "blanco"))
    cif = [(f"{decimal(min(parts), 0)}–{decimal(max(parts), 0)} %", f"votó en las {nombre(ug)}, según la sección"),
           (f"{decimal(G['p'][primero['k']], 1)} %", f"de los votos válidos fueron a {primero['s']} en las {nombre(ug)}, el más votado")]
    if um.get("concejales"):
        k, n = max(um["concejales"].items(), key=lambda x: x[1])
        sig = next((p["s"] for p in um["partidos"] if p["k"] == k), k)
        cif.append((f"{n} de {um['escanos']}", f"concejales de {sig} en las {nombre(um)}"))
    baja = min(L, key=lambda e: e["secc"]["gines"]["part"])
    cif.append((f"{decimal(baja['secc']['gines']['part'], 1)} %", f"votó en las {nombre(baja)}, la participación más baja de estas {len(L)}"))
    grupos = {}
    for e in L:
        grupos.setdefault(e["tipo"], []).append(e)
    botones = "".join(
        f'<div class="grupo-el"><span>{t.capitalize()}</span><div class="cambiar" role="group" aria-label="Elecciones {t}">'
        + "".join(f'<button type="button" data-eleccion="{e["id"]}" aria-pressed="{"true" if e is ug else "false"}">{escape(e["t"].split(" ", 1)[1])}</button>' for e in es)
        + "</div></div>" for t, es in grupos.items())
    avisos = [f"{e['t']}: {a}" for e in L for a in e["avisos"]]
    nota = f'Ministerio del Interior, resultados por mesa · <a href="{escape(E["pagina"])}">infoelectoral</a>'
    met = metodo([
        "<strong>Fuente.</strong> Los resultados oficiales de cada mesa electoral que publica el Ministerio del Interior (infoelectoral). Cada mesa "
        "pertenece a una sección censal: sumando las mesas de una sección salen sus resultados.",
        "<strong>Porcentajes.</strong> Sobre los votos válidos, que incluyen el voto en blanco, como en los resultados oficiales. La participación es "
        "votantes entre censo. Las candidaturas con menos del 1 % en todo el pueblo van juntas en «Otras» (sus nombres están al pasar por encima).",
        "<strong>Quién no está.</strong> El voto de los residentes en el extranjero (CERA) no pertenece a ninguna mesa, y en las generales y europeas "
        "se cuenta aparte, como en los totales municipales del propio ministerio. Las elecciones autonómicas no están en infoelectoral.",
        "<strong>Secciones.</strong> Gines tiene las mismas siete secciones en todas estas elecciones. Desde 2019 sus límites son exactamente los del "
        "mapa; en 2015 y 2016 eran casi iguales (ninguna cambia más de un 3 % de superficie)." + unidas_texto(L),
        "<strong>Concejales.</strong> En las municipales, los que dio el reparto oficial en el pueblo entero; no se reparten por sección.",
        ("<strong>Erratas de la fuente.</strong> En las generales de 2015 los votos de las candidaturas suman, en casi todas las mesas, uno o dos más "
         "que el total de «votos a candidaturas» que da la misma mesa; los totales del municipio del ministerio usan los de las candidaturas, "
         "y aquí también.") if avisos else "",
        "<strong>Sin opiniones.</strong> La página dice qué se votó y dónde; no explica por qué ni pone etiquetas a los barrios.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Elecciones', h1, lead) + cifras(cif) + f"""
<section id="votos">
  <h2>Una elección, sección a sección</h2>
  <p class="intro">Elige una elección: qué votó {escape(M)} entero y cada una de sus secciones.</p>
  <div class="caja votos" data-eleccion="{ug["id"]}">
    <div class="elegir-el">{botones}</div>
    <div class="v-cabeza"></div>
    <div class="tarjetas v-tarjetas">
      <figure class="tarjeta"><h3 class="v-mapa-t">El más votado en cada sección</h3>
        <div class="cambiar v-capas" role="group" aria-label="Qué mostrar en el mapa"></div>
        <div class="lienzo" data-grafico="votosmapa"></div><ul class="leyenda v-leyenda"></ul></figure>
      <figure class="tarjeta"><h3>Cada sección</h3><p class="nota">Reparto de los votos válidos; a la derecha, la participación. {nota}</p>
        <div class="lienzo" data-grafico="votosbarras"></div></figure>
    </div>
  </div>
</section>
<section>
  <h2>Elección a elección</h2>
  <p class="intro">{escape(M)} entero en las {len(L)} elecciones, de la más antigua a la más reciente. Pasa por encima de cada tramo para ver la cifra.</p>
  <figure class="caja tarjeta ancha"><h3>Reparto de los votos válidos y participación</h3><p class="nota">{nota}</p>
    <div class="lienzo" data-grafico="votoshistoria"></div></figure>
</section>
{met}"""


def casas(D):
    k = "casas_pct"
    a, b = D.extremos(k)
    h1 = f"Las casas van {D.rango(k)}"
    lead = (f"Cómo son las viviendas y las calles de cada sección: casas o pisos, de cuándo son, cuánto miden, cuántas piscinas hay, y cuánta "
            f"sombra, árboles, ruido y calor tienen sus calles. Todo sale del <a href=\"https://callejero.gines.city\">Callejero de {escape(D.M)}</a>, "
            "que lo saca del Catastro, del LiDAR del IGN, de los mapas de ruido y de los satélites Landsat.")
    c = cifras([
        (D.f("viviendas", G), f"viviendas en {D.M}"),
        (D.f(k, G), "son casas; el resto, pisos"),
        (D.rango_corto("piscinas_casas"), "piscinas por cada 100 casas, según la sección"),
        (D.rango_corto("sombra"), "de las aceras a la sombra en las tardes de julio"),
    ])
    graficos = "".join([
        tarjeta(D, "barras", "casas_pct"), tarjeta(D, "barras", "viviendas"),
        tarjeta(D, "pilas", "epocas", ancha=True),
        tarjeta(D, "barras", "antes1980"), tarjeta(D, "barras", "m2_vivienda"),
        tarjeta(D, "barras", "piscinas_casas"), tarjeta(D, "barras", "sombra"),
        tarjeta(D, "barras", "arboles"), tarjeta(D, "barras", "calor"),
        tarjeta(D, "barras", "ruido"),
    ])
    met = metodo([
        "<strong>Viviendas, casas y piscinas.</strong> Del Catastro, edificio a edificio, como las publica el Callejero. Cada edificio y cada piscina "
        "cuenta en la sección donde cae su centro. Una casa es un edificio con una sola vivienda; el resto son pisos. El año es el de construcción "
        "del edificio según el Catastro; una reforma grande puede cambiarlo.",
        "<strong>Superficie.</strong> Los metros construidos de los edificios de viviendas entre su número de viviendas: incluye muros, escaleras, "
        "garajes y zonas comunes, así que es más que la superficie útil de cada casa.",
        "<strong>Calles.</strong> La sombra, los árboles, el ruido y el calor se miden calle a calle en el Callejero. Cada sección tiene la media de "
        "sus calles, pesada por lo largas que son: una avenida cuenta más que un callejón. Cada calle está en la sección por la que pasa la mayor "
        "parte de su recorrido.",
        "<strong>Sombra y árboles.</strong> Del LiDAR del Instituto Geográfico Nacional (2024): la sombra de edificios y árboles sobre las aceras el 15 de "
        "julio, de 15:00 a 20:00, y la parte de las aceras bajo una copa de más de dos metros.",
        "<strong>Ruido y calor.</strong> El ruido, de los mapas estratégicos de las carreteras (la A-49 y las de la Junta): solo el del tráfico de esas "
        "carreteras, no el de cada calle. El calor, de la temperatura del suelo que miden los satélites Landsat a mediodía en julio, de 2021 a 2026: "
        "el suelo se calienta mucho más que el aire.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Casas y calles', h1, lead) + c + f"""
<section>
  {tu_seccion(D)}
  {mapa(D, ["casas_pct", "piscinas_casas", "antes1980", "m2_vivienda", "sombra", "arboles", "calor", "ruido"])}
</section>
<section>
  <h2>Sección a sección</h2>
  <p class="intro">Cada cifra de las {len(D.ns)} secciones, con la de {escape(D.M)} entero.</p>
  <div class="tarjetas">{graficos}</div>
</section>
{met}"""


def ranking_bebes(items, cuantos, antes):
    """Babies' names: share of the year's births and the place each had in the earlier years ('nuevo' outside the 100)."""
    items = items[:cuantos]
    tope = max(x["pct"] for x in items)
    def donde(x):
        return " · ".join(f"{a}: {str(x['antes'][a]) + '.º' if x['antes'][a] else '—'}" for a in antes)
    filas = "".join(
        f'<li><span class="r-i">{i}</span><span class="r-t">{escape(x["t"])}</span>'
        f'<span class="r-b" aria-hidden="true"><i style="width:{100 * x["pct"] / tope:.1f}%"></i></span>'
        f'<span class="r-v">{decimal(x["pct"])} %<small>{escape(donde(x))}</small></span></li>'
        for i, x in enumerate(items, 1))
    return f'<ol class="ranking">{filas}</ol>'


def bebes_gines(D, B):
    """What the IECA publishes about the town's own newborns: only a name at least five babies got in a year."""
    M = D.M
    if not B["municipio"]:
        return (f"<p>¿Y en {escape(M)}? El IECA solo publica el nombre más puesto en un pueblo si lo recibieron al menos cinco bebés, "
                f"y en {escape(M)} ninguno llegó a cinco entre {B['anos_municipio'][0]} y {B['anos_municipio'][1]}.</p>")
    por_ano = {}
    for x in B["municipio"]:
        por_ano.setdefault(x["ano"], []).append(x["t"])
    lista = [f"{a} ({' y '.join(ns)})" for a, ns in por_ano.items()]
    texto = ", ".join(lista[:-1]) + " y " + lista[-1] if len(lista) > 1 else lista[0]
    return (f"<p>¿Y en {escape(M)}? El IECA solo publica el nombre más puesto en un pueblo si lo recibieron al menos cinco bebés. "
            f"En {escape(M)}, entre {B['anos_municipio'][0]} y {B['anos_municipio'][1]}, eso solo pasó en {escape(texto)}. "
            "Los demás años ningún nombre llegó a cinco: nacen pocos niños para que uno se repita tanto.</p>")


def nombres(D):
    N = D.d["nombres"]
    M, P = D.M, N["ine"]["provincia"]
    h, m = N["nombres"]["h"][0], N["nombres"]["m"][0]
    ap = N["apellidos"]
    a1 = ap["primero"][0]
    a2 = next(a for a in ap["segundo"] if a["t"] != a1["t"])
    loc = locales(N)
    h1 = f"{h['t']} y {m['t']}, {a1['t']} y {a2['t']}"
    lead = (f"Los nombres y apellidos más comunes de {escape(M)}, del registro de población de la Junta de Andalucía a {fecha(N['ieca']['fecha'])}. "
            f"Los apellidos que aquí son mucho más comunes que en la provincia, y cómo han cambiado los nombres de los recién nacidos.")
    cif = [
        (pct_mil(h["pm"]), f"de los hombres de {M} se llama {h['t']}" + (f" ({miles(h['n'])})" if h.get("n") else "")),
        (pct_mil(m["pm"]), f"de las mujeres se llama {m['t']}" + (f" ({miles(m['n'])})" if m.get("n") else "")),
        (pct_mil(ap["cualquiera"][0]["pm"]), f"de los vecinos lleva {ap['cualquiera'][0]['t']} de primer o segundo apellido"),
    ]
    if loc:
        a, x = loc[0]
        cif.append((f"{miles(a['n'])} {a['t']}", f"en {M}: {decimal(100 * a['n'] / a['n_prov'], 0)} % de los de la provincia de {P}"))
    loc_lista = "".join(
        f'<li><b>{escape(a["t"])}</b><span>{miles(a["n"])} en {escape(M)} de {miles(a["n_prov"])} en la provincia · '
        f'{decimal(x, 0)} veces más común aquí</span></li>' for a, x in loc[:8])
    filas_dec = "".join(
        f'<tr><th scope="row">{escape(d["t"])}</th>'
        + "".join(f'<td>{" · ".join(f"{escape(n)} <span class=difer>{pct_mil(pm)}</span>" for n, _, pm in d[s][:3])}</td>' for s in ("m", "h"))
        + "</tr>" for d in N["decadas"])
    B = N.get("bebes")
    seccion_bebes = ""
    if B:
        ant = ", ".join(B["antes"][:-1]) + " y " + B["antes"][-1] if len(B["antes"]) > 1 else B["antes"][0]
        nota_b = f'IECA, Estadística de nombres de los recién nacidos andaluces, {B["ano"]} · <a href="{escape(B["pagina"])}">Junta de Andalucía</a>'
        seccion_bebes = f"""<section id="bebes">
  <h2>Los nombres de los bebés</h2>
  <p class="intro">Los más puestos a los niños nacidos en la provincia de {escape(P)} en {B["ano"]}, sobre los nacidos de cada sexo, y el puesto que tenían en {ant} («—»: no estaba entre los 100 primeros).</p>
  <div class="tarjetas">
    <figure class="caja tarjeta"><h3>Niñas</h3><p class="nota">{nota_b}</p>{ranking_bebes(B["provincia"]["m"], 15, B["antes"])}</figure>
    <figure class="caja tarjeta"><h3>Niños</h3><p class="nota">{nota_b}</p>{ranking_bebes(B["provincia"]["h"], 15, B["antes"])}</figure>
  </div>
  <div class="caja texto">{bebes_gines(D, B)}</div>
</section>"""
    met = metodo([
        f"<strong>Nombres y apellidos de {escape(M)}.</strong> Del Instituto de Estadística y Cartografía de Andalucía (IECA), que los saca del "
        f"Registro de Población de Andalucía, hecho con los padrones de todos los municipios. Son los de quienes vivían en {escape(M)} a "
        f"{fecha(N['ieca']['fecha'])}. El IECA da los 50 nombres más comunes de cada sexo y los 50 apellidos más comunes; los porcentajes de nombres son "
        "sobre los vecinos de cada sexo y los de apellidos, sobre todos. No publica un nombre si lo llevan menos de cinco personas.",
        "<strong>Cuántos.</strong> Las cifras de personas salen de buscar cada nombre y cada apellido en el IECA, que da cuántos lo llevan en "
        "cada municipio y en la provincia. Las de apellidos cuentan a quien lo lleva de primero o de segundo.",
        f"<strong>Por década.</strong> No hay datos de nombres por edad en un pueblo: los de cada década son de los nacidos en la provincia de "
        f"{P}, según el censo del INE a {fecha(N['ine']['fecha'])} (los 20 más comunes de cada sexo).",
        "<strong>Los bebés.</strong> De la Estadística de nombres de los recién nacidos andaluces del IECA, que da los 100 nombres más puestos "
        "cada año en cada provincia desde 1996. Para un pueblo solo da el más puesto, y solo si lo recibieron al menos cinco bebés.",
        "<strong>Tildes.</strong> Los registros guardan los nombres en mayúsculas, sin tildes y sin «del» o «de los»: «MARIA CARMEN» es "
        "María del Carmen. Aquí se escriben como se escriben.",
    ])
    return cabecera('<a href="/#temas">Temas</a> · Nombres y apellidos', h1, lead) + cifras(cif) + f"""
<section>
  <h2>Los nombres de {escape(M)}</h2>
  <p class="intro">Los más comunes entre quienes viven en {escape(M)}, de todas las edades. El porcentaje es sobre los vecinos de cada sexo.</p>
  <div class="tarjetas">
    <figure class="caja tarjeta"><h3>Mujeres</h3><p class="nota">{nota_ieca(N)}</p>{ranking(N["nombres"]["m"], 20, "vecinas")}</figure>
    <figure class="caja tarjeta"><h3>Hombres</h3><p class="nota">{nota_ieca(N)}</p>{ranking(N["nombres"]["h"], 20, "vecinos")}</figure>
  </div>
</section>
<section>
  <h2>Los apellidos</h2>
  <p class="intro">Los más comunes, de primero o de segundo, sobre todos los vecinos. Y los que son de aquí: mucho más comunes en {escape(M)} que en la provincia.</p>
  <div class="tarjetas">
    <figure class="caja tarjeta"><h3>Los más comunes</h3><p class="nota">{nota_ieca(N)}</p>{ranking(ap["cualquiera"], 20, "vecinos")}</figure>
    <figure class="caja tarjeta"><h3>Apellidos de {escape(M)}</h3><p class="nota">Entre los 50 más comunes, los que lo son al menos tres veces más aquí que en la provincia de {escape(P)}. {nota_ieca(N)}</p>
      <ul class="locales">{loc_lista}</ul></figure>
  </div>
</section>
{seccion_bebes}
<section>
  <h2>Los nombres cambian con los años</h2>
  <p class="intro">Los tres más comunes entre los nacidos en la provincia de {escape(P)} en cada década, vivan donde vivan hoy. El porcentaje es sobre los nacidos de cada sexo en esa década.</p>
  <figure class="caja tarjeta ancha"><p class="nota">{nota_ine(N)}</p>
    <div class="scroll"><table class="ficha-datos decadas"><thead><tr><th scope="col">Nacidos</th><th scope="col">Mujeres</th><th scope="col">Hombres</th></tr></thead>
    <tbody>{filas_dec}</tbody></table></div>
  </figure>
</section>
{met}"""


def fuentes_elecciones(D):
    E = D.d.get("elecciones")
    if not E:
        return ""
    filas = "".join(f'<li>{escape(e["t"])} ({escape(e["fecha"])}): <a href="{escape(e["url"])}">{escape(e["url"].rsplit("/", 1)[1])}</a>, '
                    f'SHA-256 <code>{escape(e["sha256"][:16])}…</code>, {e["mesas"]} mesas</li>' for e in E["lista"])
    return f"""
<section>
  <h2>Elecciones</h2>
  <div class="caja texto">
    <p><a href="{escape(E["pagina"])}">Área de descargas de infoelectoral</a>, Ministerio del Interior: un fichero por elección con los resultados de
    todas las mesas de España. Se guardan solo las mesas de {escape(D.M)} (<code>elecciones.json</code>). El sitio solo deja descargar desde un
    navegador: <code>tools/infoelectoral.mjs</code> lo hace con Chrome.</p>
    <ul>{filas}</ul>
  </div>
</section>"""


def fuentes_movilidad(D):
    V = D.d.get("movilidad")
    if not V:
        return ""
    A = D.d.get("movilidad_anual")
    anual = (f'<p>«Un año, día a día»: los mismos ficheros, todos los días del {escape(A["desde"])} al {escape(A["hasta"])} (método de '
             f'enero de 2022 a junio de 2025). De cada uno se guardan solo los totales de {escape(D.M)} y la huella del fichero, en '
             f'<code>movilidad-anual.json</code>.</p>') if A else ""
    return f"""
<section>
  <h2>Idas y venidas</h2>
  <div class="caja texto">
    <p><a href="{escape(V["pagina"])}">Estudio de movilidad con big data</a> del Ministerio de Transportes y Movilidad Sostenible, estudios básicos por
    municipios: un fichero por día con todos los viajes entre zonas de España. Se usan los días {escape(", ".join(V["dias"]))}; de cada fichero se guardan
    solo los viajes que salen de {escape(D.M)} o llegan a {escape(D.M)}, con la huella (SHA-256) del fichero entero en <code>movilidad.json</code>.
    Descargados el {escape(V["descargado"])}.</p>{anual}
  </div>
</section>"""


def fuentes_casas(D):
    if "casas_pct" not in D.d["ind"]:
        return ""
    url = D.i("casas_pct")["fuente"]["url"].rsplit("/", 1)[0]
    return f"""
<section>
  <h2>Casas y calles</h2>
  <div class="caja texto">
    <p>Del <a href="{escape(url)}">Callejero de {escape(D.M)}</a>, que publica cada edificio y cada piscina del Catastro
    (<a href="{escape(url)}/capas/edificios.geojson">edificios.geojson</a>, <a href="{escape(url)}/capas/piscinas.geojson">piscinas.geojson</a>) y,
    calle a calle, la sombra y los árboles (LiDAR del IGN, 2024), el ruido de las carreteras y el calor del suelo (Landsat)
    en <a href="{escape(url)}/calles.json">calles.json</a>. Se leen cada vez que se construye esta web; las fuentes de cada cifra están en
    <a href="{escape(url)}/cifras">/cifras</a> y <a href="{escape(url)}/entorno">/entorno</a> del Callejero.</p>
  </div>
</section>"""


def fuentes_nombres(D):
    N = D.d.get("nombres")
    if not N:
        return ""
    return f"""
<section>
  <h2>Nombres y apellidos</h2>
  <div class="caja scroll"><table class="tabla-fuentes">
    <thead><tr><th>Fuente</th><th>Fecha</th><th>Descargada</th><th>SHA-256</th></tr></thead>
    <tbody>
      <tr><td><a href="{escape(N["ieca"]["pagina"])}">Estadística de nombres y apellidos de los andaluces</a><br><span class="difer">IECA, Junta de Andalucía: los 50 nombres de cada sexo y los 50 apellidos más comunes de {escape(D.M)}, y cuántos llevan cada uno en {escape(D.M)} y en la provincia</span></td>
        <td>{N["ieca"]["fecha"]}</td><td>{escape(N["ieca"]["descargado"])}</td><td><span class="difer">consulta web, sin fichero</span></td></tr>
      <tr><td><a href="{escape(N["ine"]["url"])}">Nombres más frecuentes por fecha de nacimiento</a><br><span class="difer">INE: los 20 nombres más comunes de cada sexo entre los nacidos en la provincia de {escape(N["ine"]["provincia"])}, década a década</span></td>
        <td>{N["ine"]["fecha"]}</td><td>{escape(N["ine"]["descargado"])}</td><td><code>{escape(N["ine"]["sha256"][:16])}…</code></td></tr>
      {f'<tr><td><a href="{escape(N["bebes"]["pagina"])}">Estadística de nombres de los recién nacidos andaluces</a><br><span class="difer">IECA, Junta de Andalucía: los 100 nombres más puestos a los nacidos en la provincia en {", ".join(N["bebes"]["antes"])} y {N["bebes"]["ano"]}, y el más puesto en {escape(D.M)} cada año, cuando se publica</span></td><td>{N["bebes"]["ano"]}</td><td>{escape(N["bebes"]["descargado"])}</td><td><span class="difer">consulta web, sin fichero</span></td></tr>' if N.get("bebes") else ""}
    </tbody>
  </table></div>
</section>"""


def fuentes(D):
    filas = []
    for f in D.d["fuentes"]:
        anos = f.get("anos") or []
        usado = f.get("ano", "")
        filas.append(f'<tr><td><a href="{escape(f["pagina"])}">{escape(f["nombre"])}</a><br><span class="difer">INE, tabla {f["tabla"]}</span></td>'
                     f'<td>{usado}<br><span class="difer">{anos[0] + "–" + anos[-1] if len(anos) > 1 else ""}</span></td>'
                     f'<td>{escape(f["descargado"])}</td><td><code>{escape(f["sha256_provincia"][:16])}…</code></td></tr>')
    cambio = D.d.get("cambio_secciones")
    texto_cambio = ""
    if cambio and cambio["nuevas"]:
        nuevas = ", ".join(f"la {n} ({fmt(p, 'num')} habitantes)" if p is not None else f"la {n}" for n, p in cambio["nuevas"].items())
        texto_cambio = (f"<p><strong>Secciones nuevas.</strong> En {cambio['ano']} el INE redibujó las secciones de {escape(D.M)}: "
                        f"{'aparece ' if len(cambio['nuevas']) == 1 else 'aparecen '}{nuevas}. Mientras el Atlas de renta y el resto del censo sigan con "
                        f"las secciones anteriores, esta web usa el mapa de antes y los datos hasta el último año con esas mismas secciones.</p>")
    return f"""<p class="antetitulo">Sobre esta web</p>
<h1>Fuentes y método</h1>
<p class="lead">Todo sale de tablas públicas del Instituto Nacional de Estadística (INE){" y, los nombres y apellidos, del Instituto de Estadística y Cartografía de Andalucía (IECA)" if D.d.get("nombres") else ""}. Solo hay totales: ningún dato de una persona o de un hogar.</p>
<section>
  <h2>Las tablas</h2>
  <p class="intro">Cada tabla se descarga entera para la provincia y se guarda solo la parte de {escape(D.M)}, con la huella (SHA-256) de la descarga completa para poder comprobarla.</p>
  <div class="caja scroll"><table class="tabla-fuentes">
    <thead><tr><th>Tabla</th><th>Año usado<br><span class="difer">años con estas secciones</span></th><th>Descargada</th><th>SHA-256</th></tr></thead>
    <tbody>{"".join(filas)}</tbody>
  </table></div>
</section>{fuentes_casas(D)}{fuentes_movilidad(D)}{fuentes_elecciones(D)}{fuentes_nombres(D)}
<section>
  <h2>Cómo se hace</h2>
  <div class="caja texto">
    <p><strong>Secciones censales.</strong> El INE divide cada municipio en secciones de unos cientos a unos pocos miles de habitantes para organizar el censo y
    las elecciones. {escape(D.M)} tiene {len(D.ns)}. Los límites son los del <a href="{escape(D.d["seccionado"])}">seccionado del INE</a> que corresponde a los datos.</p>
    {texto_cambio}
    <p><strong>Dos fuentes con años distintos.</strong> El Atlas de distribución de renta de los hogares sale unos dos años después del año de la renta;
    el censo anual de población, antes. Cada cifra dice de qué año es.</p>
    <p><strong>Lo que el INE no publica.</strong> Cuando una cifra correspondería a muy pocas personas, el INE la oculta para que nadie pueda ser
    reconocido. Aquí se muestra como «—», nunca se estima.</p>
    <p><strong>Los nombres de las secciones.</strong> El INE solo las numera. Los nombres que usa esta web
    son de barrios y urbanizaciones que <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> sitúa dentro de cada
    sección; no son oficiales, y una sección tiene más barrios que los de su nombre (los demás salen en su página).</p>
    <p><strong>Las calles de cada sección.</strong> Salen del <a href="https://callejero.gines.city">Callejero de Gines</a>: cada calle, plaza o
    edificio se asigna a la sección por la que pasa la mayor parte de su trazado.</p>
    <p><strong>Para reutilizar.</strong> Todas las cifras están en <a href="/datos.json">datos.json</a> (CC BY 4.0, citando al INE como fuente
    original). El código que lo descarga y lo construye está en <a href="https://github.com/Gines-City/gente">GitHub</a> (AGPL) y sirve para cualquier
    municipio de España.</p>
  </div>
</section>"""


def no_encontrada():
    return """<p class="antetitulo">Error 404</p>
<h1>Esta página no existe</h1>
<p class="lead">Puede que el enlace esté mal escrito. Empieza por el <a href="/">mapa de las secciones</a> o busca tu calle arriba.</p>"""


SECCIONES = []
NOMBRES = {}


def escribir(publico, datos, version):
    """Write every page under public/; returns the paths written."""
    global SECCIONES, NOMBRES, TEMAS
    D = Datos(datos)
    if "casas_pct" in datos["ind"] and CASAS_TEMA not in TEMAS:
        TEMAS = TEMAS + [CASAS_TEMA]
    if datos.get("movilidad") and MOVILIDAD_TEMA not in TEMAS:
        TEMAS = TEMAS + [MOVILIDAD_TEMA]
    if datos.get("elecciones") and ELECCIONES_TEMA not in TEMAS:
        TEMAS = TEMAS + [ELECCIONES_TEMA]
    if datos.get("nombres") and NOMBRES_TEMA not in TEMAS:
        TEMAS = TEMAS + [NOMBRES_TEMA]
    SECCIONES = D.ns
    NOMBRES = {n: D.secc[n].get("nombre") for n in D.ns}
    M = D.M
    paginas = [
        ("/", "index.html", SITIO, f"Quién vive en cada parte de {M}: renta, trabajo, estudios, edad y origen en sus {len(D.ns)} secciones censales, con datos del INE.", inicio(D), None),
        ("/renta", "renta.html", "Renta", f"La renta por persona y por hogar, la desigualdad y de dónde vienen los ingresos en cada sección censal de {M}.", renta(D), None),
        ("/trabajo", "trabajo.html", "Trabajo", f"Paro, empleo, pensionistas, sectores y tipos de trabajo en cada sección censal de {M}.", trabajo(D), None),
        ("/estudios", "estudios.html", "Estudios", f"Hasta dónde llegó en los estudios la gente de cada sección censal de {M}.", estudios(D), None),
        ("/edad", "edad.html", "Edad y hogares", f"Habitantes, edad, pirámide de población y hogares en cada sección censal de {M}.", edad(D), None),
        ("/origen", "origen.html", "Origen", f"Dónde nació y qué nacionalidad tiene la gente de cada sección censal de {M}.", origen(D), None),
        *([("/casas", "casas.html", "Casas y calles", f"Viviendas, casas y pisos, piscinas, sombra, árboles, ruido y calor en cada sección censal de {M}, con los datos del Callejero.", casas(D), None)]
          if "casas_pct" in datos["ind"] else []),
        *([("/movilidad", "movilidad.html", "Idas y venidas", f"Cuántos viajes salen y entran en {M} cada día, a qué hora, adónde va la gente a trabajar o estudiar y de dónde viene, con los datos de móviles del Ministerio de Transportes.", movilidad(D), None)]
          if datos.get("movilidad") else []),
        *([("/elecciones", "elecciones.html", "Elecciones", f"Lo que votó {M} en las elecciones generales, municipales y europeas desde 2015, sección a sección, con los resultados oficiales de cada mesa.", elecciones(D), None)]
          if datos.get("elecciones") else []),
        *([("/nombres", "nombres.html", "Nombres y apellidos", f"Los nombres y apellidos más comunes de {M}, los apellidos propios del pueblo y los nombres de los recién nacidos.", nombres(D), None)]
          if datos.get("nombres") else []),
        ("/fuentes", "fuentes.html", "Fuentes y método", "Las tablas del INE que usa Gente de Gines, sus años y cómo se calcula cada cifra.", fuentes(D), None),
    ]
    for n in D.ns:
        paginas.append((f"/seccion/{n}", f"seccion/{n}.html", D.titulo(n),
                        f"Renta, trabajo, estudios, edad y origen de {D.nom(n)}, sección censal {n} de {M}, comparados con el pueblo entero.", seccion(D, n), n))
    escritas = []
    for ruta, fichero, titulo, desc, cuerpo, n in paginas:
        destino = Path(publico) / fichero
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(marco(ruta, titulo, desc, cuerpo, version, n))
        escritas.append(fichero)
    (Path(publico) / "404.html").write_text(marco("/404", "Página no encontrada", "Esta página no existe.", no_encontrada(), version)
                                            .replace('<link rel="canonical" href="https://gentede.gines.city/404">\n', '<meta name="robots" content="noindex">\n'))
    escritas.append("404.html")
    (Path(publico) / "sitemap.xml").write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(f"  <url><loc>{ORIGEN}{'' if r == '/' else r}</loc></url>\n" for r, *_ in paginas) + "</urlset>\n")
    (Path(publico) / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {ORIGEN}/sitemap.xml\n")
    return escritas
