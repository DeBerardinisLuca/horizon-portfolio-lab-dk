"""Horizon — NOVA SBE Financial Modeling, Group DK.

Run with: streamlit run app.py
"""
from __future__ import annotations

from datetime import datetime, timezone
from html import escape
from pathlib import Path
import json
import logging

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from content import FREQUENCIES, HOLDINGS, LIMITATIONS, MEMBERS, PROXIES
from engine import baseline, data_fingerprint, evaluate_scenario, load_market_data, reconcile, validate_request

ROOT = Path(__file__).resolve().parent
BLUE, RED, MUTED = "#033F85", "#E42313", "#607087"
st.set_page_config(page_title="Horizon | Portfolio Lab", page_icon="◒", layout="wide", initial_sidebar_state="collapsed")
st.markdown(f"<style>{(ROOT / 'styles.css').read_text()}</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False, ttl=86400)
def market_data():
    prices, repairs = load_market_data()
    reconcile(prices)
    return prices, repairs, datetime.now(timezone.utc).isoformat(), data_fingerprint(prices)


def pct(value, digits=2):
    return f"{value:.{digits}%}"


def number(value, digits=2):
    return f"{value:,.{digits}f}"


def frequency_name(code):
    return next(name for name, value in FREQUENCIES.items() if value == code)


@st.dialog("Explore your assumptions", width="large")
def edit_assumptions():
    st.write("Change the portfolio weights, the calendar rule or the trading-cost assumption. The sample and benchmark stay the same.")
    current = st.session_state["scenario"]
    with st.form("scenario_form"):
        st.markdown("**Target allocation**")
        cols = st.columns(2)
        weights = []
        for i, holding in enumerate(HOLDINGS):
            with cols[i % 2]:
                weights.append(st.number_input(f"{holding['short']} (%)", min_value=0., max_value=100., value=round(current["weights"][i] * 100, 4), step=.5, format="%.2f", key=f"edit_weight_{i}"))
        a, b = st.columns(2)
        with a:
            options = list(FREQUENCIES)
            freq = st.selectbox("Rebalancing", options, index=options.index(frequency_name(current["frequency"])), key="edit_frequency")
        with b:
            cost = st.number_input("Trading cost (basis points)", min_value=0., max_value=100., value=float(current["cost_bps"]), step=1., help="10 bps = 0.10% of the value traded. The notebook charges the initial purchase to both the portfolio and benchmark.", key="edit_cost")
        st.caption("Weights must total 100%. These are target weights; they drift between rebalancing dates.")
        if st.form_submit_button("Apply assumptions", type="primary", use_container_width=True):
            try:
                st.session_state["scenario"] = validate_request({"weights": [w / 100 for w in weights], "frequency": FREQUENCIES[freq], "cost_bps": cost})
            except (TypeError, ValueError) as exc:
                st.error(str(exc))
            else:
                st.rerun()


def chart(frame, title, *, percent=False, area=False):
    fig = go.Figure()
    colors = [BLUE, RED, "#6E86AC", "#A4B7D1"]
    for i, name in enumerate(frame.columns):
        fig.add_trace(go.Scatter(
            x=frame.index, y=frame[name], name=str(name), mode="lines",
            line=dict(color=colors[i % len(colors)], width=2.2),
            stackgroup="weights" if area else None,
            hovertemplate=("%{y:.2%}" if percent else "%{y:.3f}") + "<extra>%{fullData.name}</extra>",
        ))
    fig.update_layout(
        height=400, margin=dict(l=12, r=12, t=16, b=14),
        paper_bgcolor="#fff", plot_bgcolor="#fff", font=dict(family="Open Sans, Arial", size=14, color="#14243A"),
        hovermode="x unified", hoverlabel=dict(bgcolor="#fff", font_size=14),
        legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0),
        xaxis=dict(showgrid=False, zeroline=False, fixedrange=False),
        yaxis=dict(gridcolor="#E7EDF5", zeroline=False, tickformat=".0%" if percent else ".1f"),
        dragmode="pan",
    )
    if area:
        fig.update_yaxes(range=[0, 1])
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False, "scrollZoom": False, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}, key=f"plot_{title}")


