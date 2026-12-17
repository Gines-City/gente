# Plan

## Done

- Data check for Gines (2026-12-17): 7 census sections, one district. Atlas de renta 2015–2024 and
  annual census 2021–2024 complete per section; age and nationality breakdowns hidden at section level.
- `tools/descargar.py`, `tools/secciones.py`, `tools/construir.py` for any municipality.
- First page (`public/plantilla.html`) in the shell of transparencia.gines.city and the Callejero
  (side menu, top bar, phone tab bar, light/dark; `public/shell.css` is copied from the Callejero):
  map coloured by income, a search box that finds a street's section, one card per section, the 7
  sections side by side, income 2015–2024, sources of income, sources. Still `noindex`.

## What the data already says (Atlas 2024, census 2024)

- Income per person: €12,593 (section 1, the old centre) to €21,440 (section 7), 1.7 times.
- Unemployment: 17.3 % (section 4) and 16.6 % (section 1) to 7.3 % (section 7).
- Below 60 % of the median: 22.1 % in section 1, 7.7 % in section 7.
- Every section grew 43–50 % since 2015; section 1 is lowest every year, 5 and 7 highest.

## Next

1. The `gines.city` landing linking here; drop `noindex` and add a sitemap and an og image.
2. Headline and texts generated from the data (they are hand-written for Gines 2024 now).
3. One page per section (`/seccion/1`), with "Copiar imagen" on each chart as in the Callejero.
4. More from the census: birthplace (born in Gines, elsewhere in Sevilla, abroad), age pyramid,
   sector and occupation.
5. Mobility (Ministerio de Transportes, Gines is its own zone): where people go every morning,
   who comes in, weekdays against weekends.
6. Rent by section (MIVAU), if a bulk download exists; set against income.
7. Yearly workflow: the Atlas comes out each autumn, the census each year; rebuild and commit.
8. Section map changes: the INE redraws sections now and then; keep series comparable or say so.
