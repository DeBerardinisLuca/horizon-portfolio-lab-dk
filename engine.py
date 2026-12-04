"""The submitted notebook is the single source of backtest calculations.

Only its parameter cell, data cells and named functions are executed. This file
adapts their outputs for the interface; it does not implement a second strategy.
"""
from __future__ import annotations

import ast
import hashlib
import json
from io import StringIO
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import requests

ROOT = Path(__file__).resolve().parent
NOTEBOOK_PATH = ROOT / "source_notebook.ipynb"


def notebook_source():
    return json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))


def cell_text(index):
    # Stable roles survive inserted tables and charts in new notebook versions.
    if isinstance(index, str):
        matches = [c for c in notebook_source()["cells"] if c.get("metadata", {}).get("horizon_role") == index]
        if len(matches) != 1:
            raise ValueError(f"Canonical notebook must contain exactly one {index} cell.")
        return "".join(matches[0]["source"])
    return "".join(notebook_source()["cells"][index]["source"])


def calculation_namespace():
    """Load exactly the original parameter and function definitions."""
    ns = {"np": np, "pd": pd}
    exec(compile(cell_text("parameters"), "notebook:parameters", "exec"), ns)
    for index in ("download", "prepare", "strategy", "summary", "euro_rates", "performance", "savings"):
        tree = ast.parse(cell_text(index))
        functions = ast.Module(
            body=[node for node in tree.body if isinstance(node, ast.FunctionDef)],
            type_ignores=[],
        )
        exec(compile(functions, f"notebook:cell-{index}", "exec"), ns)
    ns.update(StringIO=StringIO, requests=requests)
    tree = ast.parse(cell_text("euro_rates"))
    constants = {"ECB_API", "ESTR_SERIES", "EONIA_SERIES", "ESTR_START", "EONIA_TO_ESTR_SPREAD_PCT"}
    assignments = [n for n in tree.body if isinstance(n, ast.Assign)
                   and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name)
                   and n.targets[0].id in constants]
    exec(compile(ast.Module(body=assignments, type_ignores=[]), "notebook:rate-constants", "exec"), ns)
    for cell in notebook_source()["cells"]:
        if cell["cell_type"] == "code" and "horizon-investor" in cell.get("metadata", {}).get("tags", []):
            tree = ast.parse("".join(cell["source"]))
            functions = ast.Module(body=[node for node in tree.body if isinstance(node, ast.FunctionDef)], type_ignores=[])
            exec(compile(functions, "notebook:investor-functions", "exec"), ns)
    ns["month_end"] = "ME" if int(pd.__version__.split(".")[0]) >= 3 or tuple(map(int, pd.__version__.split(".")[:2])) >= (2, 2) else "M"
    return ns


def baseline():
    ns = calculation_namespace()
    return {"weights": list(ns["WEIGHTS"].values()), "frequency": ns["REBAL_FREQ"], "cost_bps": ns["TC_BPS"]}


def validate_request(request):
    if not isinstance(request, dict):
        raise ValueError("Please enter a valid scenario.")
    weights = np.asarray(request.get("weights", []), dtype=float)
    if weights.shape != (4,) or not np.isfinite(weights).all() or (weights < 0).any() or (weights > 1).any():
        raise ValueError("Enter four weights between 0% and 100%.")
    if not np.isclose(weights.sum(), 1, atol=1e-8, rtol=0):
        raise ValueError("Portfolio weights must add up to exactly 100%.")
    frequency = request.get("frequency")
    if frequency not in ("A", "S", "Q", "M", "none"):
        raise ValueError("Choose a supported rebalancing frequency.")
    cost = float(request.get("cost_bps", 10))
    if not np.isfinite(cost) or not 0 <= cost <= 100:
        raise ValueError("Trading costs must be between 0 and 100 basis points.")
    return {"weights": weights.tolist(), "frequency": frequency, "cost_bps": cost}


