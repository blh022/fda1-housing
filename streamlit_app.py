"""County Heroes: rank U.S. counties on five factors, weighted by what the visitor says matters."""
import html
import json
import math
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

# relative to this file, so it works wherever the app is started from
DATA = Path(__file__).parent / "data_clean" / "county_table_finance_wage.csv"
TOP_N = 25
SMALL_JOBS = 100  # below this many finance jobs, a county's average wage rests on few people
COORDINATES = Path(__file__).parent / "data_clean" / "county_coordinates.csv"
# state outlines, fetched by the visitor's browser (vega-datasets us-10m)
STATES_URL = "https://cdn.jsdelivr.net/npm/vega-datasets@v3.3.1/data/us-10m.json"
# Only the visitor's browser knows whether the state outlines reached it, so it checks for itself.
# If they did not, the page hides the map and shows the note (see "no-outlines" in the styles below).
OUTLINE_CHECK = """
<div class="outline-note" role="status"><b>Map unavailable.</b> The state outlines did not load, so the map
cannot be drawn right now. Your counties are listed in the table on the Your Heroes tab. Reload the page
to try again.</div>
<script>
(async () => {
    const giveUp = new AbortController();
    const timer = setTimeout(() => giveUp.abort(), 10000);
    let loaded = false;
    try {
        const reply = await fetch(__URL__, { signal: giveUp.signal });
        loaded = reply.ok && Boolean((await reply.json()).objects.states);
    } catch (problem) {}
    clearTimeout(timer);
    document.documentElement.classList.toggle("no-outlines", !loaded);
})();
</script>
""".replace("__URL__", json.dumps(STATES_URL))
INK = "#141414"
# a 14-point starburst, used behind the comic-book words
STAR = ", ".join(
    f"{50 + r * math.cos(math.pi * i / 14):.1f}% {50 + r * math.sin(math.pi * i / 14):.1f}%"
    for i, r in enumerate([50, 38] * 14)
)
# the comic-book details that .streamlit/config.toml cannot set
COMIC_STYLE = """
<style>
/* halftone dots around a white comic panel */
[data-testid="stApp"] {
    background-color: #FFD400;
    background-image: radial-gradient(#F29F05 25%, transparent 27%);
    background-size: 16px 16px;
}
[data-testid="stHeader"] { background: transparent; }
[data-testid="stMainBlockContainer"] {
    background: #FFFDF4; border: 4px solid #141414; box-shadow: 10px 10px 0 #141414;
    width: calc(100% - 3rem); margin: 3.5rem auto 2.5rem; padding: 2rem 2.5rem 3rem !important;
}
/* title banner */
h1 {
    color: #FFFFFF !important; background-color: #C8102E;
    background-image: radial-gradient(rgba(0, 0, 0, 0.22) 22%, transparent 24%); background-size: 11px 11px;
    border: 4px solid #141414; box-shadow: 7px 7px 0 #141414; letter-spacing: 0.04em;
    text-shadow: 3px 3px 0 #141414; padding: 0.6rem 1.4rem !important; margin-bottom: 1.2rem !important;
}
h1::before { content: "SPECIAL ISSUE #1!"; display: block; color: #FFE14D; font-size: 1.4rem; }
h3 { color: #0B4FBF !important; letter-spacing: 0.04em; padding-top: 0 !important; }
[role="tab"] p { font-family: "Bangers", sans-serif; font-size: 1.5rem; letter-spacing: 0.04em; }
/* speech bubbles: any container whose key starts with "bubble" */
[class*="st-key-bubble"] {
    position: relative; background: #FFFFFF; border: 3px solid #141414; border-radius: 26px;
    padding: 0.9rem 1.4rem; margin-bottom: 0.9rem;
}
[class*="st-key-bubble"]::after {
    content: ""; position: absolute; left: 2.6rem; bottom: -12px; width: 20px; height: 20px; background: #FFFFFF;
    border-right: 3px solid #141414; border-bottom: 3px solid #141414; transform: rotate(45deg);
}
/* comic-book words in starbursts */
.burst, .burst span { display: inline-block; clip-path: polygon(__STAR__); }
.burst { background: #141414; padding: 4px; transform: rotate(-7deg); margin-top: 1rem; }
.burst span {
    background: #FFD400; color: #141414; font-family: "Bangers", sans-serif; font-size: 1.5rem;
    line-height: 1; letter-spacing: 0.05em; padding: 1.6rem 1.8rem;
}
/* hero cards for the top three counties */
.heroes { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(290px, 100%), 1fr)); gap: 1.6rem;
          padding: 0 8px 10px 0; }
.hero { background: #FFFFFF; color: #141414; border: 4px solid #141414; box-shadow: 8px 8px 0 #141414;
        border-radius: 10px; overflow: hidden; }
.hero-top {
    background-color: #C8102E; color: #FFFFFF; border-bottom: 4px solid #141414; padding: 0.7rem 0.9rem;
    background-image: radial-gradient(rgba(0, 0, 0, 0.22) 22%, transparent 24%); background-size: 10px 10px;
    display: flex; gap: 0.7rem; align-items: center; min-height: 5.2rem;
}
.hero-rank {
    background: #FFD400; color: #141414; border: 3px solid #141414; border-radius: 50%; min-width: 3rem;
    height: 3rem; display: flex; align-items: center; justify-content: center;
    font-family: "Bangers", sans-serif; font-size: 1.5rem;
}
.hero-name { font-family: "Bangers", sans-serif; font-size: 1.7rem; line-height: 1.1; letter-spacing: 0.04em;
             text-shadow: 2px 2px 0 #141414; }
.hero-fit { background: #FFE14D; border-bottom: 3px solid #141414; padding: 0.3rem 0.9rem; font-weight: 700; }
.hero-fit b { font-family: "Bangers", sans-serif; font-weight: 400; font-size: 2rem; margin-right: 0.4rem; }
.power { padding: 0.5rem 0.9rem 0.1rem; }
.power-line { display: flex; justify-content: space-between; font-weight: 700; }
.power-bar { height: 12px; border: 2px solid #141414; border-radius: 6px; background: #FFFFFF; overflow: hidden; }
.power-bar i { display: block; height: 100%; }
.power-real { font-size: 0.85rem; line-height: 1.3; padding: 0.15rem 0 0.2rem; }
/* cards jump in when results load or change; no movement for visitors who ask for less of it */
@keyframes hero-in { from { opacity: 0; transform: scale(0.6) rotate(-4deg); } to { opacity: 1; transform: none; } }
.hero { animation: hero-in 0.45s cubic-bezier(0.2, 1.4, 0.4, 1) both; }
.hero:nth-child(2) { animation-delay: 0.15s; }
.hero:nth-child(3) { animation-delay: 0.3s; }
@media (prefers-reduced-motion: reduce) {
    .hero { animation: none; }
}
/* map and chart hover boxes: do not cut off the factor names */
#vg-tooltip-element table tr td.key { max-width: 360px !important; }
/* captions are faded by default; keep them dark enough to read */
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p { color: #2B2B2B !important; opacity: 1; }
/* the note that stands in for the map when the state outlines cannot be loaded */
.outline-note { display: none; background: #FFF3B0; color: #141414; border: 3px solid #141414;
                box-shadow: 6px 6px 0 #141414; border-radius: 10px; padding: 0.9rem 1.2rem; }
html.no-outlines .outline-note { display: block; }
html.no-outlines .st-key-county_map { display: none; }
/* phones: less frame, smaller title */
@media (max-width: 640px) {
    [data-testid="stMainBlockContainer"] { width: calc(100% - 1.2rem); padding: 1rem 0.9rem 2rem !important; }
    h1 { font-size: 2.6rem !important; padding: 0.5rem 0.8rem !important; }
    h1::before { font-size: 1.1rem; }
    /* all five tabs stay in sight, on two rows, instead of hiding behind a scroll arrow */
    [data-testid="stTabs"] [role="tablist"] { flex-wrap: wrap; height: auto; overflow: visible; row-gap: 0.3rem; }
    /* wide text tables scroll inside themselves instead of pushing the page sideways */
    [data-testid="stMarkdownContainer"] table { display: block; overflow-x: auto; }
}
/* weights, tables and charts drawn as panels */
[data-testid="stMetric"] {
    background: #FFE14D; border: 3px solid #141414; box-shadow: 4px 4px 0 #141414;
    border-radius: 8px; padding: 0.6rem 0.9rem;
}
/* a weight box shows its whole label, on two lines if it must */
[data-testid="stMetricLabel"] * { white-space: normal !important; }
@media (min-width: 641px) { [data-testid="stColumn"] [data-testid="stMetric"] { min-height: 7.2rem; } }
[data-testid="stDataFrame"], [data-testid="stVegaLiteChart"] {
    outline: 3px solid #141414; outline-offset: 3px; box-shadow: 9px 9px 0 #141414;
}
</style>
""".replace("__STAR__", STAR)
CHART_N = 10
HEROES = 3  # counties shown as hero cards
# one color per factor, and a separate pair for the two compared counties (checked for color blindness)
FACTOR_COLORS = ["#1257C9", "#D1242F", "#E09B00", "#7B3FB8", "#00856F"]
COUNTY_COLORS = ["#1257C9", "#D1242F"]
# how each factor's real value is labeled and written in the comparison
VALUE_FORMATS = {
    "rent_share": ("Rent (% of income)", "{:.2f}%"),
    "mig_per_1000": ("Net moves per 1,000 residents", "{:.2f}"),
    "job_outlook": ("Job growth 2018–2023 (% change)", "{:.2f}%"),
    "education": ("Adults 25–44 with some college (%)", "{:.2f}%"),
    "finance_weekly_wage": ("Finance wage ($/week)", "${:,.0f}"),
}

