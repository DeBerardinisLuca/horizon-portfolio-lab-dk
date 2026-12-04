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
from engine import (baseline, data_fingerprint, evaluate_scenario, load_market_data, reconcile, validate_request,
                    contribution_plan, simulate_contributions, savings_money_weighted_return, investment_analytics, validate_account, calculation_namespace, evaluate_comparison, compare_risk_metrics, notebook_fingerprint, client_holdings, regional_exposure, load_november_example)

HOLDINGS = client_holdings(HOLDINGS)

ROOT = Path(__file__).resolve().parent
BLUE, RED, MUTED = "#033F85", "#E42313", "#607087"
st.set_page_config(page_title="Horizon | Your portfolio", page_icon="◒", layout="wide", initial_sidebar_state="collapsed")
st.markdown(f"<style>{(ROOT / 'styles.css').read_text()}</style>", unsafe_allow_html=True)


@st.cache_data(show_spinner=False, ttl=86400)
def market_data(notebook_revision):
    prices, repairs = load_market_data()
    reconcile(prices)
    return prices, repairs, datetime.now(timezone.utc).isoformat(), data_fingerprint(prices)


def pct(value, digits=2):
    return f"{value:.{digits}%}"


def number(value, digits=2):
    return f"{value:,.{digits}f}"


def frequency_name(code):
    return next(name for name, value in FREQUENCIES.items() if value == code)


@st.dialog("Strategy settings", width="large")
def edit_assumptions():
    st.write("Set your target mix and rebalancing schedule. These settings also apply to historical comparisons.")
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
            cost = st.number_input("Trading cost (basis points)", min_value=0., max_value=100., value=float(current["cost_bps"]), step=1., help="10 bps = 0.10% of the value traded. Historical comparisons charge the initial purchase to both the portfolio and benchmark.", key="edit_cost")
        st.caption("Weights must total 100%. These are target weights; they drift between rebalancing dates.")
        if st.form_submit_button("Save strategy", type="primary", width="stretch"):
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
        yaxis=dict(gridcolor="#E7EDF5", zeroline=False, tickformat=".0%" if percent else (",.0f" if title in ("pac_account", "account_history") else ".2f" if title == "rolling_beta" else ".1f")),
        dragmode="pan",
    )
    if area:
        fig.update_yaxes(range=[0, 1])
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "scrollZoom": False, "modeBarButtonsToRemove": ["select2d", "lasso2d"]}, key=f"plot_{title}")


def allocations(request):
    # Two columns remain readable on mobile; desktop gets a compact four-card grid.
    for start in (0, 2):
        cols = st.columns(2)
        for i, col in zip(range(start, start + 2), cols):
            holding = HOLDINGS[i]
            with col:
                st.markdown(f'<div class="allocation-card"><div class="role">{holding["role"]}</div><div class="name">{holding["short"]}</div><div class="fund-meta">ISIN {holding["isin"]}</div><div class="weight">{pct(request["weights"][i], 1)}</div></div>', unsafe_allow_html=True)


def metrics(result):
    s = result.summary["Portfolio"]
    rows = [
        ("CAGR", pct(s["annualized return"]), "Geometric annual growth over the sample, after modeled trading costs. This is different from the annualized arithmetic average return."),
        ("Monthly volatility · annualized", pct(s["annualized volatility (monthly)"]), "Standard deviation of calendar-month compounded returns × √12, across the historical sample."),
        ("Maximum drawdown", pct(s["max drawdown"]), "Largest peak-to-trough fall in the daily net wealth series."),
        ("Rebalances", str(int(s["rebalances"])), "Scheduled rebalances after the initial purchase. The final sample day is excluded, from the trade count."),
    ]
    for start in (0, 2):
        columns = st.columns(2)
        for column, (label, value, help_text) in zip(columns, rows[start:start + 2]):
            with column:
                st.metric(label, value, help=help_text)


def account_state():
    return st.session_state.setdefault("account", {"schema": 1, "values": [0., 0., 0., 0.], "cost_basis": None, "monthly": 100., "snapshots": [], "updated": None})


