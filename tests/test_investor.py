"""Cash-flow and allocation invariants; no API or personal data."""
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import (baseline, calculation_namespace, contribution_plan, evaluate_scenario,
                    simulate_contributions, validate_account, load_november_example)

class InvestorTests(unittest.TestCase):
    def test_known_buy_only_correction_and_exact_capital(self):
        p=contribution_plan([700,100,100,100],[.6,.15,.15,.1],200)
        np.testing.assert_allclose(p['buys'],[20,80,80,20])
        np.testing.assert_allclose(p['after_weights'],[.6,.15,.15,.1])
        self.assertAlmostEqual(p['exact_top_up'],700/.6-1000)
        p=contribution_plan([700,100,100,100],[.6,.15,.15,.1],100)
        np.testing.assert_allclose(p['buys'],[0,50,50,0])

    def test_cents_fees_zero_targets_and_random_budgets(self):
        rng=np.random.default_rng(42)
        for _ in range(150):
            v=rng.uniform(0,10000,4);w=rng.dirichlet(np.ones(4))
            budget=round(float(rng.uniform(0,1500)),2);fee=min(budget,1.)
            p=contribution_plan(v,w,budget,fee)
            self.assertTrue((p['buys']>=0).all())
            self.assertAlmostEqual(p['buys'].sum(),round(budget-fee,2))
            np.testing.assert_allclose(p['buys']*100,np.round(p['buys']*100))
        p=contribution_plan([20,0,0,0],[0,.5,.5,0],.03)
        self.assertIsNone(p['exact_top_up']);self.assertEqual(p['buys'][0],0);self.assertEqual(p['buys'][3],0)
        self.assertAlmostEqual(p['buys'].sum(),.03)
        np.testing.assert_allclose(contribution_plan([0]*4,[.6,.15,.15,.1],100)['buys'],[60,15,15,10])
        for budget,fee in [(1,2),(-1,0),(float('nan'),0)]:
            with self.assertRaises(ValueError):
                contribution_plan([0]*4,[.6,.15,.15,.1],budget,fee)

    def test_pac_without_contributions_matches_original_wealth(self):
        rng=np.random.default_rng(52);dates=pd.bdate_range('2018-04-30','2022-11-30')
        cols=list(calculation_namespace()['WEIGHTS'])+['Benchmark']
        r=rng.normal(.0003,.007,(len(dates),5));r[0]=0
        prices=pd.DataFrame(np.cumprod(1+r,axis=0),index=dates,columns=cols)
        for freq in ('A','S','Q','M','none'):
            request={**baseline(),'frequency':freq}
            original=evaluate_scenario(prices,request)
            pac=simulate_contributions(prices,request,1000,0)
            np.testing.assert_allclose(pac['Portfolio'],original.wealth['Portfolio'].reindex(pac.index,method='ffill')*1000,rtol=1e-12)
            np.testing.assert_allclose(pac['MSCI ACWI'],original.wealth['Benchmark'].reindex(pac.index,method='ffill')*1000,rtol=1e-12)

    def test_pac_final_notebook_start_of_month_timing_and_costs(self):
        dates=pd.bdate_range('2020-04-30','2020-07-31')
        cols=list(calculation_namespace()['WEIGHTS'])+['Benchmark']
        prices=pd.DataFrame(1.,index=dates,columns=cols)
        pac=simulate_contributions(prices,baseline(),1000,100)
        # Initial entry costs are folded into the first full month in the
        # received notebook. Each monthly deposit also pays its stated cost.
        self.assertAlmostEqual(pac.iloc[0]['Portfolio'],999+99.9*.999)
        np.testing.assert_allclose(pac.iloc[-1],[1298.6001,1298.6001,1300])
        np.testing.assert_allclose(simulate_contributions(prices,baseline(),0,0),0)
        prices.iloc[-1]*=2
        pac=simulate_contributions(prices,baseline(),0,100)
        self.assertAlmostEqual(pac.iloc[-1]['Portfolio'],599.2002)

    def test_excess_return_metrics_and_missing_rate_guard(self):
        ns=calculation_namespace();index=pd.date_range('2010-01-31',periods=100,freq=ns['month_end'])
        market=np.random.default_rng(50).normal(.006,.03,len(index));rf=pd.Series(.002,index=index.to_period('M'))
        monthly=pd.DataFrame({'Portfolio':.002+1.2*(market-.002)+.001,'Benchmark':market},index=index)
        wealth=(1+monthly).cumprod()
        dd,annual,rolling,measures=ns['investment_analytics'](monthly,monthly,wealth,rf)
        self.assertAlmostEqual(measures.loc['Beta','Portfolio'],1.2)
        self.assertAlmostEqual(measures.loc['Alpha (annualized)','Portfolio'],.012)
        np.testing.assert_allclose(rolling['Beta'],1.2)
        np.testing.assert_allclose(rolling['Alpha (annualized)'],.012)
        self.assertEqual(len(rolling),41);self.assertTrue((dd<=0).all().all())
        with self.assertRaises(ValueError):
            ns['investment_analytics'](monthly,monthly,wealth,rf.iloc[:-1])

    def test_november_example_entry_cash_and_valuation(self):
        dates=pd.bdate_range('2026-10-28','2026-11-30')
        cols=list(calculation_namespace()['WEIGHTS'])+['Benchmark']
        prices=pd.DataFrame(1.,index=dates,columns=cols)
        account=load_november_example(prices)
        self.assertEqual(account['example']['requested_start'],'2026-11-01')
        self.assertEqual(account['example']['entry_date'],'2026-11-02')
        self.assertEqual(account['updated'],'2026-11-30')
        self.assertEqual(account['cost_basis'],100.)
        self.assertAlmostEqual(sum(account['values']),99.9)
        np.testing.assert_allclose(account['values'],np.array([.6,.15,.15,.1])*99.9)
        self.assertEqual(account,validate_account(account))
        # Entry is at the Nov 2 close; earlier prices cannot alter the account.
        prices.loc[:'2026-10-30']*=3
        self.assertEqual(load_november_example(prices),account)
        prices.iloc[-1]*=2
        self.assertAlmostEqual(sum(load_november_example(prices)['values']),199.8)

    def test_example_backup_rejects_corrupted_entry_metadata(self):
        cols=list(calculation_namespace()['WEIGHTS'])+['Benchmark']
        prices=pd.DataFrame(1.,index=pd.bdate_range('2026-10-30','2026-11-30'),columns=cols)
        account=load_november_example(prices)
        for change in ({'initial':-1},{'initial':101},{'entry_date':'2026-11-03'},
                       {'entry_weights':[.6,.2,.2,.1]}):
            with self.assertRaises(ValueError):
                validate_account({**account,'example':{**account['example'],**change}})

    def test_backup_rejects_nonfinite_and_inconsistent_data(self):
        a={'schema':1,'values':[100,0,0,0],'cost_basis':90,'monthly':100,
           'snapshots':[{'date':'2020-01-01','values':[100,0,0,0]}],'updated':'2020-01-01'}
        self.assertEqual(validate_account(a),a)
        for values in ([float('nan'),0,0,0],[-1,0,0,0],[100,0,0],[101,0,0,0]):
            with self.assertRaises(ValueError):validate_account({**a,'values':values})

if __name__=='__main__':unittest.main()