# column, slider question, superpower name, True if a higher value is better
FACTORS = [
    ("rent_share", "how much does low rent matter to you?", "Budget Shield", False),
    ("mig_per_1000", "how much does it matter that people are moving there?", "Magnetism", True),
    ("job_outlook", "how much does job growth matter to you?", "Career Rocket", True),
    ("education", "how much does it matter that young adults there studied past high school?",
     "Brain Power", True),
    ("finance_weekly_wage", "how much do high finance paychecks matter to you?",
     "Paycheck Power", True),
]
# the plain facts shown beside each superpower: nickname, real factor with unit (short), source
PLAIN = {
    "rent_share": ("rent", "Rent, % of income", "Zillow; USDA ERS"),
    "mig_per_1000": ("moves", "Net moves per 1,000", "Census Bureau"),
    "job_outlook": ("job growth", "Job growth 2018–23, %", "USDA ERS, BLS data"),
    "education": ("education", "Some college 25–44, %", "County Health Rankings"),
    "finance_weekly_wage": ("finance pay", "Finance wage, $/week", "BLS QCEW"),
}
# headings in the ranking table: superpower, then the real factor and unit, short enough to fit
HEADINGS = {
    "rent_share": "Budget Shield: rent %",
    "mig_per_1000": "Magnetism: moves/1,000",
    "job_outlook": "Career Rocket: jobs %",
    "education": "Brain Power: college %",
    "finance_weekly_wage": "Paycheck Power: pay $/wk",
}