@st.dialog("Update your portfolio", width="large")
def update_balances():
    account = account_state()
    st.write("Enter the current EUR market value shown by your broker for each ETF.")
    if account.get("example"):
        st.caption("Saving manual balances replaces the illustrative account and starts your own balance history.")
    with st.form("balances_form"):
        cols = st.columns(2)
        values = []
        for i, h in enumerate(HOLDINGS):
            with cols[i % 2]:
                st.caption(f"ISIN {h['isin']}")
                values.append(st.number_input(f"{h['short']} balance (€)", min_value=0., max_value=1e12, value=float(account["values"][i]), step=10., format="%.2f"))
        known_cost = st.checkbox("I know the cost basis of my current holdings", value=account["cost_basis"] is not None)
        cost = st.number_input("Cost basis (€)", min_value=0., max_value=1e12, value=float(account["cost_basis"] or 0), step=10., help="Acquisition cost of the units you still own, including purchase fees. Used only for unrealized gain/loss.")
        monthly = st.number_input("Monthly contribution (€)", min_value=0., max_value=1e9, value=float(account["monthly"]), step=10., format="%.2f")
        if st.form_submit_button("Save balances", type="primary", width="stretch"):
            today = datetime.now(timezone.utc).date().isoformat()
            if account.pop("example", None) is not None:
                account["snapshots"] = []
            account.update(values=values, cost_basis=cost if known_cost else None, monthly=monthly, updated=today)
            history = [s for s in account["snapshots"] if s["date"] != today]
            history.append({"date": today, "values": values})
            account["snapshots"] = sorted(history, key=lambda x: x["date"])
            st.rerun()


def allocation_comparison(current, target, after=None):
    names = [h["short"] for h in HOLDINGS]
    fig = go.Figure()
    for label, values, color in [("Current", current, "#A4B7D1"), ("Target", target, BLUE), ("After contribution", after, RED)]:
        if values is not None:
            fig.add_bar(name=label, x=names, y=values, marker_color=color)
    fig.update_layout(height=310, barmode="group", paper_bgcolor="white", plot_bgcolor="white", margin=dict(l=10,r=10,t=35,b=10),
                      font=dict(family="Open Sans, Arial",color="#14243A"), legend=dict(orientation="h",y=1.15),
                      yaxis=dict(tickformat=".0%",gridcolor="#E7EDF5"), xaxis=dict(showgrid=False))
    st.plotly_chart(fig, width="stretch", config={"displaylogo":False}, key="allocation_comparison")


def purchase_table(plan):
    return pd.DataFrame({"ETF": [h["short"] for h in HOLDINGS], "ISIN": [h["isin"] for h in HOLDINGS], "Buy (€)": plan["buys"],
                         "After (€)": plan["after"], "After (%)": plan["after_weights"] * 100})


