import logging
from datetime import date
from pathlib import Path

import pandas as pd
import yfinance as yf

LOGGER = logging.getLogger(__name__)

COMPANIES = {
    "SUNPHARMA": "SUNPHARMA.NS",
    "CIPLA": "CIPLA.NS",
    "DRREDDY": "DRREDDY.NS",
    "LUPIN": "LUPIN.NS",
    "DIVISLAB": "DIVISLAB.NS",
}


def collect_yahoo_financials(raw_dir: Path) -> pd.DataFrame:
    raw_dir.mkdir(parents=True, exist_ok=True)
    frames = []
    for company, ticker in COMPANIES.items():
        stock = yf.Ticker(ticker)
        income = stock.financials.T
        balance = stock.balance_sheet.T
        cashflow = stock.cashflow.T

        if income.empty:
            LOGGER.warning("No income statement returned for %s", company)

        for statement_name, statement in (
            ("income", income),
            ("balance", balance),
            ("cashflow", cashflow),
        ):
            if not statement.empty:
                statement.to_csv(raw_dir / f"{company}_{statement_name}.csv")

        combined = pd.concat(
            [income.add_suffix("_income"), balance.add_suffix("_balance"), cashflow.add_suffix("_cashflow")],
            axis=1,
        )
        combined["company"] = company
        combined["source"] = "Yahoo Finance (yfinance endpoint)"
        combined["retrieved_at"] = date.today().isoformat()
        frames.append(combined.reset_index().rename(columns={"index": "fiscal_date"}))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
