"""County center coordinates for the map, from the Census gazetteer.

Left join of the gazetteer onto the county table by the five-digit county code
(text). The coordinates are the gazetteer's "internal point" for each county
(INTPTLAT, INTPTLONG). Writes county_coordinates.csv to data_clean/ and, where
it exists, app/data_clean/. The raw zip is only read.
"""
import csv
import io
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data_clean" / "county_table_education.csv"
GAZ = ROOT / "data_raw" / "census_gazetteer_counties_2025_2026-10-26.zip"
NAME = "county_coordinates.csv"
OUTPUTS = [ROOT / "data_clean" / NAME, ROOT / "app" / "data_clean" / NAME]
FACTORS = ["rent_share", "mig_per_1000", "job_outlook", "education"]

with BASE.open(newline="", encoding="utf-8") as f:
    base = list(csv.DictReader(f))

with zipfile.ZipFile(GAZ) as z:
    text = z.read("2025_Gaz_counties_national.txt").decode("utf-8")
reader = csv.DictReader(io.StringIO(text), delimiter="|")
reader.fieldnames = [name.strip() for name in reader.fieldnames]
gazetteer = [{k: v.strip() for k, v in row.items()} for row in reader]
points = {r["GEOID"]: r for r in gazetteer}
assert len(points) == len(gazetteer), "gazetteer GEOID is not unique"
assert len({r["GEOID"] for r in base}) == len(base), "table GEOID is not unique"

out = []
for r in base:
    p = points.get(r["GEOID"])
    out.append({"GEOID": r["GEOID"],
                "latitude": p["INTPTLAT"] if p else "",
                "longitude": p["INTPTLONG"] if p else ""})

buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=["GEOID", "latitude", "longitude"], lineterminator="\n")
w.writeheader()
w.writerows(out)
for path in OUTPUTS:
    if path.parent.exists():
        path.write_bytes(buf.getvalue().encode("utf-8"))

keys = {r["GEOID"] for r in base}
got = {r["GEOID"] for r in out if r["latitude"] and r["longitude"]}
print("in", len(base), len(gazetteer), "out", len(out), "matched", len(base) - len(keys - set(points)))
print("unmatched table", len(keys - set(points)), "unmatched gazetteer", len(set(points) - keys))
print("with coordinates", len(got), "| ranked with coordinates",
      sum(r["GEOID"] in got for r in base if all(r[c] != "" for c in FACTORS)),
      "of", sum(all(r[c] != "" for c in FACTORS) for r in base))
