"""
FP&A Variance Narrator — Streamlit App
========================================
Interactive dashboard wrapping the core variance analysis engine.
A Finance leader can enter any public ticker and get a full QoQ
variance report — table, charts, and plain-English narrative —
without opening a terminal.
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf

from variance_narrator import (
    get_quarterly_financials,
    compute_variances,
    generate_narrative,
    LINE_ITEMS,
    MATERIALITY_THRESHOLD_PCT,
)

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FP&A Variance Narrator",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Minimal CSS ───────────────────────────────────────────────────────────────
st.markdown(
    """
    <style>
        .period-label  { color: #555; font-size: 0.88rem; margin-top: -0.4rem; }
        .flag-material { color: #c0392b; font-weight: 600; }
        [data-testid="stMetricDelta"] svg { display: none; }
    </style>
    """,
    unsafe_allow_html=True,
)


# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("⚙️ Controls")

    ticker_input = (
        st.text_input("Ticker Symbol", value="MSFT", max_chars=10)
        .upper()
        .strip()
    )
    materiality = st.slider(
        "Materiality Threshold (%)",
        min_value=1, max_value=20, value=5, step=1,
        help="Variances above this % are flagged as material.",
    )
    run = st.button("Run Analysis", type="primary", use_container_width=True)

    st.divider()
    st.caption(
        "**Try:** MSFT · AAPL · GOOGL · AMZN · META · NVDA · JPM · GS · TSLA"
    )
    st.caption(
        "Data sourced from SEC filings via Yahoo Finance — no API key required."
    )


# ── Helper: Plotly theme ──────────────────────────────────────────────────────
CHART_LAYOUT = dict(
    height=340,
    margin=dict(t=50, b=30, l=10, r=10),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(size=11),
)

COLOR_POSITIVE = "#27ae60"
COLOR_NEGATIVE = "#c0392b"
COLOR_PRIOR     = "#aec6cf"
COLOR_CURRENT   = "#2980b9"


def bar_color(values: list[float]) -> list[str]:
    return [COLOR_POSITIVE if v >= 0 else COLOR_NEGATIVE for v in values]


# ── Main ──────────────────────────────────────────────────────────────────────
st.title("📊 FP&A Variance Narrator")
st.caption(
    "Quarterly income-statement variance analysis — live SEC filing data, "
    "auto-generated board-ready narrative."
)

# ── Run or restore from session state ────────────────────────────────────────
if run:
    with st.spinner(f"Fetching filings for **{ticker_input}** …"):
        try:
            raw_df   = get_quarterly_financials(ticker_input)
            info     = yf.Ticker(ticker_input).info
            co_name  = info.get("longName", ticker_input)
            var_df   = compute_variances(raw_df, LINE_ITEMS)

            st.session_state.update(
                ticker=ticker_input,
                co_name=co_name,
                raw_df=raw_df,
                var_df=var_df,
                materiality=materiality,
            )
        except Exception as exc:
            st.error(f"Could not fetch data for **{ticker_input}**: {exc}")
            st.stop()

if "var_df" not in st.session_state:
    st.info(
        "👈 Enter a ticker in the sidebar and click **Run Analysis** to begin."
    )
    st.markdown(
        """
        **What this tool does**
        - Pulls live quarterly financials from SEC filings (free, no key)
        - Computes $ and % variance: Revenue · Gross Profit · Operating Income · Net Income · OpEx
        - Flags material movements against your chosen threshold
        - Generates a plain-English narrative ready to paste into a board deck
        - Exports structured CSV + text report
        """
    )
    st.stop()

# ── Restore state ─────────────────────────────────────────────────────────────
ticker      = st.session_state["ticker"]
co_name     = st.session_state["co_name"]
raw_df      = st.session_state["raw_df"]
var_df      = st.session_state["var_df"]
materiality = st.session_state["materiality"]

if var_df.empty:
    st.warning("No variance data found — try a different ticker.")
    st.stop()

current_period = var_df["current_period"].iloc[0]
prior_period   = var_df["prior_period"].iloc[0]

# ── Company header ────────────────────────────────────────────────────────────
st.subheader(f"{co_name}  ({ticker})")
st.markdown(
    f'<p class="period-label">Comparing '
    f"<strong>{current_period}</strong> vs "
    f"<strong>{prior_period}</strong> &nbsp;·&nbsp; "
    f"Materiality threshold: {materiality}%</p>",
    unsafe_allow_html=True,
)
st.divider()

# ── KPI metric cards ──────────────────────────────────────────────────────────
KEY_METRICS = ["Total Revenue", "Gross Profit", "Operating Income", "Net Income"]
kpi_cols = st.columns(len(KEY_METRICS))

for col, metric in zip(kpi_cols, KEY_METRICS):
    row = var_df[var_df["line_item"] == metric]
    if row.empty:
        continue
    r         = row.iloc[0]
    val_b     = r["current_value"] / 1e9
    delta_pct = r["pct_variance"]
    material  = abs(delta_pct) >= materiality

    with col:
        st.metric(
            label=metric,
            value=f"${val_b:.2f}B",
            delta=f"{delta_pct:+.1f}%  ⚠️" if material else f"{delta_pct:+.1f}%",
            delta_color="normal",
        )

st.divider()

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab_charts, tab_table, tab_narrative = st.tabs(
    ["📈  Charts", "📋  Data Table", "📝  Narrative"]
)

# ── Tab 1: Charts ─────────────────────────────────────────────────────────────
with tab_charts:
    col_left, col_right = st.columns(2)

    # Chart A — Current vs Prior grouped bar
    with col_left:
        fig_ab = go.Figure()
        fig_ab.add_trace(go.Bar(
            name=f"Prior  ({prior_period})",
            x=var_df["line_item"],
            y=var_df["prior_value"] / 1e9,
            marker_color=COLOR_PRIOR,
        ))
        fig_ab.add_trace(go.Bar(
            name=f"Current  ({current_period})",
            x=var_df["line_item"],
            y=var_df["current_value"] / 1e9,
            marker_color=COLOR_CURRENT,
        ))
        fig_ab.update_layout(
            title="Current vs Prior Quarter ($B)",
            barmode="group",
            yaxis=dict(tickprefix="$", ticksuffix="B"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            **CHART_LAYOUT,
        )
        st.plotly_chart(fig_ab, use_container_width=True)

    # Chart B — % Variance with materiality bands
    with col_right:
        pct_vals = var_df["pct_variance"].tolist()
        fig_pct = go.Figure()
        fig_pct.add_trace(go.Bar(
            x=var_df["line_item"],
            y=pct_vals,
            marker_color=bar_color(pct_vals),
            text=[f"{v:+.1f}%" for v in pct_vals],
            textposition="outside",
        ))
        fig_pct.add_hline(
            y=materiality, line_dash="dash", line_color="orange",
            annotation_text=f"+{materiality}% threshold",
            annotation_position="top right",
        )
        fig_pct.add_hline(
            y=-materiality, line_dash="dash", line_color="orange",
            annotation_text=f"−{materiality}% threshold",
            annotation_position="bottom right",
        )
        fig_pct.update_layout(
            title="% Variance QoQ",
            yaxis=dict(ticksuffix="%"),
            **CHART_LAYOUT,
        )
        st.plotly_chart(fig_pct, use_container_width=True)

    # Chart C — 4-Quarter trend lines
    st.subheader("4-Quarter Trend")
    try:
        trend_periods = raw_df.columns[:4]
        trend_labels  = [c.strftime("%b %Y") for c in reversed(trend_periods)]
        trend_metrics = [m for m in LINE_ITEMS if m in raw_df.index][:4]

        fig_trend = go.Figure()
        for metric in trend_metrics:
            vals = [
                raw_df.loc[metric, c] / 1e9
                for c in reversed(trend_periods)
                if not pd.isna(raw_df.loc[metric, c])
            ]
            fig_trend.add_trace(go.Scatter(
                x=trend_labels[:len(vals)],
                y=vals,
                mode="lines+markers",
                name=metric,
            ))
        fig_trend.update_layout(
            yaxis=dict(tickprefix="$", ticksuffix="B"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02),
            height=300,
            margin=dict(t=20, b=30, l=10, r=10),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
        )
        st.plotly_chart(fig_trend, use_container_width=True)
    except Exception:
        st.caption("Trend data unavailable for this ticker.")

# ── Tab 2: Data Table ─────────────────────────────────────────────────────────
with tab_table:
    display = var_df[
        ["line_item", "current_value", "prior_value", "dollar_variance", "pct_variance"]
    ].copy()
    display.columns = ["Line Item", "Current ($)", "Prior ($)", "$ Variance", "% Variance"]

    for col in ["Current ($)", "Prior ($)", "$ Variance"]:
        display[col] = display[col].map(lambda x: f"${x / 1e9:.3f}B")

    def _style_pct(val: float) -> str:
        if pd.isna(val):
            return ""
        color  = COLOR_NEGATIVE if val < 0 else COLOR_POSITIVE
        weight = "bold" if abs(val) >= materiality else "normal"
        return f"color: {color}; font-weight: {weight}"

    styled = display.style.map(_style_pct, subset=["% Variance"])
    st.dataframe(styled, use_container_width=True, hide_index=True)

    csv_bytes = var_df.to_csv(index=False).encode()
    st.download_button(
        "⬇️  Download CSV",
        data=csv_bytes,
        file_name=f"{ticker}_variance_{current_period}.csv",
        mime="text/csv",
    )

# ── Tab 3: Narrative ──────────────────────────────────────────────────────────
with tab_narrative:
    narrative = generate_narrative(ticker, var_df, materiality)
    st.code(narrative, language=None)
    st.download_button(
        "⬇️  Download Narrative (.txt)",
        data=narrative,
        file_name=f"{ticker}_narrative_{current_period}.txt",
        mime="text/plain",
    )
