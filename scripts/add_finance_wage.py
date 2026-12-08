"""Join the BLS QCEW 2025 finance and insurance weekly wage onto the county table.

finance_weekly_wage = annual_avg_wkly_wage for private-sector (own_code 5),
county-level (agglvl_code 74) NAICS 52 rows. BLS marks withheld values with
disclosure_code "N" and writes the wage as 0; those become blank. The original
wage and code are kept beside it. Writes county_table_finance_wage.csv to
data_clean/ and, where it exists, app/data_clean/. Raw files are only read.
"""
import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "data_clean" / "county_table_education.csv"
QCEW = ROOT / "data_raw" / "bls_qcew_2025_annual_naics52_2026-12-08.csv"
NAME = "county_table_finance_wage.csv"
OUTPUTS = [ROOT / "data_clean" / NAME, ROOT / "app" / "data_clean" / NAME]
NEW = ["qcew_disclosure_code", "qcew_finance_employment", "qcew_weekly_wage_raw", "finance_weekly_wage"]
FOUR = ["rent_share", "mig_per_1000", "job_outlook", "education"]

with BASE.open(newline="", encoding="utf-8") as f:
    reader = csv.DictReader(f)
    base_cols = reader.fieldnames
    base = list(reader)
with QCEW.open(newline="", encoding="utf-8") as f:  # csv reads every field as text
    source = list(csv.DictReader(f))

county = [r for r in source
          if r["agglvl_code"] == "74" and r["own_code"] == "5" and not r["area_fips"].endswith("999")]
wage_by_key = {r["area_fips"]: r for r in county}
assert len(wage_by_key) == len(county), "area_fips is not unique"
assert len({r["GEOID"] for r in base}) == len(base), "GEOID is not unique"

out = []
for r in base:
    m = wage_by_key.get(r["GEOID"])
    withheld = bool(m) and m["disclosure_code"] == "N"
    show = bool(m) and not withheld
    out.append({**r,
                "qcew_disclosure_code": m["disclosure_code"] if m else "",
                "qcew_finance_employment": m["annual_avg_emplvl"] if show else "",
                "qcew_weekly_wage_raw": m["annual_avg_wkly_wage"] if m else "",
                "finance_weekly_wage": m["annual_avg_wkly_wage"] if show else ""})

for path in OUTPUTS:
    if not path.parent.exists():  # the public repo has no app/ subfolder
        continue
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=base_cols + NEW, lineterminator="\n")
        w.writeheader()
        w.writerows(out)

keys = {r["GEOID"] for r in base}
unmatched = [r for r in base if r["GEOID"] not in wage_by_key]
extra = [r for r in county if r["area_fips"] not in keys]
withheld = [r for r in out if r["qcew_disclosure_code"] == "N"]
valued = [r for r in out if r["finance_weekly_wage"] != ""]
print("filter", len(source), "->", len(county))
print("in", len(base), len(county), "out", len(out), "matched", len(base) - len(unmatched))
print("unmatched table", len(unmatched), [(r["GEOID"], r["NAME"], r["USPS"]) for r in unmatched[:3]])
print("unmatched qcew", len(extra), [r["area_fips"] for r in extra[:3]])
print("with value", len(valued), "| blank", len(out) - len(valued), "= withheld (N)", len(withheld),
      "+ no private row", len(unmatched))
print("zero left in converted column", sum(r["finance_weekly_wage"] == "0" for r in out))
other = {r["area_fips"] for r in source if r["agglvl_code"] == "74" and r["own_code"] != "5"}
print("no private row but has a government row", sum(r["GEOID"] in other for r in unmatched))
for label, group in [("published", valued), ("withheld", withheld), ("no private row", unmatched)]:
    pops = [int(r["POPESTIMATE2024"]) for r in group if r["POPESTIMATE2024"]]
    print(f"median 2024 population, {label}: {statistics.median(pops):,.0f} (n={len(pops)}, "
          f"left out for blank population {len(group) - len(pops)})")
ranked = [r for r in out if all(r[c] != "" for c in FOUR)]
five = [r for r in ranked if r["finance_weekly_wage"] != ""]
lost = [r for r in ranked if r["finance_weekly_wage"] == ""]
print("ranked now", len(ranked), "| with all five", len(five), "| would drop", len(lost),
      "(withheld", sum(r["qcew_disclosure_code"] == "N" for r in lost),
      ", no row", sum(r["GEOID"] not in wage_by_key for r in lost), ")")
big = sorted(lost, key=lambda r: -int(r["POPESTIMATE2024"]))[:3]
print("largest dropped", [(r["NAME"], r["USPS"], int(r["POPESTIMATE2024"])) for r in big])
top = sorted(ranked, key=lambda r: r["GEOID"])
for k in ["05007", "05119"]:
    r = next(r for r in out if r["GEOID"] == k)
    print(k, r["NAME"], {c: r[c] for c in NEW})
print("PR with value", sum(r["USPS"] == "PR" for r in valued), "| CT with value", sum(r["USPS"] == "CT" for r in valued))
print("rows", len(out), "cols", len(base_cols + NEW), "control total",
      sum(int(r["POPESTIMATE2024"]) for r in out if r["POPESTIMATE2024"]))
