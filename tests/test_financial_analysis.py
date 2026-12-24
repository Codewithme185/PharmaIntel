import numpy as np
import pandas as pd
import pytest

from src.competitive_analysis import benchmark_sensitivity
from src.csv_adapters import import_authorized_csv
from src.financial_analysis import (
    calculate_ebitda_margin,
    calculate_kpis,
    cagr,
    to_inr_crore,
)
from src.hypothesis_testing import analyze_hypotheses
from src.market_analysis import opportunity_scores
from main import build_yahoo_cross_validation
from src.validation import (
    validate_dataframe,
    validate_normalization,
    validate_provenance,
    validate_reference_ids,
)


def test_cagr_uses_actual_period_interval_and_rejects_nonpositive_values():
    assert cagr(pd.Series([100, 121]), pd.Series([2024, 2026])) == pytest.approx(0.1)
    assert np.isnan(cagr(pd.Series([100])))
    assert np.isnan(cagr(pd.Series([100, 0])))


def test_growth_margin_and_missing_values_are_not_filled_with_zero():
    financials = pd.DataFrame([
        {"company": "A", "fiscal_year": 2024, "revenue": 100, "net_profit": 10, "ebitda": 20},
        {"company": "A", "fiscal_year": 2025, "revenue": np.nan, "net_profit": 5, "ebitda": 3},
        {"company": "A", "fiscal_year": 2026, "revenue": 121, "net_profit": 12.1, "ebitda": np.nan},
    ])
    kpis, summary = calculate_kpis(financials)
    assert np.isnan(kpis.loc[kpis["fiscal_year"] == 2025, "revenue_growth"].iloc[0])
    assert np.isnan(kpis.loc[kpis["fiscal_year"] == 2026, "revenue_growth"].iloc[0])
    assert np.isnan(kpis.loc[kpis["fiscal_year"] == 2026, "ebitda_margin"].iloc[0])
    assert summary.loc[0, "revenue_cagr"] == pytest.approx(0.1)


def test_consecutive_fiscal_year_revenue_growth():
    financials = pd.DataFrame([
        {"company": "A", "fiscal_year": 2025, "revenue": 100, "net_profit": 10},
        {"company": "A", "fiscal_year": 2026, "revenue": 125, "net_profit": 15},
    ])
    kpis, summary = calculate_kpis(financials)
    assert kpis.loc[1, "revenue_growth"] == pytest.approx(0.25)
    assert summary.loc[0, "revenue_cagr"] == pytest.approx(0.25)


def test_ebitda_margin_handles_missing_and_zero_revenue():
    margins = calculate_ebitda_margin(
        pd.Series([20, 5, np.nan]), pd.Series([100, 0, 50])
    )
    assert margins.iloc[0] == pytest.approx(0.2)
    assert np.isnan(margins.iloc[1])
    assert np.isnan(margins.iloc[2])


@pytest.mark.parametrize(
    "value,currency,unit,fx,expected",
    [
        (100, "INR", "million", None, 10),
        (10_000_000, "INR", "rupee", None, 1),
        (1, "USD", "million", 83, 8.3),
        (3, "INR", "crore", None, 3),
    ],
)
def test_currency_and_unit_conversions(value, currency, unit, fx, expected):
    assert to_inr_crore(value, currency, unit, fx) == pytest.approx(expected)


def test_foreign_currency_requires_explicit_fx_and_inr_rejects_fx():
    with pytest.raises(ValueError, match="explicit INR-per-currency"):
        to_inr_crore(1, "USD", "million")
    with pytest.raises(ValueError, match="Do not provide an FX rate"):
        to_inr_crore(1, "INR", "crore", 83)


def test_duplicate_observations_and_inconsistent_margins_are_flagged():
    duplicate = pd.DataFrame([
        {"company": "A", "fiscal_year": 2025, "revenue": 100, "net_profit": 10, "net_profit_margin": 0.1},
        {"company": "A", "fiscal_year": 2025, "revenue": 100, "net_profit": 10, "net_profit_margin": 0.2},
    ])
    errors = validate_dataframe(duplicate)
    assert any("duplicate" in error for error in errors)
    assert any("inconsistent" in error for error in errors)


def test_financial_source_normalization_and_provenance_are_validated():
    observations = pd.DataFrame([{
        "revenue_reported_amount": 100,
        "revenue_currency": "INR",
        "revenue_unit": "million",
        "revenue_inr_crore": 10,
        "source_id": "REPORT",
        "source_page": 5,
    }])
    registry = pd.DataFrame([{
        "source_id": "REPORT",
        "source_url": "https://example.org/report.pdf",
    }])
    assert validate_normalization(observations) == []
    assert validate_provenance(observations, registry) == []
    observations.loc[0, "revenue_inr_crore"] = 9
    observations.loc[0, "source_page"] = 0
    assert validate_normalization(observations)
    assert any("positive physical page" in error for error in validate_provenance(observations, registry))