def overview(request):
    account = account_state()
    total = sum(account["values"])
    plan = contribution_plan(account["values"], request["weights"], account["monthly"])
    st.markdown('<div class="eyebrow">Your portfolio</div>', unsafe_allow_html=True)
    st.title("A clear view. A steady plan.")
    example = account.get("example")
    if example:
        entry = pd.Timestamp(example["entry_date"]).strftime("%d %b %Y")
        valued = pd.Timestamp(account["updated"]).strftime("%d %b %Y")
        subtitle = f"€{example['initial']:,.2f} invested {entry} · valued {valued}"
        label = "Example portfolio value"
    else:
        subtitle = "Balances updated " + escape(account["updated"]) if account["updated"] else "Add your ETF balances to get started"
        label = "Portfolio value"
    st.markdown(f'<div class="hero-stat"><div class="label">{label}</div><div class="number">€{number(total)}</div><div class="footnote">{subtitle} · EUR</div></div>', unsafe_allow_html=True)
    cols = st.columns(3)
    with cols[0]:
        basis = account["cost_basis"]
        st.metric("Unrealized gain / loss", f"€{total - basis:+,.2f}" if basis is not None else "—", help="Current market value minus the cost basis you entered. Excludes realized gains, distributions and taxes.")
    with cols[1]:
        st.metric("Monthly contribution", f"€{number(account['monthly'], 0)}")
    with cols[2]:
        gap = max(abs(a - b) for a,b in zip(plan["current_weights"], request["weights"]))
        st.metric("Largest allocation gap", f"{gap * 100:.1f} pp" if total else "—", help="Largest absolute difference between a current ETF weight and its target.")
    if st.button("Update balances", type="primary", width="stretch"):
        update_balances()
    if example:
        st.caption("Illustrative investment from 1 November; entered at the first trading close on 2 November. Values use historical strategy proxies through 30 November, including trading costs.")
    else:
        st.caption("Manual balances · saved for this session. Keep a backup from Holdings to restore them later.")
    st.subheader("Your investments")
    for i, holding in enumerate(HOLDINGS):
        with st.container(border=True):
            st.markdown(f"**{holding['short']}**")
            st.caption(holding["fund"])
            st.markdown(f"ISIN **{holding['isin']}**")
            a,b = st.columns(2)
            with a:
                st.metric("Value", f"€{account['values'][i]:,.2f}")
            with b:
                if example:
                    paid = example["initial"] * example["entry_weights"][i]
                    st.metric("Initially invested", f"€{paid:,.2f}")
                else:
                    st.metric("Current weight", pct(plan["current_weights"][i],1) if total else "—")
    st.markdown('<div class="horizon-line" aria-hidden="true"></div>', unsafe_allow_html=True)
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.subheader("Your allocation")
        if total:
            allocation_comparison(plan["current_weights"], request["weights"])
        else:
            st.write("Your target mix")
            allocations(request)
    with right:
        st.subheader("Your next contribution")
        st.write(f"How to invest **€{account['monthly']:,.2f}** towards your target mix.")
        for h, amount in zip(HOLDINGS, plan["buys"]):
            st.markdown(f'<div class="purchase-row"><span>{h["short"]}<br><small>ISIN {h["isin"]}</small></span><strong>€{amount:,.2f}</strong></div>', unsafe_allow_html=True)
        st.caption("New money goes towards underweight ETFs. No sales or orders are placed.")
    if len(account["snapshots"]) > 1:
        st.subheader("Example portfolio history" if example else "Your recorded portfolio value")
        history = pd.DataFrame({"Date": [s["date"] for s in account["snapshots"]], "Portfolio value (€)": [sum(s["values"]) for s in account["snapshots"]]}).set_index("Date")
        chart(history, "account_history")
        st.caption("Illustrative daily values, including the entry cost; no additional contributions are included." if example else "Saved balance snapshots include deposits and withdrawals; this is account value, not an investment return.")


def invest_page(request):
    account = account_state()
    st.markdown('<div class="eyebrow">Put new money to work</div>', unsafe_allow_html=True)
    st.title("Plan your next investment.")
    st.write("Choose a contribution. See which ETFs bring your portfolio closer to your target allocation.")
    a,b = st.columns(2)
    with a:
        budget = st.number_input("Contribution (€)", min_value=0., max_value=1e9, value=float(account["monthly"]), step=10., format="%.2f", key="purchase_budget")
    with b:
        fee = st.number_input("Total purchase fees (€)", min_value=0., max_value=1e6, value=0., step=.5, format="%.2f", help="Fees for the proposed purchases combined. Deducted from your contribution before allocation.")
    if fee > budget:
        st.error("Your contribution must cover the purchase fees.")
        return
    plan = contribution_plan(account["values"], request["weights"], budget, fee)
    cols = st.columns(3)
    for col,label,value in zip(cols,["To invest", "Purchase fees", "Portfolio after contribution"], [plan["investable"],fee,sum(plan["after"]) ]):
        with col:
            st.metric(label, f"€{value:,.2f}")
    table = purchase_table(plan)
    st.subheader("Suggested purchases")
    st.dataframe(table, hide_index=True, width="stretch", column_config={"Buy (€)":st.column_config.NumberColumn(format="€%.2f"),"After (€)":st.column_config.NumberColumn(format="€%.2f"),"After (%)":st.column_config.NumberColumn(format="%.2f%%")})
    st.caption("Amounts assume fractional ETF purchases. Check your broker’s execution prices, minimum orders and fees. Balances change only when you update them after a purchase.")
    st.download_button("Download purchase plan", table.to_csv(index=False).encode(), "horizon_purchase_plan.csv", "text/csv")
    st.subheader("Before and after")
    allocation_comparison(plan["current_weights"],request["weights"],plan["after_weights"])
    exact = plan["exact_top_up"]
    if exact is None:
        st.info("A zero-target ETF still has a balance. Contributions alone cannot bring that holding to 0%.")
    elif sum(account["values"]):
        st.metric("Additional capital to restore targets without selling", f"€{__import__('math').ceil(exact * 100 - 1e-7) / 100:,.2f}", help="Minimum additional investment at unchanged market values, before purchase fees. Whole-cent purchases can leave a small rounding difference.")
    with st.expander("How purchase amounts are calculated"):
        st.write("The planner uses your entered market values and chosen target weights. It allocates the available contribution across underweight ETFs to minimize the squared euro gaps to the targets. Amounts are rounded to cents; no existing holdings are sold. This is allocation arithmetic, not a forecast or a suitability assessment.")