def allocations(request):
    # Two columns remain readable on mobile; desktop gets a compact four-card grid.
    for start in (0, 2):
        cols = st.columns(2)
        for i, col in zip(range(start, start + 2), cols):
            holding = HOLDINGS[i]
            with col:
                st.markdown(f'<div class="allocation-card"><div class="role">{holding["role"]}</div><div class="name">{holding["short"]}</div><div class="weight">{pct(request["weights"][i], 1)}</div></div>', unsafe_allow_html=True)


def metrics(result):
    s = result.summary["Portfolio"]
    rows = [
        ("CAGR", pct(s["annualized return"]), "Geometric annual growth over the sample, after modeled trading costs. This is different from the annualized arithmetic average return."),
        ("Monthly volatility · annualized", pct(s["annualized volatility (monthly)"]), "Standard deviation of calendar-month compounded returns × √12, using the original notebook's summary function."),
        ("Maximum drawdown", pct(s["max drawdown"]), "Largest peak-to-trough fall in the notebook's daily net wealth series."),
        ("Rebalances", str(int(s["rebalances"])), "Scheduled rebalances after the initial purchase. The final sample day is excluded, as in the notebook."),
    ]
    for start in (0, 2):
        columns = st.columns(2)
        for column, (label, value, help_text) in zip(columns, rows[start:start + 2]):
            with column:
                st.metric(label, value, help=help_text)


def overview(result, request):
    st.markdown('<div class="eyebrow">A global core. Three deliberate tilts.</div>', unsafe_allow_html=True)
    st.title("A clearer view of your portfolio.")
    st.markdown('<div class="intro">Explore a simple, long-term equity strategy. Understand what it holds, how it is managed and how it compares with one global fund.</div>', unsafe_allow_html=True)
    st.markdown('<span class="pill">100% equity</span><span class="pill">4 ETF sleeves</span><span class="pill">EUR reporting</span>', unsafe_allow_html=True)
    st.markdown('<div class="horizon-line" aria-hidden="true"></div>', unsafe_allow_html=True)
    left, right = st.columns([1.1, 1], gap="large")
    with left:
        st.subheader("Built for the long horizon")
        st.write("The draft prospectus describes an 18-year-old beginner investing small monthly amounts, with decades ahead and a preference for a low-cost, easy-to-follow strategy.")
        st.write("The World core is complemented by emerging markets, Europe and small caps. The allocation deliberately reduces dependence on US large companies compared with a market-weighted global portfolio.")
        st.markdown('<div class="quiet-note">The historical simulation starts with a single investment. Monthly contributions are not modeled.</div>', unsafe_allow_html=True)
    with right:
        allocations(request)
    if result is not None:
        terminal = result.wealth["Portfolio"].iloc[-1] * 1000
        benchmark = result.wealth["Benchmark"].iloc[-1] * 1000
        st.markdown(f'<div class="hero-stat"><div class="label">€1,000 invested at the start of the sample</div><div class="number">€{number(terminal, 0)}</div><div class="footnote">ACWI benchmark: €{number(benchmark, 0)} · net of modeled trading costs · historical simulation</div></div>', unsafe_allow_html=True)
        metrics(result)