@st.cache_data
def load_counties():
    """Counties with all five factors, each factor also scored 0 to 100."""
    table = pd.read_csv(DATA, dtype={"GEOID": str})  # keeps leading zeros
    ranked = table.dropna(subset=[column for column, *_ in FACTORS]).copy()
    for column, _, _, higher_is_better in FACTORS:
        # percent of ranked counties that are the same or worse, so the best scores 100
        ranked[f"{column}_score"] = 100 * ranked[column].rank(
            method="max", ascending=higher_is_better, pct=True
        )
    return ranked, len(table)


def on_phone(narrow, wide):
    """A chart setting that the visitor's browser picks by its window width."""
    return alt.ExprRef(expr=f"windowSize()[0] <= 640 ? {narrow} : {wide}")


def inked(chart):
    """Black, larger lettering for a chart, with room inside its panel."""
    return (
        chart.configure_axis(labelColor=INK, titleColor=INK, labelFontSize=14, titleFontSize=15)
        .configure_legend(labelColor=INK, titleColor=INK, labelFontSize=14, titleFontSize=15)
        .configure_title(color=INK, font="Bangers", fontSize=on_phone(18, 22), fontWeight="normal")
        # Streamlit's chart component needs each side named; a single number crashes it in the browser
        .properties(padding={"left": 16, "right": 16, "top": 16, "bottom": 16})
    )


def section(word, title):
    """A section heading with its comic-book word."""
    st.html(f'<div class="burst" aria-hidden="true"><span>{word}</span></div>')
    st.subheader(title)


def hero_cards(counties):
    """One card per county: rank, fit score and the five power scores with the real values behind them."""
    cards = []
    for _, county in counties.iterrows():
        powers = []
        for (column, _, name, _), color in zip(FACTORS, FACTOR_COLORS):
            value_label, value_format = VALUE_FORMATS[column]
            score = county[f"{column}_score"]
            powers.append(
                f'<div class="power"><div class="power-line"><span>{name}</span><span>{score:.1f}</span></div>'
                f'<div class="power-bar"><i style="width: {score:.1f}%; background: {color}"></i></div>'
                f'<div class="power-real">{value_label}: {value_format.format(county[column])}'
                f' · {PLAIN[column][2]}</div></div>'
            )
        cards.append(
            f'<div class="hero"><div class="hero-top"><span class="hero-rank">#{county["rank"]}</span>'
            f'<span class="hero-name">{html.escape(county["NAME"] + ", " + county["USPS"])}</span></div>'
            f'<div class="hero-fit"><b>{county["fit"]:.1f}</b>fit score (0–100)</div>{"".join(powers)}</div>'
        )
    return f'<div class="heroes">{"".join(cards)}</div>'


def power_key():
    """Which superpower is which real factor, with units and source."""
    lines = ["| Superpower | Real factor (units) | Better when | Source |", "|---|---|---|---|"]
    lines += [f"| {name} | {VALUE_FORMATS[column][0]} | {'Higher' if higher else 'Lower'} | {PLAIN[column][2]} |"
              for column, _, name, higher in FACTORS]
    return "\n".join(lines).replace("$", "\\$")  # a pair of dollar signs would be read as a formula


