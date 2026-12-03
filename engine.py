"""The submitted notebook is the single source of backtest calculations.

Only its parameter cell, data cells and named functions are executed. This file
adapts their outputs for the interface; it does not implement a second strategy.
"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
NOTEBOOK_PATH = ROOT / "source_notebook.ipynb"


def notebook_source():
    return json.loads(NOTEBOOK_PATH.read_text(encoding="utf-8"))


def cell_text(index):
    return "".join(notebook_source()["cells"][index]["source"])


def calculation_namespace():
    """Load exactly the original parameter and function definitions."""
    ns = {"np": np, "pd": pd}
    exec(compile(cell_text(4), "notebook:parameters", "exec"), ns)
    for index in (6, 7, 9, 18):
        tree = ast.parse(cell_text(index))
        functions = ast.Module(
            body=[node for node in tree.body if isinstance(node, ast.FunctionDef)],
            type_ignores=[],
        )
        exec(compile(functions, f"notebook:cell-{index}", "exec"), ns)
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
    for index in (6, 7):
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


def reconcile(prices):
    """Run the notebook's own substantive consistency checks."""
    ns = calculation_namespace()
    ns.update(prices=prices)
    exec(compile(cell_text(10), "notebook:baseline", "exec"), ns)
    exec(compile(cell_text(12), "notebook:checks", "exec"), ns)
    return True
