"""Meaningful, offline checks of the app/notebook contract."""
import sys
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from engine import baseline, calculation_namespace, evaluate_scenario, reconcile, validate_request, evaluate_comparison, compare_risk_metrics, simulate_contributions, client_holdings, regional_exposure, cell_text


class EngineContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rng = np.random.default_rng(20261203)
        idx = pd.bdate_range("2018-04-30", "2022-11-30")
        columns = list(calculation_namespace()["WEIGHTS"]) + ["Benchmark"]
        returns = rng.normal(.00025, .008, (len(idx), len(columns)))
        returns[0] = 0
        cls.prices = pd.DataFrame(np.cumprod(1 + returns, axis=0), index=idx, columns=columns)

    def test_baseline_and_original_notebook_checks(self):
        self.assertEqual(baseline(), {"weights": [.6, .15, .15, .1], "frequency": "A", "cost_bps": 10})
        self.assertTrue(reconcile(self.prices))

    def test_wrapper_matches_notebook_for_every_frequency(self):
        for freq in ("A", "S", "Q", "M", "none"):
            for cost in (0, 10, 25):
                with self.subTest(frequency=freq, cost=cost):
                    ns = calculation_namespace()
                    weights = dict(zip(ns["WEIGHTS"], [.4, .25, .2, .15]))
                    direct = ns["run_backtest"](self.prices, weights, freq=freq, tc_bps=cost)
                    result = evaluate_scenario(self.prices, {"weights": list(weights.values()), "frequency": freq, "cost_bps": cost})
                    pd.testing.assert_series_equal(result.daily["Portfolio"], direct["returns"])
                    pd.testing.assert_frame_equal(result.weights, direct["weights"])
                    pd.testing.assert_frame_equal(result.trades, direct["trades"])
                    self.assertAlmostEqual(result.summary["Portfolio"]["annualized return"], ns["summary"](direct["returns"])["annualized return"])

    def test_initial_purchase_cost_is_retained_and_chart_starts_at_one(self):
        result = evaluate_scenario(self.prices, baseline())
        np.testing.assert_allclose(result.daily.iloc[0], [-.001, -.001])
        np.testing.assert_allclose(result.wealth.iloc[0], [.999, .999])
        np.testing.assert_allclose(result.chart.iloc[0], [1., 1.])
        np.testing.assert_allclose((1 + result.monthly).prod(), result.wealth.iloc[-1])

    def test_no_future_price_changes_past_returns(self):
        original = evaluate_scenario(self.prices, baseline())
        changed = self.prices.copy()
        changed.loc["2021-01-01":] *= 1.3
        alternate = evaluate_scenario(changed, baseline())
        pd.testing.assert_frame_equal(original.daily.loc[:"2020-12-31"], alternate.daily.loc[:"2020-12-31"])

    def test_annual_flags_do_not_trade_at_incomplete_sample_end(self):
        result = evaluate_scenario(self.prices, baseline())
        self.assertNotIn(self.prices.index[-1], result.trades.index)
        self.assertEqual(set(result.trades.index[1:].month), {12})

    def test_cost_and_rebalance_changes_recalculate(self):
        original = evaluate_scenario(self.prices, baseline())
        altered = evaluate_scenario(self.prices, {**baseline(), "frequency": "M", "cost_bps": 25})
        self.assertNotEqual(len(original.trades), len(altered.trades))
        self.assertNotAlmostEqual(original.wealth["Portfolio"].iloc[-1], altered.wealth["Portfolio"].iloc[-1])
        self.assertGreater(altered.cost_drag, 0)

    def test_three_way_comparison_keeps_original_and_benchmark_fixed(self):
        request={"weights":[.4,.25,.2,.15],"frequency":"M","cost_bps":25}
        comparison=evaluate_comparison(self.prices,request)
        baseline_result=evaluate_scenario(self.prices,baseline())
        direct_custom=evaluate_scenario(self.prices,request)
        for attribute in ("daily","monthly","wealth","chart"):
            frame=getattr(comparison,attribute)
            pd.testing.assert_series_equal(frame["Original strategy"],getattr(baseline_result,attribute)["Portfolio"],check_names=False)
            pd.testing.assert_series_equal(frame["MSCI ACWI"],getattr(baseline_result,attribute)["Benchmark"],check_names=False)
            pd.testing.assert_series_equal(frame["Customized strategy"],getattr(direct_custom,attribute)["Portfolio"],check_names=False)
        np.testing.assert_allclose(comparison.chart.iloc[0],[1,1,1])
        self.assertAlmostEqual(comparison.custom.daily["Benchmark"].iloc[0],-.001)
        self.assertAlmostEqual(comparison.custom.daily["Portfolio"].iloc[0],-.0025)
        pac=simulate_contributions(self.prices,request,1000,0,benchmark_cost_bps=10)
        np.testing.assert_allclose(pac["MSCI ACWI"],comparison.wealth["MSCI ACWI"].reindex(pac.index,method="ffill")*1000)

    def test_risk_comparison_uses_identical_dates_and_rejects_missing_rates(self):
        comparison=evaluate_comparison(self.prices,{**baseline(),"weights":[.4,.25,.2,.15]})
        index=comparison.monthly.index.to_period("M")
        rf=pd.Series(.001,index=index[:-4])
        risk=compare_risk_metrics(comparison,rf)
        self.assertEqual(list(risk.metrics.columns),["Original strategy","Customized strategy","MSCI ACWI"])
        self.assertFalse(risk.full_sample)
        self.assertEqual(risk.end,comparison.monthly.index[-5])
        self.assertEqual(risk.observations,len(index)-4)
        for name,result in [("Original strategy",comparison.original),("Customized strategy",comparison.custom)]:
            monthly=result.monthly.loc[:risk.end]
            rates=rf.reindex(monthly.index.to_period("M")).copy()
            rates.index=monthly.index; rates.name="Risk-free"
            expected=calculation_namespace()["performance_table"](monthly,result.daily,rates)
            expected=expected.rename(index={"Beta (not annualized)":"Beta"})
            pd.testing.assert_series_equal(risk.metrics[name],expected.loc[risk.metrics.index,"Portfolio"],check_names=False)
        with self.assertRaises(ValueError):
            compare_risk_metrics(comparison,rf.drop(rf.index[5]))

    def test_latest_notebook_holdings_and_regional_exposure(self):
        from content import HOLDINGS
        rows=client_holdings(HOLDINGS)
        self.assertEqual([h["isin"] for h in rows],[h["isin"] for h in HOLDINGS])
        self.assertAlmostEqual(sum(h["weight"]*h["ter"] for h in rows),.000725)
        exposure=regional_exposure(baseline())
        self.assertAlmostEqual(exposure.loc["United States","Our portfolio"],.50047)
        self.assertAlmostEqual(exposure.loc["Emerging markets","Our portfolio"],.15)
        np.testing.assert_allclose(exposure.sum(),1.)
        custom=regional_exposure({**baseline(),"weights":[.5,.25,.15,.1]})
        self.assertAlmostEqual(custom.loc["United States","Our portfolio"],.4277)
        pd.testing.assert_series_equal(exposure["MSCI ACWI\n(benchmark)"],custom["MSCI ACWI\n(benchmark)"])
        self.assertIn("def run_backtest",cell_text("strategy"))
        self.assertIn("def summary",cell_text("summary"))

    def test_allocation_validation(self):
        invalid = [[.6, .15, .15, .2], [-.1, .3, .3, .5], [float("nan"), .2, .3, .5], [.5, .5]]
        for weights in invalid:
            with self.subTest(weights=weights), self.assertRaises(ValueError):
                validate_request({**baseline(), "weights": weights})
        for cost in (-1, 101, float("nan")):
            with self.subTest(cost=cost), self.assertRaises(ValueError):
                validate_request({**baseline(), "cost_bps": cost})


if __name__ == "__main__":
    unittest.main()
