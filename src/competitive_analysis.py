import pandas as pd


BENCHMARK_SCENARIOS = {
    "Balanced": {"growth_score": 0.35, "profitability_score": 0.40, "scale_score": 0.25},
    "Growth-led": {"growth_score": 0.55, "profitability_score": 0.30, "scale_score": 0.15},
    "Scale-led": {"growth_score": 0.20, "profitability_score": 0.30, "scale_score": 0.50},
    "Profitability-led": {"growth_score": 0.25, "profitability_score": 0.60, "scale_score": 0.15},
}


def _latest_company_metrics(financials: pd.DataFrame) -> pd.DataFrame:
    df = financials.sort_values(["company", "fiscal_year"], kind="stable")
    rows = []
    for company, group in df.groupby("company", sort=False):
        group = group.dropna(subset=["revenue"])
        if group.empty:
            continue
        latest = group.iloc[-1]
        previous = group.iloc[-2] if len(group) > 1 else None
        years = latest["fiscal_year"] - previous["fiscal_year"] if previous is not None else 0
        growth = (
            (latest["revenue"] / previous["revenue"]) ** (1 / years) - 1
            if previous is not None and years > 0 and previous["revenue"] > 0
            else float("nan")
        )
        rows.append({
            "company": company,
            "latest_fiscal_year": int(latest["fiscal_year"]),
            "revenue_growth": growth,
            "net_profit_margin": (
                latest["net_profit"] / latest["revenue"]
                if pd.notna(latest.get("net_profit")) and latest["revenue"] > 0
                else float("nan")
            ),
            "latest_revenue": latest["revenue"],
        })
    return pd.DataFrame(rows)


def _minmax(series: pd.Series) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")
    minimum, maximum = values.min(), values.max()
    if pd.isna(minimum) or pd.isna(maximum):
        return pd.Series(float("nan"), index=series.index)
    if maximum == minimum:
        return pd.Series(50.0, index=series.index)
    return (values - minimum) / (maximum - minimum) * 100


def benchmark_sensitivity(financials: pd.DataFrame) -> pd.DataFrame:
    metrics = _latest_company_metrics(financials)
    metrics["growth_score"] = _minmax(metrics["revenue_growth"])
    metrics["profitability_score"] = _minmax(metrics["net_profit_margin"])
    metrics["scale_score"] = _minmax(metrics["latest_revenue"])
    records = []
    for scenario, weights in BENCHMARK_SCENARIOS.items():
        if not abs(sum(weights.values()) - 1) < 1e-9:
            raise ValueError(f"Weights for {scenario} must sum to 1")
        score = sum(metrics[name] * weight for name, weight in weights.items())
        for index, row in metrics.iterrows():
            records.append({
                **row.to_dict(),
                "scenario": scenario,
                "growth_weight": weights["growth_score"],
                "profitability_weight": weights["profitability_score"],
                "scale_weight": weights["scale_score"],
                "weighted_score_100": score.loc[index],
            })
    result = pd.DataFrame(records)
    result["rank"] = result.groupby("scenario")["weighted_score_100"].rank(
        ascending=False, method="min"
    ).astype("Int64")
    return result.sort_values(["scenario", "rank", "company"]).reset_index(drop=True)


def benchmark(financials: pd.DataFrame) -> pd.DataFrame:
    """Return the balanced, one-year descriptive peer screen."""
    result = benchmark_sensitivity(financials)
    return result.loc[result["scenario"] == "Balanced"].sort_values("rank").reset_index(drop=True)
