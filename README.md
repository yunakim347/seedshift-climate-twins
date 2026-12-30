# SeedShift climate twins (Australia)

For every Australian locality, this finds the towns whose **current** climate is closest to that locality's **projected 2041–2060** climate. Gardeners can use these "climate twins" to find seed varieties that already do well in the climate they will have.

## Method

1. **Data**
   - Baseline climate: WorldClim v2.1 bioclimatic variables, 1970–2000, at 10 arc-minutes (about 18 km).
   - Future climate: WorldClim CMIP6 downscaled projections for 2041–2060 under SSP2-4.5 (intermediate emissions). We average five models: ACCESS-CM2, MPI-ESM1-2-HR, EC-Earth3-Veg, MIROC6 and GISS-E2-1-G.
   - The five models cover a range of climate sensitivities. ACCESS-CM2 is an Australian model.
2. **Variables**
   - Annual mean temperature (BIO1)
   - Maximum temperature of the warmest month (BIO5)
   - Minimum temperature of the coldest month (BIO6)
   - Annual rainfall (BIO12, on a log scale so that differences are relative)
   - Rainfall seasonality (BIO15)
3. **Standardise:** each variable is divided by its standard deviation across Australian land, so all five variables carry equal weight.
4. **Match**
   - Candidate twins are 224 Australian towns from Natural Earth populated places (public domain).
   - For each locality's grid cell, we take the Euclidean distance between its 2050 climate and each town's current climate.
   - Towns within 75 km are excluded, so a twin is always somewhere else.
5. **Outputs per locality**
   - The top 5 twins.
   - The closest good twin within 500 km, since seed sharing works best nearby.
   - Model agreement for the top twin: how many of the 5 models place it in their own top 5.
   - The temperature range across the 5 models.
   - A match quality label: close (distance ≤ 0.5), fair (≤ 1.0), or no-close-twin (> 1.0). "No close twin" means no Australian town has that climate today, which happens in the hottest parts of the north.

## Validation against CSIRO

CSIRO's Climate Analogues Explorer gives these towns for Sydney (RCP4.5, 2050, maximum consensus, a CMIP5-based method that uses maximum temperature and rainfall): Newcastle, Maitland, Nelson Bay, Forster-Tuncurry, Taree, Wauchope, Port Macquarie, Kempsey and Yamba.

| Locality | Our top 5 twins | In the CSIRO list |
|---|---|---|
| Sydney | Yamba, Port Macquarie, Forster-Tuncurry, Ballina, Gold Coast | 3 of 5 |
| Eastwood | Newcastle, Taree, Forster-Tuncurry, Grafton, Kempsey | 4 of 5 (Grafton is about 50 km from Yamba) |

Our twins sit at the warmer, northern end of the CSIRO range. There are three likely reasons:
- Our baseline is older (1970–2000, against CSIRO's 1986–2005).
- CMIP6 models tend to project more warming than CMIP5 models.
- We match five variables rather than two.

## Limitations

- At 10 arc-minutes, nearby suburbs share one grid cell.
- Climate is not the only factor in growing. Soil, frost timing and day length also matter, and we treat twins as suggestions for trial plantings, not as guarantees.
- There are only 224 candidate towns, so twins are regional centres rather than small villages.
- Locality coordinates come from a community postcode dataset (matthewproctor/australianpostcodes), which has no stated licence. We plan to switch to ABS Suburbs and Localities data (CC BY 4.0) before a public release.

## Reproduce

Needs Python 3.9 or later and an internet connection. The full run takes a few minutes.

```
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
sh scripts/download_data.sh                 # source data into raw/ (about 260 MB)
python scripts/build_twins.py raw out       # writes out/twins_au.csv and out/twins_au.json
python scripts/check_results.py             # prints results for a few sample places
```

Raw data and outputs are not stored in this repository; the scripts download the data from the original sources.

## Data sources

- WorldClim v2.1 and CMIP6 downscaled data: Fick & Hijmans (2017), WorldClim 2, CC BY 4.0. https://www.worldclim.org
- Natural Earth populated places, public domain. https://www.naturalearthdata.com
- Australian postcodes and localities, community dataset. https://github.com/matthewproctor/australianpostcodes