def account_backup():
    account = account_state()
    with st.expander("Your portfolio backup"):
        st.caption("Balances are not connected to a broker. Download a backup before leaving; refreshing or reopening the app can start a new session.")
        st.download_button("Download portfolio backup", json.dumps({**account,"strategy":st.session_state["scenario"]},indent=2).encode(), "horizon_portfolio.json", "application/json")
        uploaded = st.file_uploader("Restore a portfolio backup", type=["json"], max_upload_size=1)
        if uploaded is not None and st.button("Restore backup"):
            try:
                loaded = validate_account(json.loads(uploaded.getvalue()))
                strategy = validate_request(json.loads(uploaded.getvalue()).get("strategy", st.session_state["scenario"]))
            except (ValueError,TypeError,KeyError,OverflowError) as exc:
                st.error(f"Cannot restore this file: {exc}")
            else:
                st.session_state["account"] = loaded
                st.session_state["scenario"] = strategy
                for key in list(st.session_state):
                    if key.startswith("edit_") or key == "purchase_budget":
                        del st.session_state[key]
                st.rerun()


def results_page(comparison, prices):
    st.markdown('<div class="eyebrow">Strategy comparison</div>', unsafe_allow_html=True)
    st.title("See the whole picture.")
    st.markdown('<div class="intro">Compare your original allocation, your customized strategy and MSCI ACWI side by side.</div>', unsafe_allow_html=True)
    if comparison is None:
        st.info("Historical results will appear when market data is available.")
        return
    original, custom = comparison.original, comparison.custom
    same = custom.request == original.request
    st.caption(f"Same historical sample: {prices.index[0]:%d %b %Y}–{prices.index[-1]:%d %b %Y} · EUR · one initial investment")
    st.markdown(f'<span class="pill">Original strategy · fixed</span><span class="pill">Customized strategy · {"matches original" if same else "modified"}</span><span class="pill">MSCI ACWI · fixed benchmark</span>', unsafe_allow_html=True)
    with st.expander("Compare strategy settings", expanded=not same):
        rows = []
        for i, holding in enumerate(HOLDINGS):
            rows.append({"Setting": holding["short"], "Original strategy": pct(original.request["weights"][i],1), "Customized strategy": pct(custom.request["weights"][i],1), "MSCI ACWI":"—"})
        rows += [
            {"Setting":"Rebalancing", "Original strategy":frequency_name(original.request["frequency"]), "Customized strategy":frequency_name(custom.request["frequency"]), "MSCI ACWI":"Buy and hold"},
            {"Setting":"Trading cost", "Original strategy":f"{original.request['cost_bps']:g} bps", "Customized strategy":f"{custom.request['cost_bps']:g} bps", "MSCI ACWI":f"{original.request['cost_bps']:g} bps at entry"}]
        st.dataframe(pd.DataFrame(rows),hide_index=True,width="stretch")
        st.caption("Changing your strategy leaves the original strategy and benchmark unchanged. They all use the same price history.")
    st.subheader("Cumulative performance")
    st.caption("All three series start at 1 after the initial purchase. Entry costs remain included in absolute wealth and reported measures.")
    with st.expander("Select chart period"):
        a,b = st.columns(2)
        with a:
            first=st.date_input("From",prices.index[0].date(),min_value=prices.index[0].date(),max_value=prices.index[-1].date(),key="chart_start")
        with b:
            last=st.date_input("To",prices.index[-1].date(),min_value=prices.index[0].date(),max_value=prices.index[-1].date(),key="chart_end")
        st.caption("Changes the chart window only. The comparison tables retain their explicitly labelled evaluation periods.")
    if first>last:
        st.error("The chart start date must be on or before its end date.")
    else:
        window=comparison.chart.loc[str(first):str(last)]
        if len(window)>=2:
            chart(window,"cumulative")
        else:
            st.info("Select at least two trading days.")
    def restore_chart_window():
        st.session_state["chart_start"]=prices.index[0].date()
        st.session_state["chart_end"]=prices.index[-1].date()
    st.button("Show full period",on_click=restore_chart_window)
    st.subheader("Full-sample comparison")
    rows=[{"Measure":"Annualized average return", **{name:pct(comparison.monthly[name].mean()*12) for name in comparison.monthly}}]
    for label,key,formatter in [
        ("CAGR","annualized return",pct),
        ("Annualized volatility (monthly)","annualized volatility (monthly)",pct),
        ("Maximum drawdown","max drawdown",pct),
        ("Value of €1,000 initially invested","final value of 1 EUR",lambda v:f"€{v*1000:,.2f}")]:
        rows.append({"Measure":label,"Original strategy":formatter(original.summary["Portfolio"][key]),
                     "Customized strategy":formatter(custom.summary["Portfolio"][key]),"MSCI ACWI":formatter(original.summary["Benchmark"][key])})
    st.dataframe(pd.DataFrame(rows),hide_index=True,width="stretch")
    st.caption("Average return = monthly arithmetic mean ×12. CAGR = geometric annual growth. These are different measures.")
    risk_comparison(comparison)
    with st.expander("Rebalancing, costs and return downloads"):
        records=[]
        for name, result in [("Original strategy",original),("Customized strategy",custom)]:
            records.append({"Strategy":name,"Rebalances":int(result.summary["Portfolio"]["rebalances"]),
                            "Average turnover":pct(result.summary["Portfolio"]["avg turnover"]),
                            "Cost drag per €1,000":f"€{result.cost_drag*1000:.2f}"})
        st.dataframe(pd.DataFrame(records),hide_index=True,width="stretch")
        st.caption("Turnover includes buys and sells. Cost drag compares each strategy with its own zero-cost version.")
        st.download_button("Download comparison daily returns",comparison.daily.to_csv().encode(),"horizon_comparison_daily.csv","text/csv")
        st.download_button("Download comparison monthly returns",comparison.monthly.to_csv().encode(),"horizon_comparison_monthly.csv","text/csv")


