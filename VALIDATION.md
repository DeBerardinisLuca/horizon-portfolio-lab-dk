# Validation record

## Completed locally

- Python syntax checks for app.py, engine.py and content.py passed.
- Thirteen offline financial-engine and investor-workflow tests passed, including 15 combinations of
  frequency and transaction costs checked against the original notebook.
- The notebook's own weight-sum, buy-and-hold, rebalancing-date and cost-drag
  checks passed on the deterministic test fixture.
- The source and companion notebooks parse successfully and contain no saved
  output images or execution artifacts.
- The source package contains no personal Patrimonio data, credentials or
  authentication tokens.

## Verified on Streamlit, 3 December 2026

App: https://horizon-portfolio-lab-dk.streamlit.app/

Source: https://github.com/DeBerardinisLuca/horizon-portfolio-lab-dk

- Deployment completed with Python 3.12.16 and the versions now pinned in
  requirements.txt. PyArrow 24.0.0 matches the effective hosted runtime.
- The live API sample contains 4,756 observations, 30 April 2008–30 November 2026.
- Baseline: portfolio CAGR 8.61%, monthly-based annualized volatility 13.42%,
  maximum drawdown -47.77%, final value of EUR 1 equal to 4.6422, 18 rebalances.
- Benchmark: CAGR 8.75%, volatility 13.39%, maximum drawdown -46.19%, final
  value of EUR 1 equal to 4.7531. These match the supplied draft's rounding.
- Semiannual rebalancing recalculated to CAGR 8.59%, final wealth 4.6253,
  average turnover 2.68%, and trading-cost drag EUR 9.22 per EUR 1,000.
- A 90% allocation was rejected with a clear 100%-total validation message.
- Reset baseline restored the annual, 10 bps strategy.
- The chart window changed to 2018 and the repaired callback restored 2008.
- All four views rendered, including comparison and weight-drift charts,
  holdings/ISINs/fees, methodology, risks, source links and download controls.
- The desktop layout was visually inspected after the navigation fix.

Data retrieval timestamp: 2026-12-03T15:34:39.482257+00:00

Prepared-data SHA-256:
df3cb7216d042ebc678df4efc2a19ba4ba909db52ccec7a89f351c97d258df48

## Remaining verification limits

The browser's viewport override did not change its rendered width; a real phone
layout check remains outstanding. Responsive styling is included. The companion
notebook's ordinary Python cells compile, but it has not been run in a fresh
Colab session during this task. Final full-precision report/notebook/app
reconciliation should use the group's final API retrieval.

## Investor redesign — local checks

- Buy-only purchase amounts conserve the available budget to the cent, including
  explicit fees; zero target weights receive no purchases.
- A known drifted allocation restores exactly to 60/15/15/10 with sufficient cash.
- PAC with zero monthly contributions matches original wealth for all five
  rebalance frequencies to numerical tolerance.
- Flat markets preserve contributed cash less the modeled initial cost;
  month-end payments never earn the return on their own payment date.
- Known synthetic excess returns produce beta 1.2 and annual alpha 0.012, including
  every complete rolling window. Missing EUR-rate observations are rejected.
- Backup validation rejects nonfinite balances and inconsistent snapshots.
- Notebook extension functions are identical in the source and companion files.

The appended EUR analysis is conditional on actual API rate coverage. Its
covered-window measures do not replace full-sample statistics in the report.
## Investor redesign — verified live, 3 December 2026

- Published investor interface commit 7e458b9c9e86a4e3103b0cd7b4e3b7630ef1098b.
- Balance entry and allocation comparison rendered correctly. A test account
  of 700/100/100/100 EUR allocated a 100 EUR contribution as 0/50/50/0;
  minimum additional capital without selling was 166.67 EUR.
- All four investor views rendered. Backup download and 1MB JSON restore controls
  rendered without API errors. Backup restore validation was checked offline;
  a live restore round-trip has not been performed.
- Lump-sum baseline unchanged: CAGR 8.61%, terminal 4.6422 vs 4.7531.
- PAC with 1,000 EUR initially and 100 EUR per month displayed 23,300 contributed,
  terminal portfolio 71,562.07 and benchmark 75,224.10 EUR.
