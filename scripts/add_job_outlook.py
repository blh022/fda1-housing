"""Join USDA ERS employed residents onto the county table and compute job_outlook.

job_outlook = (Employed_2023 - Employed_2018) / Employed_2018 * 100, in percent,
blank where either year is blank. Reads data_clean/county_table.csv (never
changes it) and the raw USDA file; writes county_table_job_outlook.csv to
data_clean/ and an identical copy to app/data_clean/.
"""
import csv
import hashlib
import io
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data_clean" / "county_table.csv"
USDA = ROOT / "data_raw" / "usda_ers_unemployment2023_2026-12-08.xlsx"
NAME = "county_table_job_outlook.csv"
OUTPUTS = [ROOT / "data_clean" / NAME, ROOT / "app" / "data_clean" / NAME]
KEEP = ["Employed_2018", "Employed_2023"]

base_hash = hashlib.sha256(BASE.read_bytes()).hexdigest()
with BASE.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    base_cols = reader.fieldnames
    base = list(reader)

# column names are on row 5 of the first data sheet
sheet = openpyxl.load_workbook(USDA, read_only=True)["Unemployment Med HH Income"]
rows = list(sheet.iter_rows(values_only=True))
data = [dict(zip(rows[4], r)) for r in rows[5:]]
county = [d for d in data if not d["FIPS_Code"].endswith("000")]  # drops national and state rows
usda = {d["FIPS_Code"]: d for d in county}
assert len(usda) == len(county), "FIPS_Code is not unique"
assert len({r["GEOID"] for r in base}) == len(base), "GEOID is not unique"

out = []
for r in base:
    m = usda.get(r["GEOID"])
    if m:
        assert m["State"] == r["USPS"], f"state differs for {r['GEOID']}"
    e18, e23 = (m[c] if m else None for c in KEEP)
    outlook = "" if e18 in (None, "", 0) or e23 in (None, "") else round((e23 - e18) / e18 * 100, 4)
    out.append({**r,
                "Employed_2018": "" if e18 is None else int(e18),
                "Employed_2023": "" if e23 is None else int(e23),
                "job_outlook": outlook})

cols = base_cols + KEEP + ["job_outlook"]
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=cols, lineterminator="\n")
w.writeheader()
w.writerows(out)
for path in OUTPUTS:
    if not path.parent.exists():  # the public repo has no app/ subfolder
        continue
    path.write_bytes(buf.getvalue().encode("utf-8"))

assert hashlib.sha256(BASE.read_bytes()).hexdigest() == base_hash, "original table changed"

matched = [r for r in base if r["GEOID"] in usda]
unmatched_spine = [r for r in base if r["GEOID"] not in usda]
spine_keys = {r["GEOID"] for r in base}
unmatched_usda = [d for d in county if d["FIPS_Code"] not in spine_keys]
print("filter", len(data), "->", len(county))
print("in", len(base), len(county), "out", len(out), "matched", len(matched))
print("unmatched spine", len(unmatched_spine), [(r["GEOID"], r["USPS"], r["NAME"]) for r in unmatched_spine[:3]])
print("unmatched usda", len(unmatched_usda), [(d["FIPS_Code"], d["Area_Name"]) for d in unmatched_usda[:3]])
print("rows", len(out), "cols", len(cols), "control total",
      sum(int(r["POPESTIMATE2024"]) for r in out if r["POPESTIMATE2024"]))