def results_page(result, prices):
    st.markdown('<div class="eyebrow">Evidence before expectations</div>', unsafe_allow_html=True)
    st.title("Your strategy, in context.")
    st.markdown('<div class="intro">Compare the portfolio with MSCI ACWI. Both use the same historical window, reporting currency and initial trading-cost assumption.</div>', unsafe_allow_html=True)
    if result is None:
        st.info("Historical results will appear when the API download succeeds.")
        return
    st.subheader("Cumulative performance")
    st.caption("Indexed to 1 after the initial purchase. Absolute wealth and summary measures retain the purchase cost.")
    with st.expander("Select chart period"):
        a, b = st.columns(2)
        with a:
            first = st.date_input("From", prices.index[0].date(), min_value=prices.index[0].date(), max_value=prices.index[-1].date(), key="chart_start")
        with b:
            last = st.date_input("To", prices.index[-1].date(), min_value=prices.index[0].date(), max_value=prices.index[-1].date(), key="chart_end")
        st.caption("This control changes the displayed chart window. Full-sample statistics below keep the submitted historical sample.")
    if first > last:
        st.error("The chart start date must be on or before its end date.")
    else:
        window = result.chart.loc[str(first):str(last)].rename(columns={"Portfolio": "Core-satellite portfolio", "Benchmark": "MSCI ACWI"})
        if len(window) < 2:
            st.info("Select a window containing at least two trading days.")
        else:
            chart(window, "cumulative")
    def restore_chart_window():
        # A callback runs before widget creation on the next full rerun.
        # Deleting keys after rendering lets the frontend restore stale dates.
        st.session_state["chart_start"] = prices.index[0].date()
        st.session_state["chart_end"] = prices.index[-1].date()

    st.button("Show full period", on_click=restore_chart_window)
    st.subheader("Full-sample comparison")
    rows = []
    for label, key, formatter in [
        ("CAGR", "annualized return", pct),
        ("Annualized volatility (monthly)", "annualized volatility (monthly)", pct),
        ("Maximum drawdown", "max drawdown", pct),
        ("Final value of €1", "final value of 1 EUR", lambda v: f"€{v:.4f}"),
    ]:
        rows.append({"Measure": label, "Portfolio": formatter(result.summary["Portfolio"][key]), "MSCI ACWI": formatter(result.summary["Benchmark"][key])})
    st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
    st.caption("CAGR measures geometric annual growth. All statistics above cover the full historical sample and include the modeled trading costs.")
    st.subheader("Rebalancing and trading costs")
    a, b = st.columns(2)
    with a:
        st.metric("Average rebalance turnover", pct(result.summary["Portfolio"]["avg turnover"]))
    with b:
        st.metric("Trading-cost drag per €1,000", f"€{result.cost_drag * 1000:.2f}", help="Difference in final portfolio wealth relative to the same strategy with zero trading costs; includes compounding effects.")
    st.write("The calendar rule restores target weights after they drift with returns. The notebook charges costs to the total value traded, including buys and sells.")
    with st.expander("View the modeled trades"):
        trades = result.trades.copy()
        trades.index = trades.index.strftime("%Y-%m-%d")
        trades["turnover"] = trades["turnover"].map(pct)
        trades["cost"] = (trades["cost"] * 10000).map(lambda value: f"{value:.3f}")
        trades.columns = ["Turnover", "Cost (bps of portfolio value)"]
        st.dataframe(trades, use_container_width=True)
    with st.expander("Returns used in this scenario"):
        st.download_button("Download daily returns", result.daily.to_csv().encode(), "returns_daily.csv", "text/csv")
        st.download_button("Download monthly returns", result.monthly.to_csv().encode(), "returns_monthly.csv", "text/csv")


def holdings_page(result, request):
    st.markdown('<div class="eyebrow">Know what you own</div>', unsafe_allow_html=True)
    st.title("Four sleeves. One strategy.")
    st.markdown('<div class="intro">The proposed client funds and the historical backtest proxies have different roles. Their identities are shown separately below.</div>', unsafe_allow_html=True)
    for i, holding in enumerate(HOLDINGS):
        with st.container(border=True):
            a, b = st.columns([3, 1])
            with a:
                st.subheader(holding["short"])
                st.write(holding["fund"])
            with b:
                st.metric("Target weight", pct(request["weights"][i], 1))
            st.markdown(f'<div class="fund-meta">{holding["role"]} · ISIN {holding["isin"]} · TER {pct(holding["ter"])} per year</div>', unsafe_allow_html=True)
            st.write(holding["description"])
    fee = sum(weight * holding["ter"] for weight, holding in zip(request["weights"], HOLDINGS))
    st.info(f"Weighted fund fee: {pct(fee, 4)} per year, based on the client-fund fees listed in the supplied prospectus. Proxy ETF returns already include their own fund fees; this amount is not deducted again.")
    if result is not None:
        st.subheader("How the weights drift")
        chart(result.weights.rename(columns=dict(zip([h["sleeve"] for h in HOLDINGS], [h["short"] for h in HOLDINGS]))), "weight drift", percent=True, area=True)
    with st.expander("Historical proxy chain"):
        st.dataframe(pd.DataFrame(PROXIES, columns=["Sleeve", "Period", "Yahoo ticker / mix", "Currency"]), hide_index=True, use_container_width=True)


