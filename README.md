# leno-perf-lab

Proeven met rastervormen voor dieptelijnen uit de RWS-vaklodingen (20 m). De vraag is hoeveel punten en
hoeveel rekentijd nodig zijn om dieptelijnen te tekenen op 2, 4, 10 en 40 km breed beeld, per rastervorm:

| Vorm | Wat het is |
|---|---|
| current 200 m | het gemiddelde per 200 m-cel, marching squares (ter vergelijking) |
| uniform 20 m | alle 20 m-cellen, marching squares |
| quadtree | blokken die fijner worden waar de bodem varieert |
| RTIN | rechthoekige driehoeken in een vaste hiërarchie (naar de aanpak van Martini) |
| Delatin | Delaunay-driehoeken, punten toegevoegd waar de fout het grootst is (op de server gemaakt) |

De foutgrens hangt van het beeld af: 0,1 m bij 2 km, 0,25 m bij 4 km, 0,5 m bij 10 km en 1 m bij 40 km.

## Meetpagina

`docs/index.html`, via GitHub Pages. Open de pagina op een apparaat en druk op **Measure**. Per beeld en per
vorm verschijnt de gemiddelde rekentijd; **Copy results** zet de uitkomst als tekst op het klembord.

## Scripts

- `scripts/haal_20m.py`: haalt vierkante uitsneden (2049 × 2049 cellen van 20 m, 41 km) op bij Deltares OpenEarth.
- `scripts/voorbereid.py`: zet ze om naar `docs/data` (raster, masker, 200 m-raster, Delatin-meshes per tegel).
- `scripts/meet.mjs`: tellen en tijden in Node, en de lijnen voor de plaatjes.
- `scripts/plaatjes.py`: de 2 m- en 5 m-lijnen per vorm naast elkaar.

De workflow `.github/workflows/data.yml` doet dit alles en zet het resultaat in `docs/data` en `uitkomst/`.

## Bron

Rijkswaterstaat vaklodingen via Deltares OpenEarth (opendap.deltares.nl).

## Licentie

GPL-3.0-or-later.

## Compute time versus view width

- `docs/rekentijd.html`: interactive chart (served on the Pages site as `rekentijd.html`). Expected compute time per
  redraw against view width (0.5–150 km) when every n-th point of the 20 m grid is used. Three ways to set it: a table
  with a maximum time per range of view widths (with default values and a per-row "effect" note), pixels per point,
  or loose thresholds. The time model is derived from tablet measurements made with the measuring page.
- `scripts/grafieken/`: the matplotlib scripts for the static charts (time against view width, zoom level and scale;
  step that scales with the view; adjustable curve; thresholds versus a continuous rule). Run them from that folder.
  `d.py` holds the measured tablet values they use.