def load_market_data():
    """Run the original Yahoo API download and data preparation cells unchanged."""
    import yfinance as yf
    ns = calculation_namespace()
    ns["yf"] = yf
    for index in ("download", "prepare"):
        exec(compile(cell_text(index), f"notebook:data-{index}", "exec"), ns)
    prices = ns["prices"]
    if prices.empty or len(prices) < 3 or not np.isfinite(prices.to_numpy()).all():
        raise ValueError("The API did not return a usable historical sample.")
    if not prices.index.is_monotonic_increasing or prices.index.has_duplicates:
        raise ValueError("The historical sample has an invalid date index.")
    return prices, [(str(t), str(d), float(r)) for t, d, r in ns["spikes"]]


def evaluate_scenario(prices, request):
    """Call the original notebook's backtest, benchmark and summary functions."""
    request = validate_request(request)
    ns = calculation_namespace()
    weights = dict(zip(ns["WEIGHTS"], request["weights"]))
    bt = ns["run_backtest"](prices, weights, freq=request["frequency"], tc_bps=request["cost_bps"])
    bench = ns["benchmark_returns"](prices, ns["BENCHMARK"], request["cost_bps"])
    daily = pd.concat([bt["returns"], bench], axis=1)
    wealth = (1 + daily).cumprod()
    # Notebook convention: entry cost belongs to the first full month.
    rd = daily.copy()
    rd.iloc[1] = (1 + rd.iloc[0]) * (1 + rd.iloc[1]) - 1
    monthly = (1 + rd.iloc[1:]).resample(ns["month_end"]).prod() - 1
    summaries = {
        "Portfolio": ns["summary"](daily["Portfolio"], bt["trades"]),
        "Benchmark": ns["summary"](daily["Benchmark"]),
    }
    # Table 2 uses full calendar months, excluding the entry-only partial month.
    for name in summaries:
        summaries[name]["annualized volatility (monthly)"] = monthly[name].std() * np.sqrt(12)
    # The chart starts at exactly 1; entry costs remain in absolute wealth/metrics.
    chart = wealth / wealth.iloc[0]
    no_cost = ns["run_backtest"](prices, weights, freq=request["frequency"], tc_bps=0)
    cost_drag = (1 + no_cost["returns"]).prod() - wealth["Portfolio"].iloc[-1]
    return SimpleNamespace(
        request=request, daily=daily, monthly=monthly, wealth=wealth,
        chart=chart, weights=bt["weights"], trades=bt["trades"],
        summary=summaries, cost_drag=float(cost_drag),
    )


def data_fingerprint(prices):
    return hashlib.sha256(prices.to_csv(float_format="%.12g").encode()).hexdigest()


def notebook_fingerprint():
    return hashlib.sha256(NOTEBOOK_PATH.read_bytes()).hexdigest()


def client_holdings(descriptions):
    """Use fund identities/fees from the current canonical notebook's table."""
    tree = ast.parse(cell_text("holdings"))
    rows = [ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "holdings_rows" for t in node.targets)]
    if len(rows) != 1:
        raise ValueError("Missing canonical client holdings table.")
    by_sleeve = {h["sleeve"]: h for h in descriptions}
    weights = calculation_namespace()["WEIGHTS"]
    result = []
    for role, sleeve, fund, isin, ter in rows[0]:
        if sleeve not in by_sleeve or sleeve not in weights:
            raise ValueError("The client fund table uses an unsupported sleeve.")
        result.append({**by_sleeve[sleeve], "role": role, "fund": fund,
                       "isin": isin, "ter": ter, "weight": weights[sleeve]})
    if [h["sleeve"] for h in result] != list(weights):
        raise ValueError("Client holdings must follow the configured sleeve order.")
    return result


def regional_exposure(request):
    """Execute only the notebook's region-data assignments, without plot code."""
    request = validate_request(request)
    ns = calculation_namespace()
    ns["WEIGHTS"] = dict(zip(ns["WEIGHTS"], request["weights"]))
    allowed = {"US_SHARE", "EM_SHARE", "ptf_us", "ptf_em", "exposure"}
    tree = ast.parse(cell_text("regions"))
    selected = [node for node in tree.body if isinstance(node, ast.Assign)
                and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id in allowed]
    exec(compile(ast.Module(body=selected, type_ignores=[]), "notebook:regional-data", "exec"), ns)
    exposure = ns["exposure"]
    if not np.allclose(exposure.sum(), 1) or (exposure.to_numpy() < 0).any():
        raise ValueError("Invalid regional exposure assumptions.")
    return exposure