def show_methodology():
    """The How this works tab. Counts and examples are computed from the data as the page loads."""
    table = pd.read_csv(DATA, dtype={"GEOID": str})
    ranked, total_counties = load_counties()
    n = len(ranked)

    section("WHY?", "The question")
    with st.container(key="bubble_question"):
        st.markdown(
            "County Heroes helps a finance graduate compare U.S. counties as places to live. It ranks "
            "counties on rent, people moving in, job growth, education and pay in finance and insurance "
            "jobs, weighted by what you say matters; it does not measure home prices, and its pay figure "
            "is an average for all such jobs, not a starting salary."
        )

    section("POW!", "The five superpowers")
    st.markdown("Each superpower is a nickname for one real measure.")
    st.markdown("""
| Superpower: real factor (units) | What it measures | Better when | Source | Date |
|---|---|---|---|---|
| **Budget Shield:** rent (% of income) | A year of typical rent as a percent of median household income: 12 × monthly rent ÷ yearly income × 100 | Lower | Rent: Zillow, Zillow Observed Rent Index (ZORI), county file. Income: USDA Economic Research Service county data file (Unemployment2023.xlsx), which takes it from the Census Bureau's Small Area Income and Poverty Estimates | Rent: September 2026 (file saved October 26, 2026). Income: 2022 (file downloaded November 11, 2026) |
| **Magnetism:** net moves (per 1,000 residents) | Net moves from elsewhere in the U.S. (arrivals minus departures) per 1,000 residents: net moves ÷ residents on July 1, 2024 × 1,000. Below zero means more people left than arrived | Higher | U.S. Census Bureau, County Population Estimates, 2024 release (co-est2024-alldata) | Moves: July 1, 2023 to June 30, 2024. Residents: July 1, 2024 (file downloaded November 11, 2026) |
| **Career Rocket:** job growth 2018–2023 (% change) | Percent change in the number of employed residents, comparing annual averages | Higher | USDA Economic Research Service county data file (Unemployment2023.xlsx), which takes employment from the Bureau of Labor Statistics' Local Area Unemployment Statistics | 2018 to 2023, USDA data as of January 31, 2025 (file downloaded December 8, 2026) |
| **Brain Power:** adults 25–44 with some college (%) | Percent of adults ages 25 to 44 with some post-secondary education | Higher | University of Wisconsin Population Health Institute, 2025 County Health Rankings national data (version 4), measure "Some College" | American Community Survey 5-year estimates, 2019 to 2023 (file downloaded December 8, 2026) |
| **Paycheck Power:** finance wage (dollars per week) | Average weekly wage, in dollars per week, of private-sector jobs located in the county in BLS QCEW industry NAICS 52, which covers finance and insurance employers | Higher | U.S. Bureau of Labor Statistics, Quarterly Census of Employment and Wages (QCEW), industry 52 file | 2025 annual averages (file downloaded December 8, 2026) |
""")

    section("BAM!", "How your answers become weights")
    st.markdown(
        "You set one slider per factor, from 0 to 10. A factor's weight is its slider divided by "
        "the sum of all five sliders, so the weights always add to 100%. If all five sliders are 0, "
        "there is nothing to weigh and the ranking tab shows a message instead."
    )
    example = [10, 3, 7, 1, 4]
    lines = ["| Superpower | Real factor (units) | Source | Slider | Weight |", "|---|---|---|---|---|"]
    lines += [f"| {name} | {VALUE_FORMATS[column][0]} | {PLAIN[column][2]} | {value} "
              f"| {value} ÷ {sum(example)} = {100 * value / sum(example):.1f}% |"
              for (column, _, name, _), value in zip(FACTORS, example)]
    st.markdown("**Worked example:**\n\n" + "\n".join(lines).replace("$", "\\$"))

    section("ZAP!", "How the fit score is computed")
    st.markdown(f"""
1. **Power score (a percentile).** For each superpower, a county's score is the number of ranked counties with the same or a worse value (counting itself), divided by {n:,}, times 100. The best county scores 100 and the worst scores close to 0.
2. **Direction.** For Budget Shield (rent), a higher value is worse. For Magnetism (moves), Career Rocket (job growth), Brain Power (education) and Paycheck Power (finance pay), a lower value is worse.
3. **Fit score.** The weighted average of the five power scores: each score times its weight, added together.
4. **Rank.** Rank 1 is the highest fit score, and counties with equal fit scores share a rank. The table shows the top {TOP_N}.

The chart of the top {CHART_N} splits each fit score into weight × power score. In the comparison, "Better" is decided by the real value and the factor's direction.
""")

    # worked example: Benton County, AR with equal weights, whatever the visitor's sliders say
    score_columns = [f"{column}_score" for column, *_ in FACTORS]
    equal_fit = ranked[score_columns].mean(axis=1).round(6)
    row = ranked.index[ranked["GEOID"] == "05007"][0]
    county = ranked.loc[row]
    share = 1 / len(FACTORS)
    lines = [f"| Superpower | Benton's real value | Source | Same or worse | Power score (0–100) "
             f"| Points (score × {share:.0%}) |",
             "|---|---|---|---|---|---|"]
    for column, _, name, higher_is_better in FACTORS:
        value_label, value_format = VALUE_FORMATS[column]
        same_or_worse = int((ranked[column] <= county[column]).sum() if higher_is_better
                            else (ranked[column] >= county[column]).sum())
        score = county[f"{column}_score"]
        # a pair of dollar signs would be read as a formula, so each one is escaped
        real = f"{value_label}: {value_format.format(county[column])}".replace("$", "\\$")
        lines.append(f"| {name} | {real} | {PLAIN[column][2]} | {same_or_worse:,} "
                     f"| {same_or_worse:,} ÷ {n:,} × 100 = {score:.2f} | {share * score:.3f} |")
    points = " + ".join(f"{share * county[c]:.3f}" for c in score_columns)
    rank = int((equal_fit > equal_fit[row]).sum()) + 1
    st.markdown(f"**Worked example: Benton County, AR, with equal weights ({share:.0%} each)**\n\n"
                + "\n".join(lines))
    st.markdown(f"**Fit score** = {points} = **{equal_fit[row]:.2f}**, which is **rank {rank:,}** of {n:,}. "
                "Points are added before rounding.")

    section("LOOK!", "Reading your results")
    st.markdown(f"""
- **Hero cards** show your top {HEROES} counties, each with its rank, fit score and five power scores. Each bar fills to the power score, and the line under it gives the real value, its unit and its source.
- **Ranking table** lists your top {TOP_N} with the real values. The power key under it, which opens with a click, says what each column measures and where it comes from.
- **Map** shows the same {TOP_N} counties; hover over a dot for all five real values.
- **Bar chart** splits each of the top {CHART_N} fit scores into the points that came from each superpower.
- **Comparison** puts any two ranked counties side by side, with real values, power scores and sources.
""")

    section("UH-OH!", "Caveats")
    left_out = table[~table["GEOID"].isin(ranked["GEOID"])]
    no_rent = int(table["rent_share"].isna().sum())
    no_wage_only = int((table["rent_share"].notna() & table["finance_weekly_wage"].isna()).sum())
    state_names = {"CT": "Connecticut", "DC": "the District of Columbia", "PR": "Puerto Rico"}
    unranked = [state_names.get(code, code) for code in sorted(set(table["USPS"]) - set(ranked["USPS"]))]
    withheld = table[table["qcew_disclosure_code"] == "N"]  # BLS's code for a withheld value
    no_row = int(table["qcew_weekly_wage_raw"].isna().sum())
    # the biggest places that only the withheld wage keeps out of the ranking
    others = [column for column, *_ in FACTORS if column != "finance_weekly_wage"]
    biggest = withheld.dropna(subset=others).nlargest(3, "POPESTIMATE2024")
    places = [f"{r.NAME}, {r.USPS}" for r in biggest.itertuples()]
    small = int((ranked["qcew_finance_employment"] < SMALL_JOBS).sum())
    puerto_rico = table[table["USPS"] == "PR"]
    no_job = table[table["job_outlook"].isna()]
    connecticut = no_job[no_job["USPS"] == "CT"]
    alaska = no_job[no_job["USPS"] == "AK"]
    other_job = no_job[~no_job["USPS"].isin(["CT", "AK"])]
    no_education = table[table["education"].isna() & (table["USPS"] != "PR")]

    def listed(rows):
        return ", ".join(f"{r.NAME}, {r.USPS}" for r in rows.itertuples())

    st.markdown(f"""
- **Superpower names are playful nicknames.** Each stands for one narrow number. Brain Power, for example, counts adults with some college; it does not say how smart anyone is.
- **Only {n:,} of {total_counties:,} counties are ranked; {len(left_out):,} are left out.** A county needs all five factors. {no_rent:,} have no rent figure here, and {no_wage_only:,} more have a rent figure but no finance wage.
- **BLS withholds the finance wage for {len(withheld):,} counties to protect employers.** They include large places such as {"; ".join(places[:-1])}; and {places[-1]}, which therefore cannot be ranked. Another {no_row} counties have no private finance and insurance figure in the BLS file at all.
- **"Finance wage" is short for the wage in BLS QCEW industry NAICS 52, which covers finance and insurance employers,** so pay at insurance employers is part of the figure.
- **The wage is for jobs located in the county, not where workers live.**
- **The wage is an average across all private finance and insurance jobs, not a starting salary, and it is not adjusted for cost of living.**
- **{small} ranked counties have fewer than {SMALL_JOBS} finance jobs,** so their wage is based on a small number of jobs.
- **No county in {", ".join(unranked[:-1])} or {unranked[-1]} is ranked.** Zillow does publish rent for Connecticut's old counties, but their codes do not match the planning regions used here.
- **Puerto Rico:** {int(puerto_rico["mig_per_1000"].isna().sum())} of its {len(puerto_rico)} municipios have no population data (so no moves figure), and {int(puerto_rico["education"].isna().sum())} have no education value.
- **Job growth is missing for {len(no_job)} counties:** {len(connecticut)} Connecticut planning regions, {len(alaska)} Alaska areas ({", ".join(alaska["NAME"])}) and {listed(other_job)}.
- **Education is also missing for {listed(no_education)}.**
- **Rent is a share of the county's median household income, not of a finance salary.** The rent is from 2026 and the income from 2022, so it is not what residents pay out of current income.
- **Percentile scores are relative.** They depend on which counties are ranked and are not absolute measures: a score of 50 means middle of this group, not good or bad.
- **These are countywide figures.** They say nothing about a particular neighborhood, employer or apartment.
""")

    section("BOOM!", "Map and lettering sources")
    st.markdown("""
| Used for | Source | Date | License |
|---|---|---|---|
| Map dots (each county's center point) | U.S. Census Bureau, 2025 Gazetteer, national counties file | 2025 edition (file downloaded October 26, 2026) | U.S. government publication |
| State outlines on the map | File us-10m.json from vega-datasets version 3.3.1, supplied by the jsDelivr delivery service (cdn.jsdelivr.net). Its publisher lists as sources the TopoJSON US Atlas and the Census Bureau's cartographic boundary files | Version released October 25, 2026. The publisher gives no year for the boundaries. Your browser fetches it when you visit | ISC (TopoJSON US Atlas) |
| Headings | Bangers font by Vernon Adams, from Google Fonts | Added to Google Fonts February 9, 2011; used here since December 8, 2026 | SIL Open Font License |
| Body text | Comic Neue font by Craig Rozynski and Hrant Papazian, from Google Fonts | Added to Google Fonts March 12, 2020; used here since December 8, 2026 | SIL Open Font License |""")
    st.markdown("""
- **If the state outlines cannot be loaded,** a short note takes the map's place. The rest of the page works as usual.
- **Theme.** The comic-book look and the superpower names were made for this site.
- **Animation.** The hero cards jump into place when your results appear. If your device is set to reduce motion, they appear without moving.
""")


