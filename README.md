# PharmaIntel

PharmaIntel is a reproducible, public-source screening case on five Indian pharmaceutical companies. The audited financial series is sourced from FY2025-26 annual reports, not refreshed from Yahoo Finance. Yahoo is retained as a period-aligned cross-check only.

## Audit conclusion

- **10 verified consolidated company-year observations:** FY2024-25 and FY2025-26 for Sun Pharma, Cipla, Dr. Reddy's Laboratories, Lupin, and Divi's Laboratories.
- **Five FY2025-26 annual reports** anchor those observations; FY2024-25 annual reports and four FY2025 investor presentations are also retained in the source registry. No Divi's investor deck was located in the inspected public filings.
- **Dr. Reddy's FY2025 revenue discrepancy:** FY2025 report says INR 32,643.90 crore; the FY2026 comparative says INR 32,553.50 crore. Yahoo's INR 32,553.50 crore matches the FY2026 comparative. A specific INR 90.40 crore bridge was not identified; it is disclosed as unresolved.
- Yahoo FY2025 revenue and parent-attributable net-income values match the FY2026 company-report comparatives for all five peers; Dr. Reddy's separate prior-report revenue mismatch remains unresolved.
- **EBITDA is not used in peer ranking.** Reported metric definitions and consolidation bases could not be standardized across all five companies without inventing comparability.
- The previous **59.25/100** opportunity score is withdrawn. It lacked reproducible inputs. The replacement is an explicit 1-5 analyst rubric with alternative weighting scenarios.
- Divi's is an API, intermediate, nutraceutical, and custom-synthesis business; it is not a like-for-like peer to the other companies, which also have mixed portfolios but greater finished-formulation exposure. Peer scores are descriptive screens, not investment recommendations.
- No Capital IQ, LSEG Workspace, Factiva, or D&B license/export was provided or used.

## Results

| Company | FY26 revenue (INR crore) | FY26 growth vs FY25 | FY26 consolidated PAT margin |
|---|---:|---:|---:|
| Sun Pharma | 58,462.0 | 11.2% | 19.7% |
| Cipla | 28,162.6 | 2.2% | 13.7% |
| Dr. Reddy's Laboratories | 33,593.3 | 3.2% | 12.6% |
| Lupin | 27,958.0 | 23.1% | 19.2% |
| Divi's Laboratories | 10,560.0 | 12.8% | 24.3% |

The peer screen is **not universal-leader proof**: Lupin ranks first under Balanced (66.4/100) and Growth-led (77.2); Sun Pharma leads Scale-led (76.7); Divi's leads only Profitability-led (72.7). Opportunity scores likewise change with priorities: CDMO/custom synthesis is first Balanced (65), Complex Generics Growth-led (69), and Generics Risk-adjusted (65). These are within-sample or analyst-assessment scores, not investment returns.

Descriptive hypotheses: growth vs PAT margin Spearman rho **0.600**; scale vs growth rho **-0.500**; Divi's FY26 growth/margin is **12.8%/24.3%** versus the other-four-peer medians **7.2%/16.4%**. The sample is five companies (and one API/CDMO-oriented company); no causal or statistical-significance claim is made.

Source inventory: **10 annual-report documents** (five FY26 reports underpin the common series; five FY25 reports support cross-checks), **four official FY25 investor presentations** collected, and **one official CDSCO legislative listing** used. The four presentations were not used as audited financial inputs; no Divi's deck was located. IBEF supplies the secondary industry estimates.

## Project structure

- `data/raw/official_financial_observations.csv`: curated reported values, original units, normalized INR crore, definitions, and report page/source IDs.
- `data/raw/prior_report_reconciliation.csv`: prior-report FY2025 revenue comparatives and the source-specific bridge check.
- `data/raw/industry_research.csv`: structured industry facts, estimates, regulatory evidence, and caveats.
- `data/raw/opportunity_rubric.csv`: analyst ratings and evidence notes for each segment.
- `data/raw/opportunity_criteria.csv`: explicit 1-to-5 criterion definitions, directions, evidence, and assumptions.
- `data/metadata/source_registry.csv`: exact report/landing URLs, publication periods, cited physical PDF pages, local filenames, and limitations.
- `data/templates/`: blank import templates for authorized Capital IQ, LSEG Workspace, Factiva, and D&B exports.
- `src/`: normalization, KPI, source-quality validation, scenario scoring, hypothesis analysis, adapters, and report writers.
- `data/processed/`: pipeline outputs, including financial KPIs, peer sensitivity, opportunity scores, industry records, Yahoo cross-checks, and hypothesis results.
- `outputs/PharmaIntel_Financial_Model.xlsx`: multi-sheet, traceable model.
- `presentation/PharmaIntel_Consulting_Presentation.pptx`: answer-first summary with evidence footnotes.
- `reports/PharmaIntel_Research_Report.pdf`: source-led audit report.
- `dashboard/app.py`: Streamlit exploration of the same generated datasets.

## Reproduce

```powershell
python -m venv .venv
.\\.venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python main.py
python -m pytest -q
streamlit run dashboard/app.py
```

The default pipeline is deterministic and uses saved source evidence; it makes no network calls. `python main.py --refresh-yahoo` refreshes only the third-party comparison snapshot. It does not replace official-source observations.

## Analysis definitions

- Revenue is consolidated revenue from operations. Lupin's reported sales and other operating income are combined to match its disclosed revenue-from-operations line.
- Profit is consolidated profit for the year before non-controlling interests where available. Margin is profit divided by revenue.
- Growth is FY2025-26 over FY2024-25; this one-year interval is not a long-run CAGR.
- Peer scoring min-max normalizes revenue growth, PAT margin, and revenue scale across the five peers. Balanced weights are 35% / 40% / 25%; alternative scenarios are saved in `data/processed/benchmark_sensitivity.csv`.
- Industry scoring uses evidence-noted analyst ratings from 1 to 5. Criteria are growth evidence, regulatory predictability, competitive attractiveness, entry feasibility (higher means a more manageable burden), and fit with India's existing capabilities (not an unknown client's capabilities). Scores are sensitivity tools, not measured market shares, probabilities, or returns.
- Industry weights in criterion order: Balanced 25/20/20/15/20; Growth-led 50/10/15/10/15; Risk-adjusted 10/35/15/25/15. Alternate scenarios are in `data/processed/opportunity_scoring.csv`.
- Hypotheses use descriptive Spearman rank correlations and a one-versus-four subgroup comparison. N=5 and N=1 limit interpretation; no causal or significance claims are made.
- Missing or non-comparable values remain blank. Foreign-currency conversion requires an explicit FX rate.

## Authorized vendor exports

The adapters in `src/csv_adapters.py` normalize user-supplied CSV exports only; they do not connect to vendor platforms. Each import requires an explicit `authorized_export=True` confirmation and a caller-provided column map. Use the appropriate template under `data/templates/`, preserve the vendor's source reference and page/document identifier, and comply with the applicable license. The existence of an adapter is not evidence of database access or prior user experience.

## Limitations

Annual-report comparative values are used to align periods, but the Dr. Reddy's FY2025 restatement difference remains unexplained. EBITDA, long-run like-for-like company growth, and sector-specific product economics are not ranked. IBEF market figures are secondary estimates/projections; the CDSCO Acts page is not a complete product-approval guide. Direct attachment URLs were not retained for every archived BSE filing, so the source registry links to the official issuer filing page where needed and identifies the exact report and physical page. Downloaded third-party annual reports and presentation PDFs are not redistributed in this repository; `local_file` values in the source registry document the audit workspace archive, while the recorded official URLs provide the source trail.
