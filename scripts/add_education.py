"""Join County Health Rankings 2025 "Some College" onto the job outlook table.

education = percent of adults ages 25-44 with some post-secondary education
("% Some College", 0 to 100), blank where the source is blank. Reads
county_table_job_outlook.csv (never changes it) and the raw workbook; writes
county_table_education.csv to data_clean/ and, where it exists, app/data_clean/.
"""
import csv
import io
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data_clean" / "county_table_job_outlook.csv"
CHR = ROOT / "data_raw" / "chr_2025_county_health_rankings_data_v4_2026-12-08.xlsx"
NAME = "county_table_education.csv"
OUTPUTS = [ROOT / "data_clean" / NAME, ROOT / "app" / "data_clean" / NAME]
NEW = ["chr_some_college", "chr_adults_25_44", "education"]
FACTORS = ["rent_share", "mig_per_1000", "job_outlook", "education"]

with BASE.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    base_cols = reader.fieldnames
    base = list(reader)

# row 1 names the measure, row 2 the data element
rows = list(openpyxl.load_workbook(CHR, read_only=True)["Select Measure Data"].iter_rows(values_only=True))
start = rows[0].index("Some College")
assert list(rows[1][start:start + 3]) == ["# Some College", "Population", "% Some College"]
assert rows[1][0] == "FIPS"
data = rows[2:]
county = [r for r in data if not r[0].endswith("000")]  # drops state rows
chr_by_key = {r[0]: r for r in county}
assert len(chr_by_key) == len(county), "FIPS is not unique"
assert len({r["GEOID"] for r in base}) == len(base), "GEOID is not unique"

out = []
for r in base:
    m = chr_by_key.get(r["GEOID"])
    num, pop, pct = m[start:start + 3] if m else (None, None, None)
    out.append({**r,
                "chr_some_college": "" if num is None else num,
                "chr_adults_25_44": "" if pop is None else pop,
                "education": "" if pct is None else round(pct, 4)})

buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=base_cols + NEW, lineterminator="\n")
w.writeheader()
w.writerows(out)
for path in OUTPUTS:
    if path.parent.exists():
        path.write_bytes(buf.getvalue().encode("utf-8"))

spine_keys = {r["GEOID"] for r in base}
unmatched_spine = [r for r in base if r["GEOID"] not in chr_by_key]
unmatched_chr = [r for r in county if r[0] not in spine_keys]
print("filter", len(data), "->", len(county))
print("in", len(base), len(county), "out", len(out), "matched", len(base) - len(unmatched_spine))
print("unmatched spine", len(unmatched_spine), [(r["GEOID"], r["NAME"]) for r in unmatched_spine[:3]])
print("unmatched source", len(unmatched_chr), [(r[0], r[2]) for r in unmatched_chr[:3]])
print("education with value", sum(r["education"] != "" for r in out), "blank", sum(r["education"] == "" for r in out))
print("all four", sum(all(r[c] != "" for c in FACTORS) for r in out))
for c in FACTORS:
    print("  has", c, sum(r[c] != "" for r in out))
for k in ["05007", "05119"]:
    r = next(r for r in out if r["GEOID"] == k)
    print(k, r["NAME"], [r[c] for c in NEW])
print("rows", len(out), "cols", len(base_cols + NEW), "control total",
      sum(int(r["POPESTIMATE2024"]) for r in out if r["POPESTIMATE2024"]))