def evaluate_comparison(prices, request):
    """Keep the original immutable and use one unchanged benchmark in all views.

    Original strategy and benchmark retain notebook defaults. Only the customized
    strategy changes. All three are evaluated on the same prepared API sample.
    """
    original = evaluate_scenario(prices, baseline())
    custom = evaluate_scenario(prices, request)
    # A custom cost assumption belongs to the custom strategy, not the comparator.
    for attribute in ("daily", "monthly", "wealth", "chart"):
        frame = getattr(custom, attribute).copy()
        frame["Benchmark"] = getattr(original, attribute)["Benchmark"]
        setattr(custom, attribute, frame)
    custom.summary = {**custom.summary, "Benchmark": original.summary["Benchmark"].copy()}
    def frame(attribute):
        source, changed = getattr(original, attribute), getattr(custom, attribute)
        return pd.DataFrame({"Original strategy": source["Portfolio"],
                             "Customized strategy": changed["Portfolio"],
                             "MSCI ACWI": source["Benchmark"]})
    return SimpleNamespace(original=original, custom=custom,
                           daily=frame("daily"), monthly=frame("monthly"),
                           wealth=frame("wealth"), chart=frame("chart"))


def compare_risk_metrics(comparison, risk_free):
    """One common contiguous rate-covered sample for every reported risk metric."""
    periods = comparison.monthly.index.to_period("M")
    index = comparison.monthly.index[(periods >= risk_free.index.min()) & (periods <= risk_free.index.max())]
    if len(index) < 2:
        raise ValueError("Insufficient overlapping monthly EUR rate observations.")
    if not pd.period_range(index[0], index[-1], freq="M").equals(index.to_period("M")):
        raise ValueError("Monthly returns must have a consecutive calendar index.")
    ns = calculation_namespace()
    stats, betas, alphas = {}, {}, {}
    for label, result in [("Original strategy", comparison.original), ("Customized strategy", comparison.custom)]:
        _, _, rolling, measures = ns["investment_analytics"](
            result.daily, result.monthly.loc[index], result.wealth, risk_free)
        rf = risk_free.reindex(index.to_period("M")).copy()
        rf.index = index
        rf.name = "Risk-free"
        table = ns["performance_table"](result.monthly.loc[index], result.daily, rf)
        table = table.rename(index={"Beta (not annualized)":"Beta"})
        selected = ["Annualized average return", "Annualized volatility", "Sharpe ratio",
                    "Alpha (annualized)", "t-stat of alpha", "Beta",
                    "Tracking error (annualized)", "Information ratio"]
        stats[label] = table.loc[selected,"Portfolio"]
        betas[label] = rolling["Beta"]
        alphas[label] = rolling["Alpha (annualized)"]
    stats["MSCI ACWI"] = table.loc[selected,"Benchmark (MSCI ACWI)"]
    return SimpleNamespace(metrics=pd.DataFrame(stats), beta=pd.DataFrame(betas),
                           alpha=pd.DataFrame(alphas), start=index[0], end=index[-1],
                           observations=len(index), full_sample=len(index) == len(periods))


def contribution_plan(values, target, budget, fee=0):
    return calculation_namespace()["contribution_plan"](values, target, budget, fee)


def simulate_contributions(prices, request, initial, monthly, benchmark_cost_bps=None):
    """Use the final notebook's start-of-month PAC and trade-cost convention."""
    request = validate_request(request)
    ns = calculation_namespace()
    initial, monthly = float(initial), float(monthly)
    if not np.isfinite([initial, monthly]).all() or min(initial, monthly) < 0:
        raise ValueError("Initial and monthly investments must be finite and nonnegative.")
    scenario = evaluate_scenario(prices, request)
    benchmark_cost = request["cost_bps"] if benchmark_cost_bps is None else benchmark_cost_bps
    comparator = evaluate_scenario(prices, {**baseline(), "cost_bps": benchmark_cost})
    index = scenario.monthly.index
    result = pd.DataFrame(index=index)
    for name, result_name, evaluated, cost in [
        ("Portfolio", "Portfolio", scenario, request["cost_bps"]),
        ("Benchmark", "MSCI ACWI", comparator, benchmark_cost)]:
        result[result_name] = ns["monthly_savings_path"](evaluated.monthly[name], monthly, cost)
        result[result_name] += initial * evaluated.wealth[name].reindex(index, method="ffill")
    result["Contributed"] = initial + monthly * np.arange(1, len(index) + 1)
    return result


