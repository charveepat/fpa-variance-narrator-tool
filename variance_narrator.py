"""
FP&A Variance Narrator
=======================
Pulls real quarterly financial statement data for a public company
and automatically generates a plain-English narrative explaining
period-over-period variances in key line items.
"""

import argparse
import pandas as pd
import yfinance as yf


LINE_ITEMS = [
    "Total Revenue",
    "Gross Profit",
    "Operating Income",
    "Net Income",
    "Operating Expense",
]

MATERIALITY_THRESHOLD_PCT = 5.0


def get_quarterly_financials(ticker):
    tk = yf.Ticker(ticker)
    df = tk.quarterly_financials
    return df


def compute_variances(df, line_items):
    if df.shape[1] < 2:
        raise ValueError("Not enough periods of data to compute variance.")

    current_col = df.columns[0]
    prior_col = df.columns[1]

    rows = []
    for item in line_items:
        if item not in df.index:
            continue
        current_val = df.loc[item, current_col]
        prior_val = df.loc[item, prior_col]

        if pd.isna(current_val) or pd.isna(prior_val):
            continue

        dollar_var = current_val - prior_val
        pct_var = (dollar_var / abs(prior_val)) * 100 if prior_val != 0 else None

        rows.append({
            "line_item": item,
            "current_period": current_col.strftime("%Y-%m-%d"),
            "prior_period": prior_col.strftime("%Y-%m-%d"),
            "current_value": current_val,
            "prior_value": prior_val,
            "dollar_variance": round(dollar_var, 2),
            "pct_variance": round(pct_var, 2) if pct_var is not None else None,
        })

    return pd.DataFrame(rows)


def generate_narrative(ticker, variance_df, materiality_pct):
    lines = []
    lines.append(f"VARIANCE NARRATIVE: {ticker.upper()}")
    lines.append("=" * 50)

    if variance_df.empty:
        lines.append("No data available to generate narrative.")
        return "\n".join(lines)

    current_period = variance_df["current_period"].iloc[0]
    prior_period = variance_df["prior_period"].iloc[0]
    lines.append(f"Comparing {current_period} (current) vs {prior_period} (prior quarter)")
    lines.append("")

    for _, row in variance_df.iterrows():
        item = row["line_item"]
        pct = row["pct_variance"]
        dollar = row["dollar_variance"]

        if pct is None:
            continue

        direction = "increased" if dollar > 0 else "decreased"
        magnitude = "significantly" if abs(pct) >= materiality_pct else "slightly"

        sentence = (
            f"{item} {direction} {magnitude} by "
            f"${abs(dollar):,.0f} ({abs(pct):.1f}%) quarter-over-quarter."
        )

        if abs(pct) >= materiality_pct:
            sentence += " This variance exceeds the materiality threshold and warrants further review."

        lines.append(sentence)

    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="FP&A Variance Narrator")
    parser.add_argument("--ticker", default="MSFT", help="Stock ticker symbol (default: MSFT)")
    args = parser.parse_args()

    print(f"Fetching quarterly financials for {args.ticker}...")
    df = get_quarterly_financials(args.ticker)

    print("Computing variances...")
    variance_df = compute_variances(df, LINE_ITEMS)

    variance_df.to_csv("variance_report.csv", index=False)

    narrative = generate_narrative(args.ticker, variance_df, MATERIALITY_THRESHOLD_PCT)
    with open("variance_narrative.txt", "w") as f:
        f.write(narrative)

    print("\n" + narrative)
    print("\nFiles written: variance_report.csv, variance_narrative.txt")


if __name__ == "__main__":
    main()
