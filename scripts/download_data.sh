#!/bin/sh
# Downloads all source data into raw/ (about 260 MB). Safe to re-run.
set -e
mkdir -p raw && cd raw
BASE=https://geodata.ucdavis.edu
[ -f wc2.1_10m_bio.zip ] || curl -L -o wc2.1_10m_bio.zip $BASE/climate/worldclim/2_1/base/wc2.1_10m_bio.zip
unzip -oq wc2.1_10m_bio.zip -d cur
for M in ACCESS-CM2 MPI-ESM1-2-HR EC-Earth3-Veg MIROC6 GISS-E2-1-G; do
  [ -f fut_$M.tif ] || curl -L -o fut_$M.tif $BASE/cmip6/10m/$M/ssp245/wc2.1_10m_bioc_${M}_ssp245_2041-2060.tif
done
[ -f ne_places.geojson ] || curl -L -o ne_places.geojson https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_populated_places_simple.geojson
[ -f au_postcodes.csv ] || curl -L -o au_postcodes.csv https://raw.githubusercontent.com/matthewproctor/australianpostcodes/master/australian_postcodes.csv
echo "Done. Files in raw/:"; ls -lh
