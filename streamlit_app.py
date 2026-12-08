"""Rank U.S. counties on four factors, weighted by what the visitor says matters."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# relative to this file, so it works wherever the app is started from
DATA = Path(__file__).parent / "data_clean" / "county_table_education.csv"
TOP_N = 25
CHART_N = 10
# one color per factor, and a separate pair for the two compared counties
FACTOR_COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600"]
COUNTY_COLORS = ["#008a17", "#6a4ce2"]
# how each factor's real value is labeled and written in the comparison
VALUE_FORMATS = {
    "rent_share": ("Rent (% of income)", "{:.2f}%"),
    "mig_per_1000": ("Net moves per 1,000 residents", "{:.2f}"),
    "job_outlook": ("Job growth, 2018–2023", "{:.2f}%"),
    "education": ("Adults 25–44 with some college", "{:.2f}%"),
}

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

ranked["label"] = ranked["NAME"] + ", " + ranked["USPS"]
names = [name for _, _, name, _ in FACTORS]

st.subheader(f"What drives the top {CHART_N}")
best = top.head(CHART_N)
best_labels = (best["NAME"] + ", " + best["USPS"]).tolist()
# points = the factor's share of the total weight x its percentile score, so a bar sums to the fit score
parts = pd.DataFrame([
    {
        "County": label,
        "Factor": name,
        "order": order,
        "Points": weights[column] / total * county[f"{column}_score"],
        "Percentile score": county[f"{column}_score"],
        "Fit score": county["fit"],
    }
    for label, (_, county) in zip(best_labels, best.iterrows())
    for order, (column, _, name, _) in enumerate(FACTORS)
])
county_axis = alt.Y("County:N", sort=best_labels, title="County", axis=alt.Axis(labelLimit=260))
points_scale = alt.Scale(domain=[0, 105])  # a little room for the total at the end of a bar
bars = alt.Chart(parts).mark_bar(size=22, stroke="white", strokeWidth=1).encode(
    y=county_axis,
    x=alt.X("Points:Q", stack="zero", scale=points_scale, title="Fit score (points out of 100)"),
    color=alt.Color("Factor:N", scale=alt.Scale(domain=names, range=FACTOR_COLORS),
                    legend=alt.Legend(orient="top", title="Points from")),
    order=alt.Order("order:Q"),
    tooltip=["County", "Factor", alt.Tooltip("Points:Q", format=".2f"),
             alt.Tooltip("Percentile score:Q", format=".2f"), alt.Tooltip("Fit score:Q", format=".2f")],
)
totals = alt.Chart(parts[parts["order"] == 0]).mark_text(align="left", dx=5, color="gray").encode(
    y=county_axis,
    x=alt.X("Fit score:Q", scale=points_scale),
    text=alt.Text("Fit score:Q", format=".1f"),
)
st.altair_chart(
    (bars + totals).properties(title=f"Top {CHART_N} counties: fit score points by factor", height=420),
    width="stretch",
)

st.subheader("Compare two counties")
by_code = ranked.set_index("GEOID")
codes = ranked.sort_values("label")["GEOID"].tolist()
picked = []
for box, title, default, key in zip(st.columns(2), ["First county", "Second county"],
                                    ["05007", "05119"], ["county_a", "county_b"]):
    picked.append(box.selectbox(title, codes, index=codes.index(default), key=key,
                                format_func=lambda code: by_code.at[code, "label"]))

if picked[0] == picked[1]:
    st.info("Pick two different counties to compare them.")
    st.stop()

first, second = (by_code.loc[code] for code in picked)
a, b = first["label"], second["label"]
rows = [
    {"Measure": f"Rank (of {len(ranked):,})", a: f"{first['rank']:,}", b: f"{second['rank']:,}", "Better": ""},
    {"Measure": "Fit score (0–100)", a: f"{first['fit']:.2f}", b: f"{second['fit']:.2f}", "Better": ""},
]
for column, _, name, higher_is_better in FACTORS:
    value_label, value_format = VALUE_FORMATS[column]
    if first[column] == second[column]:
        winner = "Tie"
    else:
        winner = a if (first[column] > second[column]) == higher_is_better else b
    rows.append({"Measure": value_label, a: value_format.format(first[column]),
                 b: value_format.format(second[column]), "Better": f"✓ {winner}"})
    rows.append({"Measure": f"{name}: percentile score", a: f"{first[f'{column}_score']:.2f}",
                 b: f"{second[f'{column}_score']:.2f}", "Better": ""})
st.dataframe(
    pd.DataFrame(rows), hide_index=True, height=35 * (len(rows) + 1) + 3,
    column_config={"Better": st.column_config.TextColumn(width=200)},  # room for a county name
)

scores = pd.DataFrame([
    {
        "County": county["label"],
        "Factor": name,
        "Percentile score": county[f"{column}_score"],
        "Real value": f"{VALUE_FORMATS[column][0]}: {VALUE_FORMATS[column][1].format(county[column])}",
    }
    for county in (first, second)
    for column, _, name, _ in FACTORS
])
grouped = alt.Chart(scores).encode(
    x=alt.X("Factor:N", sort=names, title="Factor", axis=alt.Axis(labelAngle=0)),
    xOffset=alt.XOffset("County:N", sort=[a, b]),
    y=alt.Y("Percentile score:Q", scale=alt.Scale(domain=[0, 108]),
            title="Percentile score (0–100, higher is better)"),
    tooltip=["County", "Factor", alt.Tooltip("Percentile score:Q", format=".2f"), "Real value"],
)
columns_chart = grouped.mark_bar().encode(
    color=alt.Color("County:N", scale=alt.Scale(domain=[a, b], range=COUNTY_COLORS),
                    legend=alt.Legend(orient="top", title="County", labelLimit=300)),
)
values = grouped.mark_text(dy=-7, color="gray").encode(text=alt.Text("Percentile score:Q", format=".1f"))
st.altair_chart(
    (columns_chart + values).properties(title=f"Percentile scores: {a} and {b}", height=380),
    width="stretch",
)
