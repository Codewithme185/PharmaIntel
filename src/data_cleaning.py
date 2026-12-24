import logging
from pathlib import Path

import pandas as pd

LOGGER = logging.getLogger(__name__)

INCOME_FIELDS = {
    "Total Revenue": "revenue",
    "EBITDA": "ebitda",
    "Operating Income": "operating_profit",
    "Net Income": "net_profit",
    "Research Development": "rd_expense",
}
BALANCE_FIELDS = {
    "Total Assets": "total_assets",
    "Total Debt": "total_debt",
    "Stockholders Equity": "equity",
    "Cash And Cash Equivalents": "cash",
}
CASHFLOW_FIELDS = {
    "Capital Expenditure": "capex",
    "Operating Cash Flow": "operating_cash_flow",
}


def clean_financials(raw: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    if raw.empty:
        raise ValueError("No raw financial data to clean")

    raw["fiscal_date"] = pd.to_datetime(raw["fiscal_date"], errors="coerce")
    raw["fiscal_year"] = raw["fiscal_date"].dt.year
    records = []
    quality = []

    for _, row in raw.iterrows():
        record = {"company": row["company"], "fiscal_year": row["fiscal_year"], "source": row["source"]}
        for suffix_map in (
            {f"{k}_income": v for k, v in INCOME_FIELDS.items()},
            {f"{k}_balance": v for k, v in BALANCE_FIELDS.items()},
            {f"{k}_cashflow": v for k, v in CASHFLOW_FIELDS.items()},
        ):
            for source_col, output_col in suffix_map.items():
                value = row.get(source_col)
                record[output_col] = pd.to_numeric(value, errors="coerce") if pd.notna(value) else None

        for field in set(INCOME_FIELDS.values()) | set(BALANCE_FIELDS.values()) | set(CASHFLOW_FIELDS.values()):
            if record.get(field) is None:
                quality.append({"company": record["company"], "fiscal_year": record["fiscal_year"], "issue": f"missing_{field}", "action": "left missing; no estimate applied"})
        records.append(record)

    cleaned = pd.DataFrame(records)
    numeric_fields = (
        set(INCOME_FIELDS.values())
        | set(BALANCE_FIELDS.values())
        | set(CASHFLOW_FIELDS.values())
    )
    for field in numeric_fields:
        cleaned[field] = pd.to_numeric(cleaned[field], errors="coerce")
    cleaned = cleaned.drop_duplicates(["company", "fiscal_year"], keep="first")
    cleaned = cleaned[
        (cleaned["fiscal_year"].between(2022, 2026))
    ].sort_values(["company", "fiscal_year"])
    cleaned.to_csv(Path("data/processed/cleaned_financials.csv"), index=False)
    quality_df = pd.DataFrame(quality).drop_duplicates()
    quality_df.to_csv(Path("data/metadata/data_quality.csv"), index=False)
    return cleaned, quality_df
