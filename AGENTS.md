# Gente de Gines

Who lives in each part of Gines (Sevilla), from public statistics: income, where it comes from,
inequality, unemployment, education and age, census section by census section. Part of the
Gines-City org, next to TransparenciaCiudadana (transparencia.gines.city) and the Callejero
(callejero.gines.city). Site copy in Spanish. Served at `gentede.gines.city`, also at `gente.gines.city`.

The angle: things a neighbour can't see from the street. In a town of 13,500 the gap between two
sections 500 m apart is often the surprise.

## Rules

- **Aggregates only.** Every figure is a published total for a census section or the whole town.
  Never individuals, never anything that would single out a household. Where the INE hides a figure
  (`.` in its CSVs: too few people), show it as hidden, never estimate it.
- **Every figure cites its table.** Link the INE table (`https://www.ine.es/jaxiT3/Tabla.htm?t=<id>`)
  and give the year. The Atlas de renta and the annual census have different latest years: say which.
- **Describe, don't rank people.** Sections are places, not their residents. No "best/worst" language.
- **Elections: results, not opinions.** Every candidatura as published (under 1 % grouped as "Otras",
  named on hover), the parties' usual colours, no grouping into blocs, no left/right labels for
  sections, no explanation of why a place voted as it did.
- **Reusable.** All sources are national. Everything specific to one town lives in
  `instancias/<slug>/`; the tools take the slug. Another town only needs its INE code.

## Sources (checked 2026-12-17)

- INE Atlas de Distribución de Renta de los Hogares (ADRH), 2015–2024, per section: income per
  person and household, mean and median per consumption unit, sources of income, Gini and P80/P20,
  share below/above thresholds of the median, demographics (age, household size, nationality).
  Breakdowns by age or nationality are hidden at section level in Gines; totals are not.
- INE Censo anual de población, per section: age, birthplace and nationality (2021–2026); education,
  activity (employed, unemployed, retired, student), occupation, sector, professional status (2021–2024).
- INE census section map (seccionado), yearly. Gines had 7 sections in 1 district until 2025; in 2026
  the INE added an 8th (split mostly from section 2). The site keeps the 2025 map and reads each table
  at its latest year with exactly the map's sections (`construir.py` picks it), and says so on /fuentes.
  Move to the new map when the Atlas and the whole census have the 8 sections.
- Homes and streets (`/casas`, only where `instancia.json` names a `callejero`): from the Callejero de
  Gines, read at build time. Every building and pool of the Catastro (`/capas/edificios.geojson`,
  `/capas/piscinas.geojson`) goes to the section its centre falls in; shade, trees, noise and heat come
  per street from `/calles.json` and are averaged per section weighted by street length. These figures
  carry `fuente` instead of an INE `tabla`.
- Mobility: Ministerio de Transportes, estudio de movilidad con big data (estudios básicos, por
  municipios): one file a day (~100 MB) with every trip between zones, from mobile phones, expanded to
  the population. `tools/movilidad.py` streams the days of the current method (from 1 July 2025: the
  ministry warns of a break there), Tuesday to Thursday of the newest full week, its weekend and the
  newest August, and keeps only the rows that touch the town (`fuentes/movilidad/<date>.csv.gz`, SHA-256
  of the whole file in `movilidad.json`). Estimates: totals rounded to hundreds, the rest to tens.
  `/movilidad` only exists where `fuentes/movilidad.json` does.
- Elections: Ministerio del Interior, infoelectoral, results by polling station (mesa) for generales,
  municipales and europeas since 2015 (autonómicas are not there; the Junta does not publish them by
  mesa). One ZIP per election, fixed-width files described in its FICHEROS.doc. The site answers 403
  to scripts (a Cloudflare check): `tools/infoelectoral.mjs` fetches the ZIPs with Chrome into
  `.cache/infoelectoral/` (gitignored), and `tools/elecciones.py` keeps the town's mesas in
  `fuentes/elecciones.json`. Mesas add up to sections; the 2015 generales file has party votes a vote
  or two above its own mesa totals: the party votes are used, as in the ministry's municipal totals.
  Not in the monthly run: after an election, add its code to `ELECCIONES` and run both by hand. The ministry
  publishes the mesas weeks or months after the vote; until then `infoelectoral.mjs` leaves a `<code>_MESA.404`
  marker and `elecciones.py` skips that election, so the code can go in the list on election night.
  The 29 November 2026 generales (`02202611`) are listed and waiting. Sections the INE created after the
  map's year count inside the one they were cut from (`secciones_unidas` in `instancia.json`; Gines: 8 → 2),
  so every election shares the map; the page says so for each election it touches.
- Newborns' names: IECA, Estadística de nombres de los recién nacidos andaluces. The province's top 100
  per year; for the town only its top name, and only when 5 or more babies got it (Gines: 5 of 16 years).
- Names and surnames (only Andalusian towns): IECA, Estadística de nombres y apellidos de los andaluces
  (from the municipal padrones, yearly at 1 January): the town's 50 commonest names per sex and 50
  commonest surnames, and per name or surname how many carry it in the town and the province. A JSF web
  form, no download: `tools/nombres.py` drives it one search at a time, with a pause. Plus the INE
  workbook of names by decade of birth (20 per sex per province of birth): there are no names by age
  for a town, so the decades table is the province's (a "Si eres de Gines…" game built on it was dropped
  on 2026-12-18: everyone came out Manuel or Carmen). `/nombres` only exists where
  `fuentes/nombres.json` does. Accents and particles ("MARIA CARMEN" → María del Carmen) are added in
  `construir.py` (`ACENTOS`, `PARTICULAS`): add any new word there.
- Rent reference index (MIVAU) by section: shown on the ministry's map; no bulk download found yet.

## Site

Static pages, all written by `tools/construir.py` (data) and `tools/paginas.py` (pages):
`/` (map and one card per topic), topic pages `/renta`, `/trabajo`, `/estudios`, `/edad`, `/origen`,
one page per section `/seccion/<n>`, `/fuentes`, and `404.html`. Headlines and key figures are
written from the data: never hand-write a number into a page. The charts are drawn in the browser by
`public/gente.js` from `public/datos.json`; `public/gente.css` styles the pages inside the shell
(`shell.css`, copied from the Callejero). The street search sends you to your section's page and
remembers it (localStorage) to mark it on every chart.

## Stack

Same as the sister projects: Cloudflare Worker on `gentede.gines.city` (static assets, 404 page),
Python tools for the data (`tools/`), push to `main` deploys through Workers Builds. Generated
files in `public/` are committed: rebuild after changing the tools, the CSS or the JS.

`tools/actualizar.py` runs every download tool and `construir.py`, and reports what changed (a
download whose content is the same keeps its old manifest, so a new date alone changes nothing).
`.github/workflows/mensual.yml` runs it on the 3rd of each month and commits to `main` if anything
changed. It never redraws the census sections: when the INE publishes a newer section map the report
says so, and `secciones.py`, the section names and the data have to be moved to it by hand. The 2026
map splits Gines' section 2 in two (new 008); the figures still come on the 2025 sections.