def risk_comparison(comparison):
    st.subheader("Sharpe, alpha, beta and information ratio")
    try:
        risk=compare_risk_metrics(comparison,euro_rates(notebook_fingerprint()))
    except Exception:
        logging.getLogger(__name__).exception("EUR risk comparison failed")
        st.info("EUR rate analysis is unavailable. Sharpe, alpha, beta and information ratio are not estimated from missing data.")
        if st.button("Retry EUR rate download"):
            euro_rates.clear()
            st.rerun()
        return
    label="Full-sample risk measures" if risk.full_sample else "EUR rate-covered window"
    st.caption(f"{label}: {risk.start:%b %Y}–{risk.end:%b %Y} · {risk.observations} months · identical dates for all three strategies.")
    if not risk.full_sample:
        st.info("The EUR rate series ends before the full backtest. The risk measures below apply only to the window shown above; no missing rate has been extended.")
    cols=st.columns(4)
    for col,name in zip(cols,["Sharpe ratio","Alpha (annualized)","Beta","Information ratio"]):
        value=risk.metrics.loc[name,"Customized strategy"]
        with col:
            st.metric(name,pct(value) if name=="Alpha (annualized)" else f"{value:.3f}" if pd.notna(value) else "—")
    st.caption("Cards show the customized strategy. The table compares all three on the same window.")
    formatted=risk.metrics.copy().astype(object)
    for measure in formatted.index:
        formatted.loc[measure]=risk.metrics.loc[measure].map(lambda v:"—" if pd.isna(v) else pct(v) if measure in ("Annualized average return","Annualized volatility","Alpha (annualized)","Tracking error (annualized)") else f"{v:.3f}")
    st.dataframe(formatted,width="stretch")
    with st.expander("Rolling risk · 60-month windows"):
        if risk.beta.empty:
            st.info("At least 60 consecutive rate-covered monthly observations are needed.")
        else:
            st.subheader("Rolling beta · 60 months")
            chart(risk.beta,"rolling_beta")
            st.subheader("Rolling alpha · annualized · 60 months")
            chart(risk.alpha,"rolling_alpha",percent=True)
    with st.expander("Risk measure assumptions"):
        st.write("Sharpe uses monthly excess returns and is annualized ×√12. Alpha and beta use portfolio and benchmark excess returns; alpha is annualized ×12 and beta is not annualized. Information ratio uses active returns and is annualized ×√12. The benchmark’s information ratio against itself is undefined.")
        st.write("EUR overnight proxy: ECB €STR from October 2019; EONIA minus 8.5 basis points before that date. Daily rates are compounded ACT/360 and applied from their publication date, one business day later, exactly as in the final notebook.")
        st.link_button("EUR rate source · European Central Bank","https://data.ecb.europa.eu")
    st.download_button("Download risk comparison",risk.metrics.to_csv().encode(),"horizon_risk_comparison.csv","text/csv")


