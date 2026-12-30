"""Print twins for a few places so results can be compared with the published run."""
import csv, sys
path = sys.argv[1] if len(sys.argv) > 1 else "out/twins_au.csv"
rows = {(r["locality"], r["state"]): r for r in csv.DictReader(open(path))}
for k in [("Eastwood", "NSW"), ("Sydney", "NSW"), ("Brisbane", "QLD"), ("Canberra", "ACT"), ("Hobart", "TAS")]:
    r = rows[k]
    print(f'{k[0]:10s} {r["temp_now_C"]} -> {r["temp_2050_C"]} C | 1. {r["twin1"]} ({r["twin1_models_agree"]} models) | '
          f'{r["twin2"]}, {r["twin3"]}, {r["twin4"]}, {r["twin5"]} | {r["match_quality"]}')
