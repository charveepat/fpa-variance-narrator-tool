# FP&A Variance Narrator

A Python tool that pulls real public company financial data and
automatically writes a plain-English variance commentary — the kind of
write-up FP&A analysts produce for management and board reporting, but
generated programmatically.

## Why This Exists

A significant share of FP&A time goes into explaining "why did this
number move" in narrative form for management decks and board reports.
This tool automates the first draft: it calculates quarter-over-quarter
variances for key income statement line items and generates a written
explanation flagging which movements are material.

## How It Works

1. Pulls real quarterly financial statements for any public company
   ticker via `yfinance` (Yahoo Finance, free, no API key).
2. Computes $ and % variance for key line items (Revenue, Gross Profit,
   Operating Income, Net Income, Operating Expense) between the two most
   recent quarters.
3. Flags variances above a materiality threshold (default: 5%).
4. Generates a written narrative summarizing each movement.
5. Outputs:
   - `variance_report.csv` — structured variance data
   - `variance_narrative.txt` — auto-generated commentary

## Requirements

```
pip install yfinance pandas
```

## How to Run

```
python variance_narrator.py --ticker MSFT
```

Replace `MSFT` with any valid public ticker.

## Sample Output

```
VARIANCE NARRATIVE: MSFT
==================================================
Comparing 2026-03-31 (current) vs 2025-12-31 (prior quarter)

Total Revenue increased slightly by $1,613,000,000 (2.0%) quarter-over-quarter.
Net Income decreased significantly by $6,680,000,000 (17.4%) quarter-over-quarter.
This variance exceeds the materiality threshold and warrants further review.
```

## Extending This Tool

- Adjust `MATERIALITY_THRESHOLD_PCT` to match company-specific reporting
  standards.
- Add more line items from `yfinance`'s `quarterly_financials` index.
- Connect to a local LLM (e.g., via Ollama) to generate richer,
  context-aware commentary instead of templated sentences.
- Extend to multi-period trend analysis (YoY, TTM).

## About

Built by [Charvee Patel](https://github.com/charveepat) — MS Finance
(Data Analytics), UIUC Gies College of Business. Demonstrates automated
variance analysis and narrative reporting relevant to FP&A and investment
performance reporting workflows.