@st.cache_data(show_spinner=False, ttl=86400)
def euro_rates(notebook_revision):
    return calculation_namespace()["load_euro_rates"]()


def additional_charts(result, prices, request):
    drawdown, annual, rolling, measures = investment_analytics(result)
    st.subheader("Drawdowns")
    st.caption("Falls from each previous peak. Portfolio and benchmark use the same historical window.")
    chart(drawdown.rename(columns={"Benchmark":"MSCI ACWI"}), "drawdown", percent=True)
    st.subheader("Calendar-year returns")
    fig = go.Figure()
    for name,color in [("Portfolio",BLUE),("Benchmark",RED)]:
        fig.add_bar(x=annual.index.astype(str),y=annual[name],name="MSCI ACWI" if name=="Benchmark" else name,marker_color=color)
    fig.update_layout(height=360,barmode="group",paper_bgcolor="white",plot_bgcolor="white",margin=dict(l=12,r=12,t=25,b=20),
                      font=dict(family="Open Sans, Arial",color="#14243A"),yaxis=dict(tickformat=".0%",gridcolor="#E7EDF5"),legend=dict(orientation="h",y=1.1))
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False},key="calendar_returns")
    st.caption("The first and last years can be partial. Entry and modeled trading costs are included.")
    st.subheader("Historical allocation drift")
    chart(result.weights.rename(columns=dict(zip([h["sleeve"] for h in HOLDINGS],[h["short"] for h in HOLDINGS]))),"historical_weights",percent=True,area=True)
    st.subheader("Monthly contributions · PAC")
    st.write("Compare a regular savings plan with the same contributions invested in MSCI ACWI.")
    a,b=st.columns(2)
    with a:
        initial=st.number_input("Initial investment (€)",min_value=0.,max_value=1e9,value=0.,step=100.,format="%.2f")
    with b:
        monthly=st.number_input("Monthly investment (€)",min_value=0.,max_value=1e9,value=float(account_state()["monthly"]),step=10.,format="%.2f")
    pac=simulate_contributions(prices,request,initial,monthly,benchmark_cost_bps=baseline()["cost_bps"])
    final=pac.iloc[-1]
    cols=st.columns(3)
    for col,label,value in zip(cols,["Total contributed","Portfolio value · PAC","MSCI ACWI value · PAC"],final[["Contributed","Portfolio","MSCI ACWI"]]):
        with col:
            st.metric(label,f"€{value:,.2f}")
    chart(pac,"pac_account")
    st.caption("Final-notebook PAC: contributions are invested at the start of each month, net of the stated trading cost, and earn that month’s strategy return. Contributions follow current portfolio weights. Default: €0 initially and €100 monthly. The buy-only planner on Invest is a separate allocation tool. Fractional units; no taxes. Account values include deposits.")
    if initial == 0 and monthly > 0:
        cols=st.columns(2)
        for col,label,name in zip(cols,["Portfolio money-weighted return","MSCI ACWI money-weighted return"],["Portfolio","MSCI ACWI"]):
            value=savings_money_weighted_return(monthly,len(pac),final[name])
            with col:
                st.metric(label,pct(value) if pd.notna(value) else "—")
    st.download_button("Download PAC account history",pac.to_csv().encode(),"horizon_pac_history.csv","text/csv")
    with st.expander("Chart data for your records"):
        st.download_button("Download drawdowns",drawdown.to_csv().encode(),"horizon_drawdowns.csv","text/csv")
        st.download_button("Download calendar returns",annual.to_csv().encode(),"horizon_calendar_returns.csv","text/csv")
        st.download_button("Download allocation history",result.weights.to_csv().encode(),"horizon_weights.csv","text/csv")


