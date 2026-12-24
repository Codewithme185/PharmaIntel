from pathlib import Path

import pandas as pd


OPPORTUNITY_WEIGHT_SCENARIOS = {
    "Balanced": {
        "market_growth": 0.25, "regulatory_predictability": 0.20,
        "competitive_attractiveness": 0.20, "entry_feasibility": 0.15, "india_ecosystem_fit": 0.20,
    },
    "Growth-led": {
        "market_growth": 0.50, "regulatory_predictability": 0.10,
        "competitive_attractiveness": 0.15, "entry_feasibility": 0.10, "india_ecosystem_fit": 0.15,
    },
    "Risk-adjusted": {
        "market_growth": 0.10, "regulatory_predictability": 0.35,
        "competitive_attractiveness": 0.15, "entry_feasibility": 0.25, "india_ecosystem_fit": 0.15,
    },
}


def opportunity_scores(rubric: pd.DataFrame | None = None) -> pd.DataFrame:
    if rubric is None:
        path = Path(__file__).resolve().parents[1] / "data" / "raw" / "opportunity_rubric.csv"
        rubric = pd.read_csv(path)
    criteria = list(OPPORTUNITY_WEIGHT_SCENARIOS["Balanced"])
    missing = set(criteria).difference(rubric.columns)
    if missing:
        raise ValueError(f"Opportunity rubric is missing criteria: {sorted(missing)}")
    for criterion in criteria:
        rubric[criterion] = pd.to_numeric(rubric[criterion], errors="raise")
        if not rubric[criterion].between(1, 5).all():
            raise ValueError(f"{criterion} ratings must be between 1 and 5")

    records = []
    for scenario, weights in OPPORTUNITY_WEIGHT_SCENARIOS.items():
        if not abs(sum(weights.values()) - 1) < 1e-9:
            raise ValueError(f"Weights for {scenario} must sum to 1")
        for _, row in rubric.iterrows():
            score = sum(row[criterion] * weight for criterion, weight in weights.items())
            records.append({
                **row.to_dict(),
                "scenario": scenario,
                "weighted_score_100": score / 5 * 100,
                "weight_market_growth": weights["market_growth"],
                "weight_regulatory_predictability": weights["regulatory_predictability"],
                "weight_competitive_attractiveness": weights["competitive_attractiveness"],
                "weight_entry_feasibility": weights["entry_feasibility"],
                "weight_india_ecosystem_fit": weights["india_ecosystem_fit"],
                "score_type": "Analyst assessment; not observed market share or investment return",
            })
    result = pd.DataFrame(records)
    result["rank"] = result.groupby("scenario")["weighted_score_100"].rank(
        ascending=False, method="min"
    ).astype("Int64")
    return result.sort_values(["scenario", "rank", "segment"]).reset_index(drop=True)