def methodology_page(prices, repairs, fetched, fingerprint):
    st.markdown('<div class="eyebrow">Transparent by design</div>', unsafe_allow_html=True)
    st.title("Understand the assumptions.")
    st.markdown('<div class="intro">The app uses the supplied notebook’s API download, data preparation, portfolio rule and transaction-cost calculations.</div>', unsafe_allow_html=True)
    st.subheader("Historical sample and source")
    st.write("Daily adjusted prices are retrieved through Yahoo Finance with yfinance. The sample starts from a base value on 30 April 2008, with returns from May 2008 through 30 November 2026. USD-listed proxies are converted to EUR.")
    st.write("The benchmark is MSCI ACWI, represented by the notebook’s ACWI/IUSQ.DE chain. Client-fund TERs and proxy mappings are taken from the supplied drafts.")
    if prices is not None:
        st.caption(f"Loaded sample: {prices.index[0]:%d %b %Y}–{prices.index[-1]:%d %b %Y} · {len(prices):,} daily observations")
    with st.expander("Data handling"):
        st.write("The original preparation aligns prices to the Europe ETF’s trading calendar, forward-fills other markets for up to five observations, interpolates EUR/USD gaps, and removes specified one-day spikes. Monthly returns reduce noise from different US and European closing times.")
        if repairs:
            st.dataframe(pd.DataFrame(repairs, columns=["Ticker", "Date", "Removed daily return"]), hide_index=True, use_container_width=True)
    st.subheader("Risks and limitations")
    for title, body in LIMITATIONS:
        with st.expander(title):
            st.write(body)
    with st.expander("Project and reproducibility"):
        st.write("**2270 Financial Modeling · Group DK**")
        st.link_button("Open app source", "https://github.com/DeBerardinisLuca/horizon-portfolio-lab-dk")
        st.link_button("Open live app", "https://horizon-portfolio-lab-dk.streamlit.app/")
        for member in MEMBERS:
            st.write(member)
        st.write("AI assistance: Codex was used to implement the app and adapt the interface. Financial logic is loaded directly from the supplied notebook. The group remains responsible for validating the results and updating its AI disclosure.")
        if fingerprint:
            st.caption(f"Data retrieved (UTC): {fetched}")
            st.code(fingerprint, language=None)
            manifest = {"group": "DK", "retrieved_utc": fetched, "data_sha256": fingerprint, "scenario": st.session_state["scenario"], "sample_start": str(prices.index[0].date()), "sample_end": str(prices.index[-1].date())}
            st.download_button("Download run record", json.dumps(manifest, indent=2).encode(), "horizon_run_record.json", "application/json")
        st.download_button("Download companion notebook", (ROOT / "Horizon_Companion.ipynb").read_bytes(), "Horizon_Companion.ipynb", "application/x-ipynb+json")


st.session_state.setdefault("scenario", baseline())
request = validate_request(st.session_state["scenario"])
is_baseline = request == baseline()
st.markdown('<div class="masthead"><div class="wordmark">HORIZON</div><div class="project-mark">NOVA SBE · Financial Modeling<br>Group DK · Portfolio Lab</div></div>', unsafe_allow_html=True)
with st.container(key="navigation"):
    page = st.radio("Navigation", ["Overview", "Results", "Holdings", "Methodology"], horizontal=True, label_visibility="collapsed", key="page")
a, b, c = st.columns([2, 1, 1])
with a:
    st.caption(f"{'Baseline strategy' if is_baseline else 'Custom assumptions'} · {frequency_name(request['frequency'])} · {request['cost_bps']:g} bps")
with b:
    if st.button("Edit assumptions", type="primary", use_container_width=True):
        edit_assumptions()
with c:
    if st.button("Reset baseline", disabled=is_baseline, use_container_width=True):
        st.session_state["scenario"] = baseline()
        for key in list(st.session_state):
            if key.startswith("edit_"):
                del st.session_state[key]
        st.rerun()

prices = result = None
repairs, fetched, fingerprint = [], None, None
try:
    with st.spinner("Loading the notebook’s historical sample…"):
        prices, repairs, fetched, fingerprint = market_data()
        result = evaluate_scenario(prices, request)
except Exception:
    logging.getLogger(__name__).exception("Historical data initialization failed")
    st.warning("Historical market data is temporarily unavailable. Holdings and methodology remain accessible. Please try the download again shortly.")
    if st.button("Retry data download"):
        market_data.clear()
        st.rerun()

if page == "Overview":
    overview(result, request)
elif page == "Results":
    results_page(result, prices)
elif page == "Holdings":
    holdings_page(result, request)
else:
    methodology_page(prices, repairs, fetched, fingerprint)
st.markdown('<div class="group-footer">NOVA SBE student project · Group DK · Historical simulation<br>Values change when assumptions change. Past performance does not guarantee future results.</div>', unsafe_allow_html=True)