def regional_chart(request):
    original = regional_exposure(baseline())
    custom = regional_exposure(request)
    frames = pd.DataFrame({"MSCI World": original["MSCI World"],
                           "MSCI ACWI": original["MSCI ACWI\n(benchmark)"],
                           "Original strategy": original["Our portfolio"],
                           "Customized strategy": custom["Our portfolio"]})
    st.subheader("Regional exposure")
    st.caption("Estimated target exposure using the index-composition snapshots on record; this is not a live look-through of your account.")
    fig=go.Figure()
    for (region, row), color in zip(frames.iterrows(),[BLUE,"#6E86AC","#BDCEE6"]):
        fig.add_bar(name=region,x=frames.columns,y=row,marker_color=color,
                    text=[f"{v:.0%}" if v>=.05 else "" for v in row],textposition="inside",
                    hovertemplate="%{y:.2%}<extra>%{fullData.name}</extra>")
    fig.update_layout(height=390,barmode="stack",paper_bgcolor="white",plot_bgcolor="white",
                      margin=dict(l=12,r=12,t=30,b=55),font=dict(family="Open Sans, Arial",color="#14243A"),
                      yaxis=dict(range=[0,1],tickformat=".0%",gridcolor="#E7EDF5"),
                      legend=dict(orientation="h",y=-.3))
    st.plotly_chart(fig,width="stretch",config={"displaylogo":False},key="regional_exposure")
    st.caption("MSCI World composition: 30 Oct 2026; World Small Cap: 30 Jun 2026; ACWI: 31 Aug 2026. ACWI emerging-market share assumes 11%. Estimates use the stated target weights and retain overlap between World and Europe.")
    st.download_button("Download regional exposure",frames.to_csv().encode(),"horizon_regional_exposure.csv","text/csv")


def holdings_page(result, request):
    st.markdown('<div class="eyebrow">Know what you own</div>', unsafe_allow_html=True)
    st.title("Four sleeves. One strategy.")
    st.markdown('<div class="intro">Your ETF universe, target weights and fund costs.</div>', unsafe_allow_html=True)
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
    st.info(f"Weighted fund fee: {pct(fee, 4)} per year, using the fund fees on record. Historical proxy returns include their own fund fees.")
    regional_chart(request)
    if result is not None:
        st.subheader("Historical allocation drift")
        chart(result.weights.rename(columns=dict(zip([h["sleeve"] for h in HOLDINGS], [h["short"] for h in HOLDINGS]))), "weight drift", percent=True, area=True)
    with st.expander("Historical proxy chain"):
        st.dataframe(pd.DataFrame(PROXIES, columns=["Sleeve", "Period", "Yahoo ticker / mix", "Currency"]), hide_index=True, width="stretch")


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
            st.dataframe(pd.DataFrame(repairs, columns=["Ticker", "Date", "Removed daily return"]), hide_index=True, width="stretch")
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
        if fingerprint:
            st.caption(f"Data retrieved (UTC): {fetched}")
            st.code(fingerprint, language=None)
            manifest = {"group": "DK", "retrieved_utc": fetched, "data_sha256": fingerprint, "scenario": st.session_state["scenario"], "original_strategy": baseline(), "benchmark_cost_bps": baseline()["cost_bps"], "notebook_sha256": notebook_fingerprint(), "sample_start": str(prices.index[0].date()), "sample_end": str(prices.index[-1].date())}
            st.download_button("Download run record", json.dumps(manifest, indent=2).encode(), "horizon_run_record.json", "application/json")
        st.download_button("Download companion notebook", (ROOT / "Horizon_Companion.ipynb").read_bytes(), "Horizon_Companion.ipynb", "application/x-ipynb+json")