st.set_page_config(page_title="County Heroes", layout="wide")  # room for all columns
st.html(COMIC_STYLE)

heroes_tab, map_tab, compare_tab, charts_tab, how_tab = st.tabs(
    ["Your Heroes", "Map", "Compare", "Charts", "How this works"]
)

# filled first: the script can end early (all sliders at 0)
with how_tab:
    show_methodology()

# the sliders live here; every other tab is built from the same values in the same run
with heroes_tab:
    st.title("County Heroes")
    with st.container(key="bubble_intro"):
        st.markdown(
            "**Where should a finance graduate live?** Starting a finance career and free to choose where? "
            f"This guide ranks {len(load_counties()[0]):,} U.S. counties on five superpowers: Budget Shield "
            "(rent), Magnetism (people moving in), Career Rocket (job growth), Brain Power (education) and "
            "Paycheck Power (finance pay), based on what matters to you."
        )
    with st.container(key="bubble_start"):
        st.markdown(
            "**Start here:** move the five sliders in Step 1. Your ranking updates below, and the **Map**, "
            "**Compare** and **Charts** tabs follow along. To see where the numbers come from, open "
            "**How this works**."
        )

    section("POW!", "Step 1: Say what matters to you")
    st.write("Set how much each factor matters to you, from 0 (not at all) to 10 (a lot).")

    weights = {
        column: st.slider(
            f"{name}: {question}", 0, 10, 5, key=column,
            help=f"Real factor: {VALUE_FORMATS[column][0]}. Source: {PLAIN[column][2]}.".replace("$", "\\$"),
        )
        for column, question, name, _ in FACTORS
    }
    total = sum(weights.values())

    if total == 0:
        st.info("Move at least one slider above 0 to see a ranking.")
        for tab, what in ((map_tab, "the map"), (compare_tab, "a comparison"), (charts_tab, "the chart")):
            tab.info(f"All five sliders are at 0. Move at least one above 0 on the Your Heroes tab to see {what}.")
        st.stop()

    st.subheader("Your weights")
    for box, (column, _, name, _) in zip(st.columns(len(FACTORS)), FACTORS):
        box.metric(f"{name} ({PLAIN[column][0]})", f"{100 * weights[column] / total:.1f}%")

    ranked, all_counties = load_counties()
    ranked["fit"] = sum(ranked[f"{column}_score"] * weight for column, weight in weights.items()) / total
    # rounding first keeps counties with equal scores tied despite floating-point noise
    ranked["fit"] = ranked["fit"].round(6)
    ranked["rank"] = ranked["fit"].rank(method="min", ascending=False).astype(int)
    top = ranked.sort_values(["fit", "GEOID"], ascending=[False, True]).head(TOP_N)

    section("BAM!", f"Step 2: See your top {TOP_N} counties")
    st.markdown(f"**Your top {HEROES} heroes**")
    st.html(hero_cards(top.head(HEROES)))
    st.caption(
        f"A power score (0–100) is the percent of the {len(ranked):,} ranked counties that are the same or "
        "worse on that factor. Higher is always better, so cheaper rent scores higher."
    )
    st.dataframe(
        top[["rank", "NAME", "USPS", "fit"] + [column for column, *_ in FACTORS]],
        hide_index=True,
        height="content",  # tall enough to show every row
        column_config={
            "rank": st.column_config.NumberColumn("Rank"),
            "NAME": "County",
            "USPS": "State",
            "fit": st.column_config.NumberColumn("Fit score (0–100)", format="%.1f"),
            # short headings so every column fits; hovering a heading gives the full meaning and source
            **{
                column: st.column_config.NumberColumn(
                    HEADINGS[column],
                    format={"mig_per_1000": "%.1f", "finance_weekly_wage": "localized"}.get(column, "%.1f%%"),
                    help=f"{VALUE_FORMATS[column][0]}. Source: {PLAIN[column][2]}.".replace("$", "\\$"),
                )
                for column, *_ in FACTORS
            },
        },
    )

    with st.expander("Power key: what each column means and where it comes from"):
        st.markdown(power_key())
        st.caption(
            "Rent: a year of Zillow's typical rent (September 2026) as a share of the county's median "
            "household income (2022), not of a finance salary. Moves: net moves from elsewhere in the U.S. "
            "in the year to mid-2024 (Census Bureau). Job growth: change in employed residents (USDA "
            "Economic Research Service). Education: County Health Rankings 2025, University of Wisconsin "
            "Population Health Institute. Finance wage: average weekly pay of private-sector finance jobs "
            "located in the county, 2025 (Bureau of Labor Statistics); not a starting salary. The full "
            "definition is on How this works."
        )
    st.caption(
        f"{len(ranked):,} of {all_counties:,} counties are ranked: those with a value for all five "
        "factors. Each factor is scored against the other ranked counties, and the fit score is the "
        "weighted average of the five scores."
    )

    ranked["label"] = ranked["NAME"] + ", " + ranked["USPS"]
    names = [name for _, _, name, _ in FACTORS]

