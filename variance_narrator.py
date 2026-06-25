"""
FP&A Variance Narrator
=======================
Pulls real quarterly financial statement data for a public company
and automatically generates a plain-English narrative explaining
period-over-period variances in key line items.
"""

import argparse

import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
import numpy as np
import pandas as pd
import yfinance as yf


LINE_ITEMS: list[str] = [
    "Total Revenue",
    "Gross Profit",
    "Operating Income",
    "Net Income",
    "Operating Expense",
]

MATERIALITY_THRESHOLD_PCT: float = 5.0


def get_quarterly_financials(ticker: str) -> pd.DataFrame:
    """Return the quarterly financials DataFrame for *ticker* from Yahoo Finance."""
    tk = yf.Ticker(ticker)
    return tk.quarterly_financials


def compute_variances(
    df: pd.DataFrame,
    line_items: list[str],
) -> pd.DataFrame:
    """
    Compute dollar and percent QoQ variance for each item in *line_items*.

    Compares the two most recent quarters available in *df*.
    Returns a tidy DataFrame with one row per line item.
    """
    if df.shape[1] < 2:
        raise ValueError("Not enough periods of data to compute variance.")

    current_col = df.columns[0]
    prior_col   = df.columns[1]

    rows: list[dict] = []
    for item in line_items:
        if item not in df.index:
            continue

        current_val: float = df.loc[item, current_col]
        prior_val:   float = df.loc[item, prior_col]

        if pd.isna(current_val) or pd.isna(prior_val):
            continue

        dollar_var = current_val - prior_val
        pct_var    = (dollar_var / abs(prior_val)) * 100 if prior_val != 0 else None

        rows.append({
            "line_item":       item,
            "current_period":  current_col.strftime("%Y-%m-%d"),
            "prior_period":    prior_col.strftime("%Y-%m-%d"),
            "current_value":   current_val,
            "prior_value":     prior_val,
            "dollar_variance": round(dollar_var, 2),
            "pct_variance":    round(pct_var, 2) if pct_var is not None else None,
        })

    return pd.DataFrame(rows)


def generate_narrative(
    ticker: str,
    variance_df: pd.DataFrame,
    materiality_pct: float,
) -> str:
    """
    Produce a plain-English variance commentary for *ticker*.

    Each line item that moved is described with direction, magnitude,
    and a materiality flag when the move exceeds *materiality_pct*.
    """
    lines: list[str] = []
    lines.append(f"VARIANCE NARRATIVE: {ticker.upper()}")
    lines.append("=" * 50)

    if variance_df.empty:
        lines.append("No data available to generate narrative.")
        return "\n".join(lines)

    current_period = variance_df["current_period"].iloc[0]
    prior_period   = variance_df["prior_period"].iloc[0]
    lines.append(
        f"Comparing {current_period} (current) vs {prior_period} (prior quarter)"
    )
    lines.append("")

    for _, row in variance_df.iterrows():
        item:   str   = row["line_item"]
        pct:    float = row["pct_variance"]
        dollar: float = row["dollar_variance"]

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


def generate_charts(
    ticker: str,
    variance_df: pd.DataFrame,
    materiality_pct: float,
    output_path: str = "variance_chart.png",
) -> str:
    """
    Render a three-panel matplotlib figure (current vs prior, dollar variance,
    % variance) and save it to *output_path*.  Returns the saved path.
    """
    labels:        list[str]   = variance_df["line_item"].tolist()
    dollar_vars:   list[float] = variance_df["dollar_variance"].tolist()
    pct_vars:      list[float] = variance_df["pct_variance"].tolist()
    current_vals:  list[float] = variance_df["current_value"].tolist()
    prior_vals:    list[float] = variance_df["prior_value"].tolist()
    current_period: str        = variance_df["current_period"].iloc[0]
    prior_period:   str        = variance_df["prior_period"].iloc[0]

    colors_dollar = ["#d9534f" if v < 0 else "#5cb85c" for v in dollar_vars]
    colors_pct    = ["#d9534f" if v < 0 else "#5cb85c" for v in pct_vars]

    fig, axes = plt.subplots(1, 3, figsize=(18, 6))
    fig.suptitle(
        f"{ticker.upper()} — Quarterly Variance\n{prior_period} → {current_period}",
        fontsize=14, fontweight="bold", y=1.02,
    )

    # Chart 1: Current vs Prior (grouped bars)
    ax = axes[0]
    x     = np.arange(len(labels))
    width = 0.35
    ax.bar(x - width / 2, [v / 1e9 for v in prior_vals],   width, label="Prior",   color="#aec6cf")
    ax.bar(x + width / 2, [v / 1e9 for v in current_vals], width, label="Current", color="#4a90d9")
    ax.set_title("Current vs Prior ($B)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:.1f}B"))
    ax.legend(fontsize=8)
    ax.axhline(0, color="black", linewidth=0.5)

    # Chart 2: Dollar variance
    ax   = axes[1]
    bars = ax.bar(labels, [v / 1e9 for v in dollar_vars], color=colors_dollar)
    ax.set_title("Dollar Variance ($B)")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"${v:.2f}B"))
    ax.axhline(0, color="black", linewidth=0.8)
    for bar, val in zip(bars, dollar_vars):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            f"${val / 1e9:.2f}B", ha="center",
            va="bottom" if val >= 0 else "top", fontsize=7,
        )

    # Chart 3: % variance with materiality lines
    ax   = axes[2]
    bars = ax.bar(labels, pct_vars, color=colors_pct)
    ax.axhline(
        materiality_pct, color="orange", linestyle="--", linewidth=1,
        label=f"+{materiality_pct:.0f}% threshold",
    )
    ax.axhline(
        -materiality_pct, color="orange", linestyle="--", linewidth=1,
        label=f"-{materiality_pct:.0f}% threshold",
    )
    ax.set_title("% Variance")
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=20, ha="right", fontsize=8)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda v, _: f"{v:.1f}%"))
    ax.axhline(0, color="black", linewidth=0.8)
    ax.legend(fontsize=7)
    for bar, val in zip(bars, pct_vars):
        ax.text(
            bar.get_x() + bar.get_width() / 2, bar.get_height(),
            f"{val:.1f}%", ha="center",
            va="bottom" if val >= 0 else "top", fontsize=7,
        )

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight")
    plt.close()
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="FP&A Variance Narrator")
    parser.add_argument(
        "--ticker", default="MSFT",
        help="Stock ticker symbol (default: MSFT)",
    )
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

    chart_path = generate_charts(args.ticker, variance_df, MATERIALITY_THRESHOLD_PCT)
    print(f"\nFiles written: variance_report.csv, variance_narrative.txt, {chart_path}")


if __name__ == "__main__":
    main()
