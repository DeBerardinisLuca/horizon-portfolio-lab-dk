# Final notebook integration — validation record

## Source

Received `Group_DK_FinalCode (1).ipynb` on 4 December 2026. All 30 cell sources
are preserved unchanged in the canonical source and companion notebooks.
Saved outputs are stripped. Role metadata supports inserted presentation cells.
The source-cell digest is recorded in notebook_provenance.json and tested.

## Completed local verification

- 21 offline tests passed, including original backtest parity across five
  frequencies and three cost levels, inserted-cell compatibility, frozen-price
  detection, common-window metrics, final PAC cash flows and investor backups.
- Python compilation passed for app.py, engine.py and content.py.
- Ran every ordinary code cell of the received notebook sequentially in a fresh
  local Python process with its dependencies installed. The Colab pip cell was
  skipped because dependencies had already been installed. This is a local
  end-to-end execution, not a claimed fresh Google Colab execution.
- Downloaded market data from Yahoo Finance and rates from the ECB Data Portal.
- Compared app daily/monthly returns directly with notebook outputs, risk
  measures directly with performance_table, and PAC paths directly with savings.
  All comparisons passed; no reference number is substituted for API results.
- Removed the obsolete personal-project references from README and updated all
  published proxy dates to the corrected benchmark switch on 1 May 2012.

## Recomputed results

Sample: 30 April 2008–30 November 2026; 223 full monthly returns May 2008–Nov 2026.

| Measure | Portfolio | MSCI ACWI |
| --- | ---: | ---: |
| Final EUR per initial EUR 1,000 | 4,642.231742 | 5,590.393555 |
| CAGR | 8.611388% | 9.703005% |
| Annualized monthly volatility | 13.453113% | 13.472392% |
| Sharpe ratio | 0.6326 | 0.7063 |
| Maximum drawdown | -47.766408% | -46.193321% |
| PAC final EUR, zero initial + EUR 100/month | 67,461.1199 | 75,080.5956 |

Portfolio annual alpha approximately -0.78%, t-statistic -1.1688, beta 0.9768,
tracking error approximately 2.84%, information ratio -0.3536.
ECB-based monthly risk-free coverage is complete; annualized mean is 0.66%.
PAC contributions total EUR 22,300; money-weighted returns round to 10.83%/11.80%.

## Conventions and verification limits

Performance volatility follows Table 2's complete months rather than the
implementation-scenario summary's additional entry-only month. The latter
function is preserved unchanged in the source notebook. App PAC now follows
the final start-of-month contribution rule, including its stated trading costs.
The Invest buy-only planner remains a distinct practical allocation tool.

## Verified live on Streamlit, 4 December 2026

- Application integration commit: 1bd03adfdacb672c029806d2aad8b7f3fd2b63df.
- Test commit: cf92f8d990e2f0cb7d017cef209855bfbc2edd66.
- The live full-sample table displayed CAGR 8.61% / 9.70%, terminal values
  EUR 4,642.23 / EUR 5,590.39 and monthly volatility 13.45% / 13.47%.
- Risk coverage displayed May 2008–November 2026, 223 months, with Sharpe
  0.633, annual alpha -0.78%, beta 0.977 and information ratio -0.354.
- Default PAC displayed EUR 22,300 contributed, terminal values EUR 67,461.12
  / EUR 75,080.60 and money-weighted returns 10.83% / 11.80%.
- A custom scenario (World 50%, EM 25%, Europe 15%, Small Cap 10%, annual,
  25 bps) recalculated to Sharpe 0.598, alpha -1.18%, beta 0.975 and IR -0.421.
  Its PAC ended at EUR 63,797.35; the benchmark stayed EUR 75,080.60.
- Reset restored original settings. Portfolio, Invest, Performance and Holdings
  rendered without errors. The November EUR 100 example and ISINs remained present.
- Published README contains no obsolete personal-project references and describes
  the corrected benchmark switch. The live retrieval timestamp was
  2026-12-04T13:08:36 UTC. No manual restart was needed.

Browser CSV-download automation did not return a file for the table; validation
used the visible table cells and live metrics, alongside the local API parity run.