with map_tab:
    section("ZOOM!", "Where your top counties are")
    coordinates = pd.read_csv(COORDINATES, dtype={"GEOID": str})  # county codes stay text
    dots = top.merge(coordinates, on="GEOID", how="left", validate="one_to_one")
    dots["County"] = dots["NAME"] + ", " + dots["USPS"]
    for column, *_ in FACTORS:  # each real value written out with its unit, for the hover box
        dots[f"{column}_text"] = dots[column].map(VALUE_FORMATS[column][1].format)
    shown = [f"{column}_text" for column, *_ in FACTORS]
    dots = dots.rename(columns={"rank": "Rank", "fit": "Fit score"}).iloc[::-1]  # best drawn on top
    states = alt.Chart(alt.topo_feature(STATES_URL, "states")).mark_geoshape(
        fill="#FFF3B0", stroke=INK, strokeWidth=0.6
    )
    circles = alt.Chart(dots[["County", "Rank", "Fit score", "latitude", "longitude"] + shown]).mark_circle(
        size=180, opacity=1, stroke=INK, strokeWidth=1.5
    ).encode(
        longitude="longitude:Q",
        latitude="latitude:Q",
        color=alt.Color("Fit score:Q", scale=alt.Scale(zero=False, range=["#B9D2FF", "#08286B"]),
                        legend=alt.Legend(title="Fit score (points out of 100)", orient="bottom",
                                          format=".1f", gradientLength=260, titleLimit=300)),
        tooltip=["County", "Rank", alt.Tooltip("Fit score:Q", format=".2f")]
        + [alt.Tooltip(f"{column}_text:N", title=f"{name}: {PLAIN[column][1]}")
           for column, _, name, _ in FACTORS],
    )
    st.html(OUTLINE_CHECK, unsafe_allow_javascript=True)  # our own fixed script, no visitor input
    with st.container(key="county_map"):
        st.altair_chart(
            inked((states + circles).project("albersUsa").properties(
                title=[f"Top {TOP_N} counties for you,", "colored by five-factor fit score"], height=480
            )),
            width="stretch",
        )
        st.caption(
            "Each dot is a county's center point (U.S. Census Bureau gazetteer, 2025). Darker means a higher "
            f"fit score. The colors span only these {TOP_N} scores, so counties close in score can look "
            "different. Hover over a dot to see all five values; nearby dots can overlap."
        )

