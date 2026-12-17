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
- **Reusable.** All sources are national. Everything specific to one town lives in
  `instancias/<slug>/`; the tools take the slug. Another town only needs its INE code.

## Sources (checked 2026-12-17)

- INE Atlas de Distribución de Renta de los Hogares (ADRH), 2015–2024, per section: income per
  person and household, mean and median per consumption unit, sources of income, Gini and P80/P20,
  share below/above thresholds of the median, demographics (age, household size, nationality).
  Breakdowns by age or nationality are hidden at section level in Gines; totals are not.
- INE Censo anual de población, 2021–2024, per section: age, birthplace, nationality, education,
  activity (employed, unemployed, retired, student), occupation, sector.
- INE census section map (seccionado), yearly. Gines has 7 sections in 1 district.
- Ministerio de Transportes mobility study: Gines (41047) is its own zone. Not used yet.
- Rent reference index (MIVAU) by section: shown on the ministry's map; no bulk download found yet.

## Stack

Same as the sister projects: Cloudflare Worker on `gentede.gines.city` (static assets for now),
Python tools for the data (`tools/`), push to `main` deploys through Workers Builds.
