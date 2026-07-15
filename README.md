# Zomato Order Status Integrity — RCA, Funnel & Fix Proposal

A root-cause analysis of a real failure pattern: delivery partners marking
"Picked Up" and "Delivered" without either actually happening, leaving
customers to chase support for a refund. Built as a product-analytics
portfolio project using SQL, Python, Excel (formulas + native charts), and
Power BI DAX.

**TL;DR:** Among orders customers never received, **85.7% were still
marked "Delivered"** — the status field isn't a reliable signal of what
happened. False-pickup rate **triples** on high-complexity addresses
(10.7% vs 3.3%). The existing OTP/photo safeguard helps (37% relative
reduction in non-receipt) but doesn't close the gap. Proposed fix:
geofence-gated status transitions + a real "can't locate restaurant"
escalation path, validated via a two-arm A/B test (~500-2,000 orders/arm
depending on target effect size).

> **Data note:** synthetic dataset (n=6,000) calibrated to be directionally
> realistic based on a real personal incident and publicly documented
> complaint patterns — not real Zomato data. The method (RCA → funnel →
> SQL → Excel/DAX metrics → fix → A/B test design) is the deliverable.

## What's in this repo

| File | Purpose |
|---|---|
| `case_study.md` | Full write-up: RCA (5 Whys + fishbone), funnel, findings, fix, A/B test design |
| `generate_data.py` | Generates the synthetic order-status dataset |
| `analysis.sql` | All SQL queries used in the analysis |
| `make_charts.py` | Builds all charts, including the fishbone RCA diagram |
| `build_excel.py` | Builds `rca_dashboard.xlsx` — live formulas, no hardcoded values |
| `rca_dashboard.xlsx` | Excel workbook: Raw Data + 3 pivot tabs + Dashboard with native charts |
| `powerbi_dax_measures.dax` | DAX measures for Power BI, with suggested visuals |
| `orders_rca.csv` | Generated dataset |
| `images/chart_*.png` | Output charts, including the fishbone diagram, referenced by `case_study.md` |
| `requirements.txt` | Python dependencies |
| `LICENSE` | MIT license |

## How to run it

```bash
pip install -r requirements.txt
python generate_data.py     # creates orders_rca.csv
python make_charts.py       # creates images/chart_1 ... chart_6 (incl. fishbone)
python build_excel.py       # creates rca_dashboard.xlsx
```

SQL directly:
```bash
sqlite3 rca_analysis.db < analysis.sql   # after loading orders_rca.csv into a table named 'orders'
```

Power BI: open Power BI Desktop, import `orders_rca.csv` (or the Raw Data
sheet from `rca_dashboard.xlsx`), rename the table `Orders`, then paste in
the measures from `powerbi_dax_measures.dax` one at a time via
Modeling → New Measure.

## Method

1. **RCA** — Five Whys + fishbone (Ishikawa) diagram across People,
   Process, Technology, and Policy/Culture branches to find the structural
   cause, not just the immediate one.
2. **Funnel** — Marked Picked Up → Actually Picked Up → Marked Delivered →
   Actually Received, to quantify the status-integrity gap directly.
3. **SQL layer** — every metric computed against a SQLite DB (see
   `analysis.sql`), not just pandas.
4. **Excel layer** — a fully formula-driven workbook (COUNTIFS/AVERAGEIFS
   against raw data, zero hardcoded results, zero formula errors) with
   native charts, so it's a legitimate "can you build a dashboard in
   Excel" artifact.
5. **Power BI layer** — the same metric set re-expressed as DAX measures,
   including time-intelligence measures for month-over-month tracking.
6. **Fix + A/B test** — geofence-gated status transitions and an
   escalation path, with a real sample-size calculation and guardrail
   metrics for validating it before shipping broadly.

## Before you publish — checklist

- [ ] Replace `[Your Name]` in `case_study.md` and this README
- [ ] Add your LinkedIn/email at the bottom of this README
- [ ] Skim `case_study.md` once end-to-end so the RCA and numbers sound like
      your own reasoning — expect to be asked to defend the 85.7% and
      10.7% figures in an interview
- [ ] Open `rca_dashboard.xlsx` once in Excel/LibreOffice to confirm the
      charts and formulas render as expected on your machine
- [ ] Optional: add a 1-2 line pinned repo description on GitHub, e.g.
      *"Root-cause analysis of a real Zomato delivery-status bug, with a
      formula-driven Excel dashboard, Power BI DAX measures, and an A/B
      test design for the fix."*
- [ ] Optional: export a couple of Excel dashboard screenshots into
      `images/` and embed them in this README, since `.xlsx` files don't
      preview inline on GitHub

## Push to GitHub

```bash
cd order-status-integrity-rca
git init
git add .
git commit -m "Order status integrity RCA and fix proposal"
git branch -M main
git remote add origin https://github.com/<your-username>/order-status-integrity-rca.git
git push -u origin main
```

## Author

[Your Name] — built as a portfolio project for Product Analyst roles.
[LinkedIn] · [Email]
