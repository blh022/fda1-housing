"""Rank U.S. counties on four factors, weighted by what the visitor says matters."""
from pathlib import Path

import pandas as pd
import streamlit as st

# relative to this file, so it works wherever the app is started from
DATA = Path(__file__).parent / "data_clean" / "county_table_education.csv"
TOP_N = 25

# column, slider label, short name, True if a higher value is better
FACTORS = [
    ("rent_share", "How much does low rent matter to you?", "Low rent", False),
    ("mig_per_1000", "How much does it matter that people are moving there?", "People moving in", True),
    ("job_outlook", "How much does job growth matter to you?", "Job growth", True),
    ("education", "How much does it matter that young adults there studied past high school?",
     "Education", True),
]


@st.cache_data
def load_counties():
    """Counties with all four factors, each factor also scored 0 to 100."""
    table = pd.read_csv(DATA, dtype={"GEOID": str})  # keeps leading zeros
    ranked = table.dropna(subset=[column for column, *_ in FACTORS]).copy()
    for column, _, _, higher_is_better in FACTORS:
        # percent of ranked counties that are the same or worse, so the best scores 100
        ranked[f"{column}_score"] = 100 * ranked[column].rank(
            method="max", ascending=higher_is_better, pct=True
        )
    return ranked, len(table)


st.set_page_config(page_title="Where Should a Finance Graduate Live?", layout="wide")  # room for all columns
st.title("Where Should a Finance Graduate Live?")
st.write("Set how much each factor matters to you, from 0 (not at all) to 10 (a lot).")

weights = {column: st.slider(label, 0, 10, 5, key=column) for column, label, _, _ in FACTORS}
total = sum(weights.values())

if total == 0:
    st.info("Move at least one slider above 0 to see a ranking.")
    st.stop()

st.subheader("Your weights")
for box, (column, _, name, _) in zip(st.columns(len(FACTORS)), FACTORS):
    box.metric(name, f"{100 * weights[column] / total:.1f}%")

ranked, all_counties = load_counties()
ranked["fit"] = sum(ranked[f"{column}_score"] * weight for column, weight in weights.items()) / total
# rounding first keeps counties with equal scores tied despite floating-point noise
ranked["fit"] = ranked["fit"].round(6)
ranked["rank"] = ranked["fit"].rank(method="min", ascending=False).astype(int)
top = ranked.sort_values(["fit", "GEOID"], ascending=[False, True]).head(TOP_N)

st.subheader(f"Top {TOP_N} counties for you")
st.dataframe(
    top[["rank", "NAME", "USPS", "fit", "rent_share", "mig_per_1000", "job_outlook", "education"]],
    hide_index=True,
    height=35 * (TOP_N + 1) + 3,  # tall enough to show every row
    column_config={
        "rank": st.column_config.NumberColumn("Rank"),
        "NAME": "County",
        "USPS": "State",
        "fit": st.column_config.NumberColumn("Fit score (0–100)", format="%.1f"),
        "rent_share": st.column_config.NumberColumn("Rent (% of income)", format="%.1f%%"),
        "mig_per_1000": st.column_config.NumberColumn("Net moves per 1,000 residents", format="%.1f"),
        "job_outlook": st.column_config.NumberColumn("Job growth, 2018–2023", format="%.1f%%"),
        "education": st.column_config.NumberColumn("Adults 25–44 with some college", format="%.1f%%"),
    },
)

st.caption(
    f"{len(ranked):,} of {all_counties:,} counties are ranked: those with a value for all four "
    "factors. Each factor is scored against the other ranked counties, and the fit score is the "
    "weighted average of the four scores."
)
st.caption(
    "Rent: a year of Zillow's typical rent (September 2026) as a share of the county's median "
    "household income (2022), not of a finance salary. Moves: net moves from elsewhere in the U.S. "
    "in the year to mid-2024 (Census Bureau). Job growth: change in employed residents (USDA "
    "Economic Research Service). Education: County Health Rankings 2025, University of Wisconsin "
    "Population Health Institute."
)