with charts_tab:
    section("ZAP!", f"Why your top {CHART_N} score high")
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
            "Real value": f"{VALUE_FORMATS[column][0]}: {VALUE_FORMATS[column][1].format(county[column])}",
            "Fit score": county["fit"],
        }
        for label, (_, county) in zip(best_labels, best.iterrows())
        for order, (column, _, name, _) in enumerate(FACTORS)
    ])
    # name every bar; a phone drops the word "County" (the axis title says it) to leave room for the bars
    county_axis = alt.Y("County:N", sort=best_labels, title="County", axis=alt.Axis(
        labelOverlap=False, labelLimit=on_phone(105, 260), labelFontSize=on_phone(12, 14),
        labelExpr="windowSize()[0] <= 640 ? replace(datum.label, ' County,', ',') : datum.label"))
    points_scale = alt.Scale(domain=[0, 105])  # a little room for the total at the end of a bar
    # on a phone each legend entry takes three short lines, so the bars keep their room
    one_line = json.dumps({name: f"{name}: {PLAIN[c][1]} ({PLAIN[c][2]})" for c, _, name, _ in FACTORS})
    three_lines = json.dumps({name: [f"{name}:", PLAIN[c][1], f"({PLAIN[c][2]})"] for c, _, name, _ in FACTORS})
    bars = alt.Chart(parts).mark_bar(size=24, stroke=INK, strokeWidth=1.5).encode(
        y=county_axis,
        x=alt.X("Points:Q", stack="zero", scale=points_scale, title=["Fit score", "(points out of 100)"]),
        color=alt.Color("Factor:N", scale=alt.Scale(domain=names, range=FACTOR_COLORS),
                        legend=alt.Legend(
                            orient="bottom", direction="vertical", labelLimit=700, titleLimit=700,
                            title=["Points from (superpower:", "real factor and unit, source)"],
                            labelFontSize=on_phone(12, 14), titleFontSize=on_phone(12, 15),
                            labelExpr=f"windowSize()[0] <= 640 ? {three_lines}[datum.label] "
                                      f": {one_line}[datum.label]")),
        order=alt.Order("order:Q"),
        tooltip=["County", "Factor", "Real value", alt.Tooltip("Points:Q", format=".2f"),
                 alt.Tooltip("Percentile score:Q", format=".2f"), alt.Tooltip("Fit score:Q", format=".2f")],
    )
    totals = alt.Chart(parts[parts["order"] == 0]).mark_text(align="left", dx=5, color=INK, fontSize=14).encode(
        y=county_axis,
        x=alt.X("Fit score:Q", scale=points_scale),
        text=alt.Text("Fit score:Q", format=".1f"),
    )
    st.altair_chart(
        inked((bars + totals).properties(title=[f"Top {CHART_N} counties:", "fit score points by superpower"],
                                         height=720)),
        width="stretch",
    )

