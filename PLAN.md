# Plan

## Done

- Data check for Gines (2026-12-17): 7 census sections, one district. Atlas de renta 2015–2024 and
  annual census 2021–2024/2025 complete per section; age and nationality breakdowns of the Atlas
  thresholds hidden at section level. In 2026 the INE added an 8th section (see AGENTS.md).
- `tools/descargar.py` (14 tables, finds each province's table by itself, retries the INE),
  `tools/secciones.py`, `tools/construir.py` + `tools/paginas.py` for any municipality.
- On the `gines.city` landing.
- The site in the shell of transparencia.gines.city and the Callejero: home with a topic card each,
  five topic pages (renta, trabajo, estudios, edad y hogares, origen) with a map that switches
  figure, bars for every section against the town, evolution, compositions, age pyramid and a
  folded "Cómo se calcula"; a page per section with every figure and its streets; fuentes y método;
  street search that remembers your section; "Copiar imagen" on every chart; sitemap, og image, 404.
- `/movilidad` «Idas y venidas» (2026-12-17): trips leaving and entering Gines per hour, where people
  go to work or study and where those who come from, weekdays against weekend and August, Sunday
  destinations and trips over 50 km (Ministerio de Transportes, big data).
- «Un año, día a día» on `/movilidad` (2026-12-18): every day from July 2024 to June 2025 (the earlier
  method, the last with every day published; `tools/movilidad_anual.py`) as a calendar against the usual
  day of its weekday, weekdays month by month, the quietest and the busiest days. Monthly refresh
  (`tools/actualizar.py`, `.github/workflows/mensual.yml`) and one colour per topic.
- `/elecciones` (2026-12-18): generales, municipales and europeas since 2015 by section (Ministerio del
  Interior, by mesa): the town's result and councillors, a map (most voted, turnout, each party),
  a bar per section, and the ten elections side by side.
- `/nombres` (2026-12-17): the commonest names and surnames of Gines (IECA), the town's own surnames
  against the province, names by decade of birth (INE). Its "Si eres de Gines…" game was removed
  on 2026-12-18 (not fun: the answer was nearly always the same).
- Newborns' names on `/nombres` (province of Sevilla, 2025 against 2005 and 2015) and `/casas`
  (homes, houses or flats, age, size, pools, shade, trees, noise, heat per section, from the Callejero,
  which now serves `/calles.json`).

## What the data says (Atlas 2024, census 2024/2025)

- Income per person: €12,593 (section 1) to €21,440 (section 7), 1.7 times; every section grew
  43–50 % since 2015, section 1 lowest every year.
- Unemployment: 17.3 % (section 4) to 7.3 % (section 7).
- Higher education: 33.0 % (section 1) to 56.6 % (section 5).
- 27 % of residents were born in Gines, half elsewhere in the province.

## Next

1. Mobility (Ministerio de Transportes, Gines is its own zone): where people go every morning,
   who comes in, weekdays against weekends.
2. Rent by section (MIVAU), if a bulk download exists; set against income.
3. Yearly workflow: the Atlas comes out each autumn, the census each year; rebuild and commit.
4. Move to the 2026 map (8 sections) once the Atlas and the rest of the census use it.
   Until then, elections from 29-N on count section 8 inside 2 (`secciones_unidas`). When moving: section 8
   gets its own figures from 2026, and the series before show 2 + 8 together as the old section 2.
5. Links to transparencia.gines.city where a council agreement concerns a section's streets.
