# Horizon — Portfolio Lab

NOVA SBE · 2270 Financial Modeling · Group DK

Live app: https://horizon-portfolio-lab-dk.streamlit.app/

Source: https://github.com/DeBerardinisLuca/horizon-portfolio-lab-dk

An investor-facing Streamlit dashboard for the group's four-ETF core-satellite
strategy, with portfolio balances, a buy-only contribution planner, historical
comparisons and fund information. The interface uses NOVA SBE-inspired blue and red.

## Run

Requires Python 3.12 and internet access to Yahoo Finance and the ECB Data Portal.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On Windows activate with `.venv\Scripts\activate`.

## Authoritative final notebook

The source is `Group_DK_FinalCode (1).ipynb`, received on 4 December 2026. Its 30
original cell sources are preserved unchanged at the beginning of
`source_notebook.ipynb`; saved outputs are stripped. Explicit role metadata lets
`engine.py` find parameters, data preparation, backtest, ECB-rate, performance and
savings functions despite inserted presentation cells. Investor utilities are
appended separately. `notebook_provenance.json` records a source-cell digest.
`latest_received_notebook.ipynb` contains just those final received cells;
`Horizon_Companion.ipynb` contains the same calculations and utilities.

Baseline: 60% MSCI World, 15% Emerging Markets, 15% Europe, 10% World Small Cap;
annual December rebalancing; 10 bps per value traded including the initial purchase;
MSCI ACWI benchmark; EUR reporting; valuation base 30 April 2008 and last return
30 November 2026. Yahoo's exclusive API end is 1 December 2026.

The benchmark uses USD-listed ACWI converted to EUR through April 2012, then
**IUSQ.DE from 1 May 2012**. Its earlier frozen Yahoo prices are excluded. The
notebook's unchanged preparation cell rejects any used series with at least five
consecutive trading-day returns equal to zero; spike and FX checks also run.

Final notebook reference results (rounded):

| Measure | Portfolio | MSCI ACWI |
| --- | ---: | ---: |
| CAGR | 8.61% | 9.70% |
| EUR 1,000 initially invested | EUR 4,642 | EUR 5,590 |
| Annualized arithmetic return | 9.20% | 10.20% |
| Annualized monthly volatility | 13.45% | 13.47% |
| Sharpe ratio | 0.63 | 0.71 |

These are validation references, never fallback data. The app calculates from
APIs using notebook functions. Unavailable APIs produce an unavailable state.
Yahoo can revise historical observations.

## Calculation conventions

Monthly statistics use the final notebook's 223 full months, May 2008–November
2026, folding entry cost into the first month. Displayed volatility follows its
prospectus performance table, not the implementation summary's entry-only month.
CAGR and absolute wealth retain all modeled costs. The app's cumulative chart
starts at exactly 1. Chart date controls do not change the evaluation sample.

Risk measures call the final `performance_table`: ECB €STR from October 2019,
EONIA minus 8.5 bps earlier, daily ACT/360 compounding and publication-date lag.
Sharpe uses excess-return volatility; alpha is annualized and beta is not.
Alpha t-statistic, tracking error and information ratio follow the same function.
The old interbank proxy is no longer used. Rolling beta/alpha use 60-month windows.

Original strategy and benchmark stay fixed when custom weights, frequency or
costs change. Comparisons use identical months. Price and rate caches are keyed
by the canonical notebook SHA-256; a new notebook invalidates both caches.

## Investor views and savings

- **Portfolio:** explicitly illustrative EUR 100 investment requested for
  1 November 2026, entered at the first available close on 2 November and valued
  through 30 November with strategy proxies. Manual balances replace the example.
- **Invest:** buy-only suggestions towards underweight ETFs, with explicit fees
  and cent rounding. No orders are placed.
- **Performance:** original/custom/benchmark charts, drawdowns, annual returns,
  allocation drift, risk metrics and historical monthly savings.
- **Holdings:** names, ISINs, targets, fees, dated regional estimates, proxies,
  information and JSON account backup.

Historical PAC uses the final `monthly_savings_path`: EUR 100 at each month's
start, each deposit net of the stated trade cost, allocated at current weights
and earning that month's return. Default initial capital is zero. Reference:
EUR 22,300 contributed; final EUR 67,461 / EUR 75,081; annual money-weighted
returns 10.83% / 11.80%. Optional initial capital adds the same scenario's lump-sum
path. Benchmark costs remain original when custom costs change. The Invest
buy-only planner is a separate practical tool, not the historical PAC rule.
Fractional units are assumed; taxes and inflation are excluded.

Balances and snapshots remain in each Streamlit session, outside shared market
caches. Validated JSON backups preserve them. No broker connection, user database,
persistent login or trade execution is provided.

## Tests and deployment

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py engine.py content.py
```

Tests cover source provenance, inserted cells, frozen-price detection, direct
notebook parity, monthly compounding, fixed comparators, final PAC cash flows,
buy-only allocation and backup validation. Synthetic prices appear only in tests.

Deploy this repository in Streamlit Community Cloud with `app.py`, Python 3.12
and `requirements.txt`; retain `.streamlit/config.toml` and `tests/`. Do not upload
credentials, local environments or personal balances. Verify all four views,
default results, a custom scenario and reset after deployment.

## Group and AI disclosure

Group DK: Leonardo Corrado; Luca De Berardinis; Milán Márk Andrik;
Madalena Marques Oliveira Morgado; Emanuele Parigi.

Codex/ChatGPT assisted with app design, implementation, notebook integration and
validation. Financial calculations come from the supplied final notebook. The
group remains responsible for understanding the code, justifying the strategy
and verifying the final results and AI disclosure before submission.
