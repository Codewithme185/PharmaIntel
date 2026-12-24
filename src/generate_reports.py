from pathlib import Path
import textwrap

import pandas as pd
from openpyxl.styles import Alignment, Font, PatternFill
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas


def _fmt_pct(value: float) -> str:
    return "n/a" if pd.isna(value) else f"{value:.1%}"


def _financial_source_note(source_registry: pd.DataFrame) -> str:
    reports = source_registry.loc[
        (source_registry["source_type"] == "Annual report")
        & source_registry["source_id"].str.endswith("FY26_AR")
    ]
    names = {
        "SUN_FY26_AR": "Sun p.243",
        "CIPLA_FY26_AR": "Cipla p.353",
        "DRR_FY26_AR": "Dr Reddy's p.63",
        "LUPIN_FY26_AR": "Lupin p.242",
        "DIVI_FY26_AR": "Divi's p.110",
    }
    return "Sources: " + "; ".join(
        names.get(row.source_id, row.source_id) for row in reports.itertuples()
    )


def write_excel(
    path: Path,
    yahoo_snapshot: pd.DataFrame,
    official_financials: pd.DataFrame,
    kpis: pd.DataFrame,
    benchmark_sensitivity: pd.DataFrame,
    market: pd.DataFrame,
    quality: pd.DataFrame,
    source_registry: pd.DataFrame,
    industry: pd.DataFrame,
    opportunity_criteria: pd.DataFrame,
    hypotheses: pd.DataFrame,
    yahoo_check: pd.DataFrame,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    balanced = benchmark_sensitivity.loc[benchmark_sensitivity["scenario"] == "Balanced"]
    leader = balanced.sort_values("rank").iloc[0]["company"]
    top_opportunity = market.loc[market["scenario"] == "Balanced"].sort_values("rank").iloc[0]
    summary = pd.DataFrame([
        {"Metric": "Companies", "Value": official_financials["company"].nunique()},
        {"Metric": "Verified company-year observations", "Value": len(official_financials)},
        {"Metric": "Common fiscal periods", "Value": "FY2024-25 and FY2025-26"},
        {"Metric": "FY2026 balanced peer-screen leader", "Value": leader},
        {"Metric": "Top balanced sector opportunity", "Value": top_opportunity["segment"]},
        {"Metric": "Industry research records", "Value": len(industry)},
        {"Metric": "Prior unsupported 59.25/100 score", "Value": "Withdrawn; not reproducible"},
        {"Metric": "Licensed database access", "Value": "Not provided or used"},
        {"Metric": "Key data limitation", "Value": "One-year growth interval; EBITDA not standardized"},
    ])
    methodology = pd.DataFrame([
        {"Model": "Peer screen", "Definition": "Min-max scaled FY2025-26 revenue growth, FY2025-26 consolidated PAT margin, and FY2025-26 revenue scale; weighted 35%/40%/25% in Balanced."},
        {"Model": "Peer scenarios", "Definition": "Growth-led 55/30/15; Scale-led 20/30/50; Profitability-led 25/60/15. Scores are within-sample screening scores, not investment ratings."},
        {"Model": "Industry score", "Definition": "Analyst 1-5 ratings; higher is more favorable. Growth=credible expansion evidence; regulatory predictability=lower uncertainty; competitive attractiveness=less intense rivalry; entry feasibility=lower/manageable entry burden; India ecosystem fit=existing sector capabilities, not an unknown client's capabilities."},
        {"Model": "Industry balanced weights", "Definition": "Growth 25%; regulatory predictability 20%; competitive attractiveness 20%; entry feasibility 15%; India ecosystem fit 20%."},
        {"Model": "Industry alternatives", "Definition": "Growth-led 50/10/15/10/15; Risk-adjusted 10/35/15/25/15 in the criterion order above. These are distinct decision-maker priorities."},
        {"Model": "Metric definitions", "Definition": "Revenue is consolidated revenue from operations (Lupin sales plus other operating income); profit is consolidated profit for the year before NCI where the statement presents it."},
        {"Model": "Missing values", "Definition": "Unreported/non-comparable metrics remain blank; no zero fill or synthetic EBITDA values."},
    ])
    with pd.ExcelWriter(path, engine="openpyxl") as writer:
        summary.to_excel(writer, sheet_name="Executive Summary", index=False)
        official_financials.to_excel(writer, sheet_name="Official Financials", index=False)
        kpis.to_excel(writer, sheet_name="Financial KPIs", index=False)
        benchmark_sensitivity.to_excel(writer, sheet_name="Peer Sensitivity", index=False)
        market.to_excel(writer, sheet_name="Opportunity Scores", index=False)
        industry.to_excel(writer, sheet_name="Industry Research", index=False)
        opportunity_criteria.to_excel(writer, sheet_name="Opportunity Criteria", index=False)
        hypotheses.to_excel(writer, sheet_name="Hypothesis Tests", index=False)
        yahoo_check.to_excel(writer, sheet_name="Yahoo Cross-check", index=False)
        quality.to_excel(writer, sheet_name="Data Quality", index=False)
        source_registry.to_excel(writer, sheet_name="Source Registry", index=False)
        methodology.to_excel(writer, sheet_name="Methodology", index=False)
        yahoo_snapshot.to_excel(writer, sheet_name="Yahoo Raw Snapshot", index=False)

    workbook = __import__("openpyxl").load_workbook(path)
    for sheet in workbook.worksheets:
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        sheet.sheet_view.showGridLines = False
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
            cell.alignment = Alignment(wrap_text=True, vertical="center")
        for column in sheet.columns:
            letter = column[0].column_letter
            width = min(42, max(12, max(len(str(cell.value or "")) for cell in column[:80]) + 2))
            sheet.column_dimensions[letter].width = width
        sheet.row_dimensions[1].height = 30
    workbook.save(path)


def write_ppt(
    path: Path,
    financials: pd.DataFrame,
    peer_sensitivity: pd.DataFrame,
    market: pd.DataFrame,
    hypotheses: pd.DataFrame,
    source_registry: pd.DataFrame,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    source_note = _financial_source_note(source_registry)
    balanced = peer_sensitivity.loc[peer_sensitivity["scenario"] == "Balanced"].sort_values("rank")
    leaders = (
        peer_sensitivity.sort_values(["scenario", "rank"])
        .groupby("scenario", as_index=False)
        .first()[["scenario", "company", "weighted_score_100"]]
    )
    opportunities = market.loc[market["scenario"] == "Balanced"].sort_values("rank")
    opportunity_leaders = (
        market.sort_values(["scenario", "rank"])
        .groupby("scenario", as_index=False)
        .first()[["scenario", "segment", "weighted_score_100"]]
    )
    latest = balanced
    growth_leader = latest.sort_values("revenue_growth", ascending=False).iloc[0]
    margin_leader = latest.sort_values("net_profit_margin", ascending=False).iloc[0]
    balanced_leader = balanced.iloc[0]
    top_opportunity = opportunities.iloc[0]
    rows = [
        ("A differentiated, staged strategy is better supported than a single-company extrapolation",
         f"FY26 audit covers {financials['company'].nunique()} Indian pharma peers and {len(financials)} consolidated company-year observations."),
        (f"FY26 revenue growth spans {_fmt_pct(latest['revenue_growth'].min())} to {_fmt_pct(latest['revenue_growth'].max())}",
         f"{growth_leader['company']} leads growth; growth is one-year and not a long-run trend."),
        (f"{margin_leader['company']} leads FY26 consolidated PAT margin; {balanced_leader['company']} leads the balanced screen",
         f"Balanced weights: growth 35%, PAT margin 40%, scale 25%. Leaders by scenario: " +
         "; ".join(
             f"{r.scenario}: {r.company} ({r.weighted_score_100:.1f})"
             for r in leaders.itertuples()
         ) + "."),
        (f"{top_opportunity['segment']} ranks first only under the stated balanced assumptions",
         "Opportunity-score leaders: " + "; ".join(
             f"{r.scenario}: {r.segment} ({r.weighted_score_100:.1f})"
             for r in opportunity_leaders.itertuples()
         ) + ". Old 59.25/100 score withdrawn; replacement is assumption-led."),
        ("Evidence supports testing three hypotheses, not making causal claims",
         f"{hypotheses.iloc[0]['finding']}; {hypotheses.iloc[1]['finding']}. Divi's subgroup remains descriptive at N=1."),
        ("Decision: validate product economics, approvals, and partner access before committing capital",
         "No licensed Capital IQ, LSEG, Factiva, or D&B data were supplied or used; EBITDA is excluded from peer ranking."),
    ]
    for index, (title, body) in enumerate(rows):
        slide = prs.slides.add_slide(prs.slide_layouts[6])
        background = slide.background.fill
        background.solid()
        background.fore_color.rgb = RGBColor(247, 249, 252)
        title_box = slide.shapes.add_textbox(Inches(0.65), Inches(0.45), Inches(12.0), Inches(1.25))
        title_frame = title_box.text_frame
        title_frame.word_wrap = True
        title_frame.text = title
        for paragraph in title_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Aptos Display"
                run.font.size = Pt(27)
                run.font.bold = True
                run.font.color.rgb = RGBColor(31, 78, 121)
        body_height = 1.45 if index == 2 else 3.7
        body_box = slide.shapes.add_textbox(Inches(0.8), Inches(2.0), Inches(11.8), Inches(body_height))
        body_frame = body_box.text_frame
        body_frame.word_wrap = True
        body_frame.text = body
        for paragraph in body_frame.paragraphs:
            for run in paragraph.runs:
                run.font.name = "Aptos"
                run.font.size = Pt(20)
                run.font.color.rgb = RGBColor(45, 55, 65)
        if index == 2:
            table = slide.shapes.add_table(
                len(latest) + 1, 4, Inches(0.8), Inches(3.75), Inches(11.8), Inches(2.0)
            ).table
            headers = ["Company", "FY26 revenue (INR crore)", "FY26 growth", "FY26 PAT margin"]
            for col, header in enumerate(headers):
                table.cell(0, col).text = header
            for row_idx, row in enumerate(latest.itertuples(), start=1):
                values = [
                    row.company, f"{row.latest_revenue:,.1f}",
                    _fmt_pct(row.revenue_growth), _fmt_pct(row.net_profit_margin),
                ]
                for col, value in enumerate(values):
                    table.cell(row_idx, col).text = value
            for table_row in table.rows:
                for cell in table_row.cells:
                    for paragraph in cell.text_frame.paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(10)
        footer = slide.shapes.add_textbox(Inches(0.65), Inches(7.0), Inches(12.0), Inches(0.3))
        footer.text_frame.text = source_note if index in (1, 2, 4) else "Source: PharmaIntel analysis; see source registry for URLs, periods, definitions, and limitations."
        for paragraph in footer.text_frame.paragraphs:
            for run in paragraph.runs:
                run.font.size = Pt(8)
                run.font.color.rgb = RGBColor(90, 100, 110)
    prs.save(path)


def _draw_paragraph(
    pdf: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_chars: int = 105,
    leading: int = 14,
) -> float:
    pdf.setFont("Helvetica", 9)
    for line in textwrap.wrap(str(text), width=max_chars) or [""]:
        pdf.drawString(x, y, line)
        y -= leading
    return y


def write_pdf(
    path: Path,
    financials: pd.DataFrame,
    peer_sensitivity: pd.DataFrame,
    market: pd.DataFrame,
    hypotheses: pd.DataFrame,
    quality: pd.DataFrame,
    source_registry: pd.DataFrame,
    yahoo_check: pd.DataFrame,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4
    base = peer_sensitivity.loc[peer_sensitivity["scenario"] == "Balanced"].sort_values("rank")
    growth_leader = base.sort_values("revenue_growth", ascending=False).iloc[0]
    margin_leader = base.sort_values("net_profit_margin", ascending=False).iloc[0]
    balanced_leader = base.iloc[0]
    opportunity = market.loc[market["scenario"] == "Balanced"].sort_values("rank")
    peer_leaders = (
        peer_sensitivity.sort_values(["scenario", "rank"])
        .groupby("scenario", as_index=False)
        .first()
    )
    opportunity_leaders = (
        market.sort_values(["scenario", "rank"])
        .groupby("scenario", as_index=False)
        .first()
    )
    source_note = _financial_source_note(source_registry)
    reports = source_registry.loc[source_registry["source_type"] == "Annual report"]

    sections = [
        (
            "Executive Summary",
            [
                f"Five companies and {len(financials)} consolidated company-year observations were assessed for FY2024-25 and FY2025-26 using the latest audited annual reports.",
                f"FY26 revenue growth ranged from {_fmt_pct(base['revenue_growth'].min())} to {_fmt_pct(base['revenue_growth'].max())}; {growth_leader['company']} led growth and {margin_leader['company']} led PAT margin.",
                f"The transparent balanced peer screen ranks {balanced_leader['company']} first. The result changes under alternative growth, profitability, and scale weights; it is descriptive, not an investment recommendation.",
                "Peer-screen leaders and scores: " + "; ".join(
                    f"{r.scenario} {r.company} {r.weighted_score_100:.1f}/100"
                    for r in peer_leaders.itertuples()
                ) + ".",
                "The prior 59.25/100 opportunity score is withdrawn because its inputs and evidence were not reproducible. A separate 1-5 segment rubric replaces it.",
            ],
        ),
        (
            "Financial Findings",
            [
                f"{r.company}: revenue INR {r.latest_revenue:,.1f} crore; one-year revenue growth {_fmt_pct(r.revenue_growth)}; FY26 consolidated PAT margin {_fmt_pct(r.net_profit_margin)}."
                for r in base.itertuples()
            ] + [
                "Revenue is consolidated revenue from operations. Profit is consolidated profit for the year before non-controlling interests where the statement presents that line.",
                "Lupin revenue is reconstructed as consolidated sales plus other operating income. FY25 is the comparative shown in its FY26 annual report.",
            ],
        ),
        (
            "Industry Evidence and Opportunity",
            [
                "IBEF (updated September 2026) estimates the FY26 Indian domestic pharmaceutical market at INR 5.30 lakh crore and projects USD 130bn by 2030. This is a secondary estimate and forecast, not an observed outcome.",
                "IBEF reports FY26 pharmaceutical exports above INR 2.73 lakh crore and an approximately 8% global API share (November 2024 vintage); these estimates were not independently reconciled to government trade tables.",
                "CDSCO lists the Drugs and Cosmetics Act, 1940. Product-specific approval pathways, current amendments, GMP requirements, and state-level execution require separate regulatory diligence.",
                f"The balanced analyst rubric ranks {opportunity.iloc[0]['segment']} first. Ratings are 1-5 judgments with published criteria and alternate weights; they are not probabilities, market shares, or returns.",
                "Opportunity-score leaders and scores: " + "; ".join(
                    f"{r.scenario} {r.segment} {r.weighted_score_100:.1f}/100"
                    for r in opportunity_leaders.itertuples()
                ) + ".",
                "Divi's reports API, intermediate, nutraceutical, and custom-synthesis activity. Its model differs from the other diversified peers, which have greater finished-formulation exposure.",
            ],
        ),
        (
            "Hypothesis Testing",
            [
                f"{r.hypothesis}: {r.finding}. Business implication: {r.business_implication} Limitation: {r.limitation}"
                for r in hypotheses.itertuples()
            ] + [
                "Methods are descriptive. N=5 for company-level correlations, N=1 for the API/CDMO subgroup; there are no causal or statistical-significance claims.",
            ],
        ),
        (
            "Source Quality, Reconciliation, and Limitations",
            [
                "Yahoo FY25 revenue cross-check: "
                f"{(yahoo_check.loc[yahoo_check['metric'] == 'Revenue from operations', 'comparison_status'] == 'Matches within rounding').sum()}/5 match the FY2026 consolidated comparative within rounding."
            ] + [
                "Yahoo FY25 parent net-income cross-check: "
                f"{(yahoo_check.loc[yahoo_check['metric'] == 'Net income attributable to parent', 'comparison_status'] == 'Matches within rounding').sum()}/5 match the FY2026 comparative within rounding."
            ] + [
                "Dr. Reddy's FY25 annual report and FY26 annual report comparative differ by INR 90.40 crore (0.277%); the FY26 report notes prior-period restatements where applicable, but a specific numerical bridge was not identified. This is retained as unresolved.",
                "Five FY26 annual reports support the ten common-period observations. Four FY25 investor decks were collected; no Divi's deck was located in inspected public filings. No licensed CIQ, LSEG Workspace, Factiva, or D&B access/export was supplied or used.",
                "EBITDA values are left missing in the comparable dataset because a common definition/basis was not established. The analysis therefore ranks growth, PAT margin, and revenue scale only.",
                f"Pipeline checks passed: {(quality['status'] == 'PASS').sum()} of {len(quality)} checks; remaining rows are explicit limitations or access-status disclosures.",
                f"Official annual report records: {len(reports)} FY25/FY26 reports in the registry. {source_note}",
            ],
        ),
    ]
    for page_number, (section, paragraphs) in enumerate(sections):
        pdf.setFont("Helvetica-Bold", 18)
        pdf.setFillColorRGB(0.12, 0.28, 0.43)
        pdf.drawString(40, height - 55, "PharmaIntel | Independent Evidence Audit")
        pdf.setFont("Helvetica-Bold", 13)
        pdf.setFillColorRGB(0, 0, 0)
        pdf.drawString(40, height - 85, section)
        y = height - 112
        for paragraph in paragraphs:
            y = _draw_paragraph(pdf, paragraph, 42, y, max_chars=96, leading=13)
            y -= 9
            if y < 65:
                pdf.showPage()
                y = height - 60
                pdf.setFont("Helvetica", 9)
        pdf.setFont("Helvetica-Oblique", 8)
        pdf.drawString(40, 35, f"Page {page_number + 1} | Public-source analysis; see workbook Source Registry for URLs and page citations.")
        pdf.showPage()
    pdf.save()
