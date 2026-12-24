import pandas as pd

from src.competitive_analysis import _latest_company_metrics


def _spearman(x: pd.Series, y: pd.Series) -> float:
    pair = pd.concat([x, y], axis=1).dropna()
    if len(pair) < 3:
        return float("nan")
    return float(pair.iloc[:, 0].rank().corr(pair.iloc[:, 1].rank()))


def analyze_hypotheses(financials: pd.DataFrame) -> pd.DataFrame:
    metrics = _latest_company_metrics(financials)
    growth_margin_rho = _spearman(metrics["revenue_growth"], metrics["net_profit_margin"])
    scale_growth_rho = _spearman(metrics["latest_revenue"], metrics["revenue_growth"])
    divi = metrics.loc[metrics["company"] == "Divi's Laboratories"]
    finished = metrics.loc[metrics["company"] != "Divi's Laboratories"]
    if len(divi) == 1 and len(finished) == 4:
        divi_growth = float(divi["revenue_growth"].iloc[0])
        peer_growth = float(finished["revenue_growth"].median())
        divi_margin = float(divi["net_profit_margin"].iloc[0])
        peer_margin = float(finished["net_profit_margin"].median())
        group_finding = (
            f"Divi's growth {divi_growth:.1%} vs the other-four-peer median {peer_growth:.1%}; "
            f"net margin {divi_margin:.1%} vs {peer_margin:.1%}"
        )
    else:
        group_finding = "Insufficient observations for the planned one-versus-four descriptive comparison"
        divi_growth = peer_growth = divi_margin = peer_margin = float("nan")
    rows = [
        {
            "hypothesis": "Higher FY2026 revenue growth co-occurs with higher net profit margin",
            "method": "Spearman rank correlation across company-level FY2025-26 growth and FY2025-26 net margin",
            "sample_size": int(metrics[["revenue_growth", "net_profit_margin"]].dropna().shape[0]),
            "result": growth_margin_rho,
            "finding": f"Descriptive Spearman rho={growth_margin_rho:.3f}; no significance test or causal claim",
            "business_implication": "Use growth and profitability as separate decision dimensions, not as substitutes.",
            "limitation": "Five companies, one annual growth interval, and different business mixes.",
        },
        {
            "hypothesis": "Larger FY2026 revenue scale co-occurs with higher FY2026 revenue growth",
            "method": "Spearman rank correlation across FY2026 consolidated revenue and one-year revenue growth",
            "sample_size": int(metrics[["latest_revenue", "revenue_growth"]].dropna().shape[0]),
            "result": scale_growth_rho,
            "finding": f"Descriptive Spearman rho={scale_growth_rho:.3f}; no significance test or causal claim",
            "business_implication": "Scale is not treated as a proxy for growth; evaluate segment economics separately.",
            "limitation": "Five-company cross-section; one annual interval; no control for acquisitions or FX.",
        },
        {
            "hypothesis": "Divi's API/custom-synthesis profile differs from the four diversified formulation-oriented peers",
            "method": "Compare Divi's FY2026 growth and net margin with the median of the other four companies",
            "sample_size": int(len(metrics)),
            "result": group_finding,
            "finding": group_finding,
            "business_implication": "Treat Divi's as a model-specific benchmark, not a like-for-like leader for every manufacturer.",
            "limitation": "N=1 API/CDMO-oriented company versus N=4 diversified peers with greater finished-formulation exposure; subgroup effects cannot be inferred.",
            "divi_growth": divi_growth,
            "finished_peer_median_growth": peer_growth,
            "divi_net_margin": divi_margin,
            "finished_peer_median_net_margin": peer_margin,
        },
    ]
    return pd.DataFrame(rows)
