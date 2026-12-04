"""Regression checks for the final received notebook, independent of APIs."""
import copy
import json
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import engine

class FinalNotebookTests(unittest.TestCase):
    def test_received_sources_preserved_and_roles_survive_inserted_cells(self):
        root=Path(engine.__file__).parent
        manifest=json.loads((root/'notebook_provenance.json').read_text())
        nb=engine.notebook_source()
        cells=nb['cells'][:manifest['received_cell_count']]
        digest=hashlib.sha256(json.dumps([(c['cell_type'],c['source']) for c in cells],ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest,manifest['source_cells_sha256'])
        inserted=copy.deepcopy(nb)
        inserted['cells'].insert(0,{'cell_type':'markdown','metadata':{},'source':['Extra presentation cell']})
        with patch.object(engine,'notebook_source',return_value=inserted):
            self.assertEqual(engine.baseline()['weights'],[.6,.15,.15,.1])
            self.assertEqual(engine.calculation_namespace()['BENCHMARK_SEGMENTS'][1][0],'2012-05-01')

    def test_frozen_price_guard_detects_five_day_stale_run(self):
        ns=engine.calculation_namespace()
        dates=pd.bdate_range('2012-01-02',periods=9)
        count,end=ns['longest_zero_run'](pd.Series([.01,0,0,0,0,0,.01,0,.01],index=dates))
        self.assertEqual(count,5);self.assertEqual(end,dates[5])
        self.assertIn('assert not bad',engine.cell_text('prepare'))

    def test_pac_matches_received_function_with_fixed_benchmark(self):
        rng=np.random.default_rng(20261204)
        cols=list(engine.calculation_namespace()['WEIGHTS'])+['Benchmark']
        prices=pd.DataFrame(np.cumprod(1+rng.normal(.0003,.007,(1000,5)),axis=0),
                            index=pd.bdate_range('2018-04-30',periods=1000),columns=cols)
        request={**engine.baseline(),'weights':[.4,.25,.2,.15],'cost_bps':25}
        pac=engine.simulate_contributions(prices,request,0,100,benchmark_cost_bps=10)
        ns=engine.calculation_namespace()
        comparison=engine.evaluate_comparison(prices,request)
        for key,result_name,cost in [('Customized strategy','Portfolio',25),('MSCI ACWI','MSCI ACWI',10)]:
            expected=ns['monthly_savings_path'](comparison.monthly[key],100,cost)
            np.testing.assert_allclose(pac[result_name],expected)
        self.assertEqual(pac.Contributed.iloc[-1],len(pac)*100)
        original=engine.evaluate_scenario(prices,engine.baseline())
        self.assertAlmostEqual(original.summary['Portfolio']['annualized volatility (monthly)'],
                               original.monthly.Portfolio.std()*np.sqrt(12))

if __name__=='__main__': unittest.main()
