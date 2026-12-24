from urllib.parse import urlparse

import numpy as np
import pandas as pd

from src.financial_analysis import to_inr_crore


def validate_dataframe(df: pd.DataFrame) -> list[str]:
    errors: list[str] = []
    if df.empty:
        return ["financial dataset is empty"]
    required = {"company", "fiscal_year", "revenue"}
    missing = required.difference(df.columns)
    if missing:
        return [f"missing required columns: {sorted(missing)}"]
    if df["company"].isna().any() or df["fiscal_year"].isna().any():
        errors.append("company and fiscal_year must be populated")
    if df.duplicated(["company", "fiscal_year"]).any():
        errors.append("duplicate company/fiscal_year observations detected")
    revenue = pd.to_numeric(df["revenue"], errors="coerce")
    if (revenue.dropna() < 0).any():
        errors.append("negative revenue detected")
    if "net_profit" in df and "net_profit_margin" in df:
        expected = pd.to_numeric(df["net_profit"], errors="coerce").div(revenue.where(revenue.ne(0)))
        observed = pd.to_numeric(df["net_profit_margin"], errors="coerce")
        comparable = expected.notna() & observed.notna()
        if not np.allclose(expected[comparable], observed[comparable], rtol=1e-6, atol=1e-8):
            errors.append("net profit margin is inconsistent with net profit/revenue")
    return errors


def validate_normalization(df: pd.DataFrame) -> list[str]:
    errors: list[str] = []
    for measure in ("revenue", "net_profit", "parent_profit"):
        fields = {
            f"{measure}_reported_amount", f"{measure}_currency",
            f"{measure}_unit", f"{measure}_inr_crore",
        }
        present = fields.intersection(df.columns)
        if measure == "revenue" and present != fields:
            return [f"missing normalization fields: {sorted(fields.difference(present))}"]
        if not present:
            continue
        if present != fields:
            errors.append(f"incomplete normalization fields for {measure}")
            continue
        for index, row in df.iterrows():
            try:
                expected = to_inr_crore(
                    row[f"{measure}_reported_amount"],
                    row[f"{measure}_currency"],
                    row[f"{measure}_unit"],
                )
            except (TypeError, ValueError) as exc:
                errors.append(f"row {index} {measure}: {exc}")
                continue
            actual = pd.to_numeric(
                pd.Series([row[f"{measure}_inr_crore"]]), errors="coerce"
            ).iloc[0]
            if pd.isna(expected) and pd.isna(actual):
                continue
            if pd.isna(actual) or not np.isclose(expected, actual, rtol=1e-6, atol=1e-6):
                errors.append(
                    f"row {index}: normalized {measure} does not match reported amount/unit"
                )
    return errors


def validate_provenance(
    observations: pd.DataFrame,
    source_registry: pd.DataFrame,
) -> list[str]:
    errors: list[str] = []
    required = {"source_id", "source_page"}
    missing = required.difference(observations.columns)
    if missing:
        return [f"missing provenance fields: {sorted(missing)}"]
    if not {"source_id", "source_url"}.issubset(source_registry.columns):
        return ["source registry must contain source_id and source_url"]
    sources = source_registry.set_index("source_id")["source_url"].to_dict()
    for index, row in observations.iterrows():
        source_url = sources.get(row["source_id"])
        if not source_url:
            errors.append(f"row {index}: unknown source_id {row['source_id']!r}")
        elif urlparse(str(source_url)).scheme != "https":
            errors.append(f"row {index}: source URL must use HTTPS")
        page = pd.to_numeric(pd.Series([row["source_page"]]), errors="coerce").iloc[0]
        if pd.isna(page) or page < 1:
            errors.append(f"row {index}: source_page must be a positive physical page number")
    return errors


def validate_reference_ids(
    records: pd.DataFrame,
    source_registry: pd.DataFrame,
    reference_column: str,
) -> list[str]:
    if reference_column not in records:
        return [f"missing reference column: {reference_column}"]
    known_ids = set(source_registry["source_id"].dropna().astype(str))
    errors = []
    for index, value in records[reference_column].items():
        if pd.isna(value) or not str(value).strip():
            errors.append(f"row {index}: source reference is required")
            continue
        refs = [ref.strip() for ref in str(value).split(";") if ref.strip()]
        unknown = set(refs).difference(known_ids)
        if unknown:
            errors.append(f"row {index}: unknown source IDs {sorted(unknown)}")
    return errors
