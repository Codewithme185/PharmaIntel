import sys
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

st.set_page_config(page_title="PharmaIntel Audit", layout="wide")
st.title("PharmaIntel | Indian Pharmaceutical Market")
st.caption(
    "Source-led financial screen using audited FY2025-26 reports. "
    "Scores are descriptive/assumption-based, not investment recommendations."
)

files = {
    "kpis": ROOT / "data" / "processed" / "financial_kpis.csv",
    "peer": ROOT / "data" / "processed" / "benchmark_sensitivity.csv",
    "opportunities": ROOT / "data" / "processed" / "opportunity_scoring.csv",
    "industry": ROOT / "data" / "processed" / "industry_research.csv",
    "criteria": ROOT / "data" / "processed" / "opportunity_criteria.csv",
    "hypotheses": ROOT / "data" / "processed" / "hypothesis_results.csv",
    "yahoo": ROOT / "data" / "processed" / "yahoo_cross_validation.csv",
    "sources": ROOT / "data" / "metadata" / "source_registry.csv",
    "quality": ROOT / "data" / "metadata" / "data_quality.csv",
}
missing_files = [name for name, path in files.items() if not path.exists()]
if missing_files:
    st.error("Run `python main.py` before starting the dashboard. Missing: " + ", ".join(missing_files))
    st.stop()

data = {name: pd.read_csv(path) for name, path in files.items()}
page = st.sidebar.radio(
    "Page",
    [
        "Executive Overview",
        "Financial Performance",
        "Peer Benchmark Sensitivity",
        "Industry Opportunities",
        "Hypotheses and Sources",
    ],
)

if page == "Executive Overview":
    kpis = data["kpis"]
    balanced = data["peer"].loc[data["peer"]["scenario"] == "Balanced"].sort_values("rank")
    industry = data["opportunities"].loc[
        data["opportunities"]["scenario"] == "Balanced"
    ].sort_values("rank")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Companies", int(kpis["company"].nunique()))
    c2.metric("Verified observations", len(kpis))
    c3.metric("Balanced peer-screen leader", balanced.iloc[0]["company"])
    c4.metric("Top industry segment", industry.iloc[0]["segment"])
    st.subheader("Answer first")
    st.write(
        "FY26 performance is mixed: growth, profitability, and scale identify different leaders. "
        "Divi's is an API/custom-synthesis business and should not be treated as a like-for-like "
        "peer to companies with greater finished-formulation exposure. The previous 59.25/100 score is withdrawn."
    )
    st.info(
        "Common financial comparison: consolidated FY2024-25 and FY2025-26, sourced from five "
        "FY26 annual reports. EBITDA is excluded from peer scoring because definitions were not standardized."
    )
    st.dataframe(data["quality"], use_container_width=True, hide_index=True)

elif page == "Financial Performance":
    kpis = data["kpis"]
    st.subheader("Consolidated revenue (INR crore)")
    st.line_chart(kpis.pivot(index="fiscal_year", columns="company", values="revenue"))
    st.subheader("Year-on-year revenue growth")
    st.bar_chart(kpis.pivot(index="company", columns="fiscal_year", values="revenue_growth"))
    st.subheader("Net profit margin")
    st.bar_chart(kpis.pivot(index="company", columns="fiscal_year", values="net_profit_margin"))
    st.caption(
        "PAT is consolidated profit for the year before non-controlling interests where available. "
        "Blank EBITDA is intentionally not imputed."
    )
    st.dataframe(
        kpis[[
            "company", "period_label", "revenue", "net_profit", "revenue_growth",
            "net_profit_margin", "ebitda_margin", "source_id", "source_page",
        ]],
        use_container_width=True,
        hide_index=True,
    )

elif page == "Peer Benchmark Sensitivity":
    sensitivity = data["peer"]
    scenario = st.selectbox("Weighting scenario", sensitivity["scenario"].drop_duplicates())
    result = sensitivity.loc[sensitivity["scenario"] == scenario].sort_values("rank")
    st.caption(
        "Scores are min-max normalized within these five peers. Balanced weights are 35% growth, "
        "40% FY26 PAT margin, and 25% FY26 revenue scale. Results are sensitive to these choices."
    )
    st.bar_chart(result.set_index("company")[["weighted_score_100"]])
    st.dataframe(result, use_container_width=True, hide_index=True)

elif page == "Industry Opportunities":
    scores = data["opportunities"]
    scenario = st.selectbox("Opportunity weighting", scores["scenario"].drop_duplicates())
    result = scores.loc[scores["scenario"] == scenario].sort_values("rank")
    st.caption(
        "Analyst 1-5 ratings are assumption-based. Higher competitive-attractiveness means "
        "more favorable competition; higher entry-feasibility means a more manageable entry burden. "
        "Ecosystem fit is not client-specific. The score is not a market share, probability, or return."
    )
    st.bar_chart(result.set_index("segment")[["weighted_score_100"]])
    st.dataframe(result, use_container_width=True, hide_index=True)
    st.subheader("Scoring criterion definitions")
    st.dataframe(data["criteria"], use_container_width=True, hide_index=True)
    st.subheader("Structured industry evidence")
    st.dataframe(data["industry"], use_container_width=True, hide_index=True)

else:
    st.subheader("Descriptive hypothesis tests")
    st.dataframe(data["hypotheses"], use_container_width=True, hide_index=True)
    st.caption("N=5 for correlations and N=1 API/CDMO comparator; no causal claims.")
    st.subheader("Yahoo Finance cross-check")
    st.dataframe(data["yahoo"], use_container_width=True, hide_index=True)
    st.subheader("Sources and access status")
    st.dataframe(
        data["sources"][[
            "source_id", "source_type", "source_name", "source_url",
            "local_file", "source_pages", "data_limitations", "usage_status",
        ]],
        use_container_width=True,
        hide_index=True,
    )
