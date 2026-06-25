# FP&A Variance Narrator

> Automated QoQ variance analysis and plain-English commentary for any public company — built for FP&A workflows, deployable as a live web app.

**[▶ Launch the live app →](https://fpa-variance-narrator.streamlit.app)**

---

## What It Does

A significant share of FP&A analyst time goes into writing "why did this number move" commentary for management decks and board reports. This tool automates the first draft.

Given any public ticker, it:

1. Pulls live quarterly financials from SEC filings via Yahoo Finance (free, no API key)
2. Computes $ and % QoQ variance across key income statement line items
3. Flags movements that exceed a configurable materiality threshold
4. Generates a plain-English narrative ready to paste into a board deck
5. Renders interactive charts and a 4-quarter trend view
6. Exports structured CSV + text report

The Streamlit app gives a Finance leader or CFO the full report in under 10 seconds — no terminal, no code.

---

## Live App

```
streamlit run app.py
```

Or deploy to [Streamlit Cloud](https://streamlit.io/cloud) — `app.py` + `requirements.txt` are all that's needed.

**App features:**
- KPI metric cards with delta indicators and materiality flags
- Interactive Plotly charts: Current vs Prior · % Variance · 4-Quarter Trend
- Color-coded variance table (red/green, bold on material moves)
- Auto-generated plain-English narrative
- One-click CSV and .txt export

---

## CLI Usage

```bash
pip install -r requirements.txt
python variance_narrator.py --ticker MSFT
```

**Output files written:**
- `variance_report.csv` — structured variance data (line item, current, prior, $ var, % var)
- `variance_narrative.txt` — auto-generated commentary
- `variance_chart.png` — three-panel matplotlib figure

**Sample narrative output (MSFT Q1–Q2 FY2026):**

```
VARIANCE NARRATIVE: MSFT
==================================================
Comparing 2026-03-31 (current) vs 2025-12-31 (prior quarter)

Total Revenue increased slightly by $1,613,000,000 (2.0%) quarter-over-quarter.
Net Income decreased significantly by $6,680,000,000 (17.4%) quarter-over-quarter.
This variance exceeds the materiality threshold and warrants further review.
```

---

## Project Structure

```
fpa-variance-narrator/
├── app.py                  # Streamlit web app
├── variance_narrator.py    # Core analysis engine (CLI + importable)
├── requirements.txt        # Python dependencies
├── variance_report.csv     # Sample output
├── variance_narrative.txt  # Sample output
└── variance_chart.png      # Sample output
```

---

## Design Decisions

**Why `yfinance` over a paid data API?**
The goal is a tool any analyst can run with zero setup cost. Yahoo Finance provides clean quarterly income statement data sourced from SEC filings, sufficient for variance analysis without Bloomberg or FactSet access.

**Why separate `variance_narrator.py` from `app.py`?**
The core logic (`get_quarterly_financials`, `compute_variances`, `generate_narrative`) is importable and testable independently of the UI. `app.py` is a thin presentation layer on top — swapping Streamlit for another frontend requires touching only one file.

**Materiality threshold as a runtime parameter**
Different companies and reporting contexts use different materiality standards. Hardcoding 5% would break the tool for high-volatility sectors. The threshold is a slider in the UI and a CLI flag to keep it flexible.

**Plotly over matplotlib in the Streamlit layer**
Plotly charts are interactive (hover tooltips, zoom, pan) and render cleanly in Streamlit's layout engine. The `generate_charts` function in the core module retains matplotlib for CLI/static export use cases.

---

## Extending This Tool

- **Connect a local LLM** (Ollama + LangChain) to replace the templated narrative with context-aware, driver-specific commentary — the RAG Earnings Analyst project in this repo demonstrates this pattern
- **Add YoY comparison** alongside QoQ — one additional `compute_variances` call with `df.columns[0]` vs `df.columns[3]`
- **Snowflake integration** — replace `yfinance` with a Snowflake Cortex Analyst semantic model querying a pre-loaded financial data table; `app.py` becomes a Streamlit in Snowflake application

---

## About

Built by [Charvee Patel](https://github.com/charveepat) — MS Finance (Data Analytics), UIUC Gies College of Business.

Demonstrates automated variance analysis, narrative reporting automation, and finance workflow productionization — core competencies for FP&A, financial analytics, and finance AI deployment roles.