st.session_state.setdefault("scenario", baseline())
request = validate_request(st.session_state["scenario"])
is_baseline = request == baseline()
st.markdown('<div class="masthead"><div class="wordmark">HORIZON</div><div class="project-mark">YOUR INVESTMENT SPACE<br>Global equities · EUR</div></div>', unsafe_allow_html=True)
with st.container(key="navigation"):
    page = st.radio("Navigation", ["Portfolio", "Invest", "Performance", "Holdings"], horizontal=True, label_visibility="collapsed", key="investor_page")
a, b, c = st.columns([2, 1, 1])
with a:
    st.caption(f"{'Original strategy' if is_baseline else 'Customized strategy'} · {frequency_name(request['frequency'])} · {request['cost_bps']:g} bps · EUR")
with b:
    if st.button("Strategy settings", width="stretch"):
        edit_assumptions()
with c:
    if st.button("Reset targets", disabled=is_baseline, width="stretch"):
        st.session_state["scenario"] = baseline()
        for key in list(st.session_state):
            if key.startswith("edit_"):
                del st.session_state[key]
        st.rerun()

prices = result = comparison = None
repairs, fetched, fingerprint = [], None, None
if page == "Performance":
    try:
        with st.spinner("Loading historical market data…"):
            prices, repairs, fetched, fingerprint = market_data(notebook_fingerprint())
            comparison = evaluate_comparison(prices, request)
            result = comparison.custom
    except Exception:
        logging.getLogger(__name__).exception("Historical data initialization failed")
        st.warning("Historical market data is temporarily unavailable. Your portfolio and investment planner remain available.")
        if st.button("Retry data download"):
            market_data.clear()
            st.rerun()

# Seed only a new/untouched account; never overwrite manually saved balances.
existing_account = st.session_state.get("account")
needs_example = existing_account is None or (
    not existing_account.get("snapshots") and existing_account.get("updated") is None
    and not any(existing_account.get("values", [])))
if page in ("Portfolio", "Invest") and needs_example:
    try:
        with st.spinner("Loading your November investment example…"):
            if prices is None:
                prices, repairs, fetched, fingerprint = market_data(notebook_fingerprint())
            st.session_state["account"] = load_november_example(prices)
    except Exception:
        logging.getLogger(__name__).exception("Illustrative portfolio initialization failed")
        st.info("The November example could not be loaded. You can enter balances manually or retry the data download.")
        if st.button("Retry November example"):
            market_data.clear()
            st.rerun()

if page == "Portfolio":
    overview(request)
elif page == "Invest":
    invest_page(request)
elif page == "Performance":
    results_page(comparison, prices)
    if result is not None:
        detail = st.radio("Strategy for detailed charts and PAC", ["Original strategy", "Customized strategy"], index=0 if is_baseline else 1, horizontal=True)
        selected = comparison.original if detail == "Original strategy" else comparison.custom
        st.caption(f"Detailed charts and PAC: {detail} · {frequency_name(selected.request['frequency'])} · {selected.request['cost_bps']:g} bps")
        additional_charts(selected, prices, selected.request)
        if st.button("Refresh market data"):
            market_data.clear()
            euro_rates.clear()
            st.rerun()
        st.caption(f"Market data retrieved {fetched[:19]} UTC · sample {prices.index[0]:%d %b %Y}–{prices.index[-1]:%d %b %Y}")
else:
    holdings_page(None, request)
    account_backup()
if page == "Holdings":
    with st.expander("Information and disclosures"):
        methodology_page(prices, repairs, fetched, fingerprint)