def test_official_dataset_has_ten_source_linked_company_periods():
    official = pd.read_csv("data/raw/official_financial_observations.csv")
    sources = pd.read_csv("data/metadata/source_registry.csv")
    assert official[["company", "fiscal_year"]].duplicated().sum() == 0
    assert len(official) == 10
    assert validate_normalization(official) == []
    assert validate_provenance(official, sources) == []
    assert validate_reference_ids(
        pd.read_csv("data/raw/industry_research.csv"), sources, "source_id"
    ) == []
    assert validate_reference_ids(
        pd.read_csv("data/raw/opportunity_rubric.csv"), sources, "source_ids"
    ) == []
    assert validate_reference_ids(
        pd.read_csv("data/raw/prior_report_reconciliation.csv"), sources, "source_id"
    ) == []


def test_yahoo_comparison_preserves_dr_reddy_prior_report_difference():
    yahoo = pd.read_csv("data/raw/all_company_financials.csv")
    official = pd.read_csv("data/raw/official_financial_observations.csv")
    prior = pd.read_csv("data/raw/prior_report_reconciliation.csv")
    result = build_yahoo_cross_validation(yahoo, official, prior)
    assert len(result) == 10
    assert result["difference_inr_crore"].abs().max() == pytest.approx(0)
    parent_income = result.loc[result["metric"] == "Net income attributable to parent"]
    assert len(parent_income) == 5
    assert parent_income["comparison_status"].eq("Matches within rounding").all()
    row = result.loc[
        (result["company"] == "Dr. Reddy's Laboratories")
        & (result["metric"] == "Revenue from operations")
    ].iloc[0]
    assert row["difference_inr_crore"] == pytest.approx(0)
    assert row["prior_report_difference_inr_crore"] == pytest.approx(-90.4)
    assert row["prior_report_source_page"] == 176
    assert "unresolved" in row["comparison_status"]


def test_peer_sensitivity_has_alternative_leaders_and_divis_is_not_universal():
    official = pd.read_csv("data/raw/official_financial_observations.csv")
    financials = official.rename(columns={
        "revenue_inr_crore": "revenue",
        "net_profit_inr_crore": "net_profit",
    })
    result = benchmark_sensitivity(financials)
    leaders = result.loc[result["rank"] == 1].groupby("scenario")["company"].first()
    assert leaders.nunique() > 1
    assert (leaders != "Divi's Laboratories").any()
    assert result["weighted_score_100"].between(0, 100).all()


def test_opportunity_scores_expose_assumptions_and_sensitivity():
    scores = opportunity_scores(pd.read_csv("data/raw/opportunity_rubric.csv"))
    assert scores["scenario"].nunique() == 3
    assert scores["segment"].nunique() == 5
    assert scores["weighted_score_100"].between(0, 100).all()
    assert scores["score_type"].str.contains("Analyst assessment").all()
    leaders = scores.loc[scores["rank"] == 1].groupby("scenario")["segment"].first()
    assert leaders.nunique() > 1


def test_hypotheses_are_descriptive_with_small_sample_warning():
    official = pd.read_csv("data/raw/official_financial_observations.csv")
    financials = official.rename(columns={
        "revenue_inr_crore": "revenue",
        "net_profit_inr_crore": "net_profit",
    })
    results = analyze_hypotheses(financials)
    assert len(results) == 3
    assert results.iloc[0]["sample_size"] == 5
    assert "no significance test" in results.iloc[0]["finding"]
    assert "N=1" in results.iloc[2]["limitation"]


@pytest.mark.parametrize("vendor", ["capital_iq", "lseg_workspace", "factiva", "dnb"])
def test_authorized_vendor_csv_adapter_requires_confirmation(tmp_path, vendor):
    path = tmp_path / "export.csv"
    pd.DataFrame({"Name": ["A"], "Value": [1]}).to_csv(path, index=False)
    mapping = {"company": "Name", "value": "Value"}
    with pytest.raises(PermissionError):
        import_authorized_csv(path, vendor, mapping, ["company", "value"])
    imported = import_authorized_csv(
        path, vendor, mapping, ["company", "value"], authorized_export=True
    )
    assert imported.loc[0, "source_vendor"] == vendor
    assert imported.loc[0, "company"] == "A"
