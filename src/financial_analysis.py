import numpy as np
import pandas as pd


def to_inr_crore(
    value: float,
    currency: str,
    unit: str,
    fx_to_inr: float | None = None,
) -> float:
    """Convert a reported value to INR crore; foreign currency requires an explicit FX rate."""
    if pd.isna(value):
        return np.nan
    currency = currency.strip().upper()
    unit = unit.strip().lower()
    if currency != "INR":
        if fx_to_inr is None or not np.isfinite(fx_to_inr) or fx_to_inr <= 0:
            raise ValueError("A positive, explicit INR-per-currency FX rate is required")
    elif fx_to_inr is not None:
        raise ValueError("Do not provide an FX rate for INR amounts")

    amount_inr = float(value) if currency == "INR" else float(value) * fx_to_inr
    divisors = {"rupee": 10_000_000, "million": 10, "billion": 0.01, "crore": 1}
    if unit not in divisors:
        raise ValueError(f"Unsupported unit: {unit}")
    return amount_inr / divisors[unit]


def cagr(values: pd.Series, periods: pd.Series | None = None) -> float:
    values = pd.to_numeric(values, errors="coerce").dropna()
    if len(values) < 2 or values.iloc[0] <= 0 or values.iloc[-1] <= 0:
        return np.nan
    years = len(values) - 1
    if periods is not None:
        aligned = pd.DataFrame({"value": values, "period": periods.loc[values.index]})
        aligned = aligned.dropna().sort_values("period")
        if len(aligned) < 2:
            return np.nan
        years = float(aligned["period"].iloc[-1] - aligned["period"].iloc[0])
        values = aligned["value"]
    if years <= 0:
        return np.nan
    return (values.iloc[-1] / values.iloc[0]) ** (1 / years) - 1


def calculate_ebitda_margin(ebitda: pd.Series, revenue: pd.Series) -> pd.Series:
    ebitda_values = pd.to_numeric(ebitda, errors="coerce")
    revenue_values = pd.to_numeric(revenue, errors="coerce")
    return ebitda_values.div(revenue_values.where(revenue_values.ne(0)))


def calculate_kpis(financials: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    df = financials.copy()
    numeric_fields = [
        "revenue", "ebitda", "net_profit", "rd_expense", "total_assets",
        "total_debt", "equity", "capex", "operating_cash_flow",
    ]
    for field in numeric_fields:
        if field not in df:
            df[field] = np.nan
        df[field] = pd.to_numeric(df[field], errors="coerce")

    df["fiscal_year"] = pd.to_numeric(df["fiscal_year"], errors="coerce")
    df = df.sort_values(["company", "fiscal_year"], kind="stable").reset_index(drop=True)
    df["revenue_growth"] = np.nan
    for _, group in df.groupby("company", sort=False):
        observed = group.loc[group["revenue"].notna()]
        previous = observed["revenue"].shift()
        previous_year = observed["fiscal_year"].shift()
        consecutive = observed["fiscal_year"].sub(previous_year).eq(1) & previous.gt(0)
        df.loc[observed.index, "revenue_growth"] = (
            observed["revenue"].div(previous).sub(1).where(consecutive)
        )
    df["ebitda_margin"] = calculate_ebitda_margin(df["ebitda"], df["revenue"])
    df["net_profit_margin"] = df["net_profit"].div(df["revenue"].where(df["revenue"].ne(0)))
    df["rd_intensity"] = df["rd_expense"].div(df["revenue"].where(df["revenue"].ne(0)))
    df["debt_to_equity"] = df["total_debt"].div(df["equity"].where(df["equity"].ne(0)))
    df["return_on_assets"] = df["net_profit"].div(df["total_assets"].where(df["total_assets"].ne(0)))
    df["capex_to_revenue"] = df["capex"].abs().div(df["revenue"].where(df["revenue"].ne(0)))
    df["operating_cash_flow_margin"] = df["operating_cash_flow"].div(
        df["revenue"].where(df["revenue"].ne(0))
    )

    summaries = []
    for company, group in df.groupby("company", sort=False):
        observed_revenue = group.loc[group["revenue"].notna()]
        summaries.append({
            "company": company,
            "revenue_cagr": cagr(observed_revenue["revenue"], observed_revenue["fiscal_year"]),
            "latest_revenue": observed_revenue["revenue"].iloc[-1] if not observed_revenue.empty else np.nan,
            "average_ebitda_margin": group["ebitda_margin"].mean(),
            "average_net_profit_margin": group["net_profit_margin"].mean(),
            "average_rd_intensity": group["rd_intensity"].mean(),
            "average_debt_to_equity": group["debt_to_equity"].mean(),
            "average_roa": group["return_on_assets"].mean(),
        })
    return df, pd.DataFrame(summaries)