# last, because picking the same county twice ends the script here
with compare_tab:
    section("WHAM!", "Step 3: Compare any two counties")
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
        {"Measure": f"Rank (of {len(ranked):,})", a: f"{first['rank']:,}", b: f"{second['rank']:,}", "Better": "",
         "Source": "All five below"},
        {"Measure": "Fit score (0–100)", a: f"{first['fit']:.2f}", b: f"{second['fit']:.2f}", "Better": "",
         "Source": "All five below"},
    ]
    for column, _, name, higher_is_better in FACTORS:
        value_label, value_format = VALUE_FORMATS[column]
        if first[column] == second[column]:
            winner = "Tie"
        else:
            winner = a if (first[column] > second[column]) == higher_is_better else b
        rows.append({"Measure": f"{name}: {value_label}", a: value_format.format(first[column]),
                     b: value_format.format(second[column]), "Better": f"✓ {winner}",
                     "Source": PLAIN[column][2]})
        rows.append({"Measure": f"{name}: power score for {PLAIN[column][0]} (0–100)",
                     a: f"{first[f'{column}_score']:.2f}", b: f"{second[f'{column}_score']:.2f}", "Better": "",
                     "Source": PLAIN[column][2]})
    st.dataframe(
        pd.DataFrame(rows), hide_index=True, height="content",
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
        x=alt.X("Factor:N", sort=names, title=["Superpower, real factor", "and unit, source"],
                axis=alt.Axis(labelLimit=240, labelOverlap=False,  # three lines under each pair of bars
                              labelAngle=on_phone(-90, 0), labelFontSize=on_phone(11, 14),  # turned to fit
                              labelExpr=json.dumps({name: [name, PLAIN[c][1], PLAIN[c][2]]
                                                    for c, _, name, _ in FACTORS}) + "[datum.label]")),
        xOffset=alt.XOffset("County:N", sort=[a, b]),
        y=alt.Y("Percentile score:Q", scale=alt.Scale(domain=[0, 108]),
                title="Power score (percentile, 0–100)"),
        tooltip=["County", "Factor", alt.Tooltip("Percentile score:Q", format=".2f"), "Real value"],
    )
    columns_chart = grouped.mark_bar(stroke=INK, strokeWidth=1.5).encode(
        color=alt.Color("County:N", scale=alt.Scale(domain=[a, b], range=COUNTY_COLORS),
                        legend=alt.Legend(orient="top", title="County", labelLimit=300, direction="vertical")),
    )
    values = grouped.mark_text(dy=-9, color=INK, fontSize=on_phone(10, 14)).encode(
        text=alt.Text("Percentile score:Q", format=".1f"))
    st.altair_chart(
        inked((columns_chart + values).properties(title=["Power scores:", f"{a} and", b], height=500)),
        width="stretch",
    )