- Changing the monthly contribution to zero reproduced 4,642.23 portfolio and
  4,753.11 benchmark EUR, agreeing with the initial-investment scenario.
- Cumulative, drawdown, annual return, allocation drift and PAC charts rendered.
- FRED API download succeeded. Rolling beta and alpha rendered on May 2008–Jan
  2026 covered observations (60 months per point), explicitly a shorter sample.
- Covered-window portfolio beta 0.975421, annual alpha 0.00133261, Sharpe 0.595521,
  information ratio -0.0215401. These are not full-sample report measures.
- Main interface no longer contains the academic project introduction/footer.



## Three-way comparison update — local verification

- Fifteen offline tests passed. New tests verify original strategy and benchmark
  invariance when custom weights/frequency/costs change, normalization of all
  three cumulative series, PAC benchmark-cost parity and common-window risk
  metrics. Missing interior rate observations are rejected.
- Python compilation checks passed.
- Word assumptions and assignment were read and checked. The newly attached
  core_satellite_backtest (2).ipynb could not be opened. Existing calculations
  remain unchanged; final reconciliation against that attachment is outstanding.
- The Word CAGR/annualized arithmetic return naming mismatch remains a report
  issue; the app preserves correct separate labels.

## Three-way comparison — verified live

- Update commit 31d14ce33e5c690559fcbb68970ca9523394d915; test commit
  e27128c8538fbdb59d0bafa576f80a86e59d4225. A runtime reboot cleared a stale
  module import following the update.
- Three cumulative series and separate original/custom labels rendered.
- Original full-sample CAGR 8.61%, arithmetic mean return 9.20%, volatility
  13.42%, drawdown -47.77%, terminal EUR 4,642.23 per initial EUR 1,000.
- EUR risk window May 2008–January 2026, 213 months. Baseline visible metrics:
  Sharpe 0.596, alpha 0.13% annualized, beta 0.975, IR -0.022.
- Custom test: World 50%, EM 25%, Europe 15%, Small Caps 10%, annual, 25 bps.
  Visible custom metrics recalculated to Sharpe 0.562, alpha -0.24%, beta 0.969,
  IR -0.136. Original risk metrics stayed unchanged. PAC benchmark retained
  EUR 75,224.10; custom PAC recalculated to EUR 67,645.40.
- Downloaded the live daily comparison CSV and recomputed summary metrics with
  the canonical notebook's function. Original/benchmark rounded CAGR matched
  8.61%/8.75%; dates and distinct custom initial trading costs were verified.
- Reset restored the original configuration.
- Final comparison against the newly attached notebook remains blocked; this
  validation applies to the canonical notebook already in the repository.

## Reattached notebook — reconciliation completed

The readable source is core_satellite_backtest (2) (1).ipynb, received as
libfile_8ae0346da1d881918defac6add7e5388. All 11 mapped pre-existing code cells
(configuration, data preparation, backtest, checks, returns, figures, summary
and exports) are byte-for-byte identical in source text. The two inserted code
cells add the holdings table and regional exposure figure. This supersedes
the attachment-access limitation recorded above.

The updated canonical notebook preserves the received source code, strips saved
outputs and appends the existing investor extensions. The companion retains
the same calculations and normalizes only the displayed cumulative chart.
The engine uses stable cell roles so inserted figures no longer shift its inputs.
Client fund metadata and geographic inputs are loaded from these source cells.
Sixteen offline tests passed, including original-notebook parity, regional
weights and fixed reference-index exposures. Original US exposure is 50.047%
and weighted TER is 0.0725%. The Word prose's approximate 48% US figure is stale
relative to the more precise regional inputs in this notebook.

## November example — offline verification

- Eighteen tests passed, including first-trading-day entry on 2 November 2026,
  the EUR 100 initial capital, EUR 99.90 value in flat markets after the 10 bps
  entry cost, exact target allocation, and independence from pre-entry prices.
- A final-day doubling of all proxies produces EUR 199.80 with no cash flows.
- Example backups preserve entry metadata and reject inconsistent capital,
  weights or dates.
- Original strategy and performance tests remain unchanged and pass.
- AI disclosure remains in the notebook and README. The app AI paragraph and
  footer are removed, and Information and disclosures is restricted to Holdings.