def savings_money_weighted_return(contribution, n_months, final_value):
    if contribution <= 0 or final_value <= 0:
        return np.nan
    from scipy.optimize import brentq
    ns = calculation_namespace()
    ns["brentq"] = brentq
    return ns["money_weighted_return"](contribution, n_months, final_value)



def investment_analytics(result, risk_free=None):
    return calculation_namespace()["investment_analytics"](result.daily, result.monthly, result.wealth, risk_free)


def load_november_example(prices):
    ns = calculation_namespace()
    return ns["november_example"](prices, ns["WEIGHTS"], ns["REBAL_FREQ"], ns["TC_BPS"], initial=100.)


def validate_account(account):
    """Strictly validate user-imported account snapshots before changing session data."""
    from datetime import date
    if not isinstance(account, dict) or account.get("schema") != 1:
        raise ValueError("Unsupported backup format.")
    def balances(value):
        v = np.asarray(value, dtype=float)
        if v.shape != (4,) or not np.isfinite(v).all() or (v < 0).any() or (v > 1e12).any():
            raise ValueError("Each balance must be between €0 and €1 trillion.")
        return v.tolist()
    values = balances(account["values"])
    basis = account.get("cost_basis")
    if basis is not None:
        basis = float(basis)
        if not np.isfinite(basis) or not 0 <= basis <= 1e12:
            raise ValueError("Invalid cost basis.")
    monthly = float(account["monthly"])
    if not np.isfinite(monthly) or not 0 <= monthly <= 1e9:
        raise ValueError("Invalid monthly contribution.")
    history = account.get("snapshots", [])
    if not isinstance(history, list) or len(history) > 2000:
        raise ValueError("A backup can contain at most 2,000 snapshots.")
    snapshots = []
    for row in history:
        if not isinstance(row, dict):
            raise ValueError("Invalid snapshot.")
        day = date.fromisoformat(row["date"])
        if day > date.today():
            raise ValueError("Snapshot dates cannot be in the future.")
        snapshots.append({"date": day.isoformat(), "values": balances(row["values"])})
    if len({s["date"] for s in snapshots}) != len(snapshots):
        raise ValueError("Snapshot dates must be unique.")
    snapshots.sort(key=lambda row: row["date"])
    updated = account.get("updated")
    if updated is not None:
        updated = date.fromisoformat(updated).isoformat()
    if snapshots and (updated != snapshots[-1]["date"] or values != snapshots[-1]["values"]):
        raise ValueError("Current balances must match the latest snapshot.")
    result = {"schema": 1, "values": values, "cost_basis": basis, "monthly": monthly,
              "snapshots": snapshots, "updated": updated}
    example = account.get("example")
    if example is not None:
        if not isinstance(example, dict) or not snapshots:
            raise ValueError("Invalid illustrative account metadata.")
        initial = float(example["initial"])
        requested = date.fromisoformat(example["requested_start"])
        entry = date.fromisoformat(example["entry_date"])
        weights = np.asarray(example["entry_weights"], dtype=float)
        if (not np.isfinite(initial) or not 0 < initial <= 1e12 or initial != basis
            or weights.shape != (4,) or not np.isfinite(weights).all() or (weights < 0).any()
            or not np.isclose(weights.sum(), 1, atol=1e-8, rtol=0)
            or requested > entry or entry.isoformat() != snapshots[0]["date"]):
            raise ValueError("Invalid illustrative investment settings.")
        result["example"] = {"initial": initial, "requested_start": requested.isoformat(),
                             "entry_date": entry.isoformat(), "entry_weights": weights.tolist()}
    return result


def reconcile(prices):
    """Run the notebook's own substantive consistency checks."""
    ns = calculation_namespace()
    ns.update(prices=prices)
    exec(compile(cell_text("baseline"), "notebook:baseline", "exec"), ns)
    exec(compile(cell_text("checks"), "notebook:checks", "exec"), ns)
    return True
