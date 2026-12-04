# Horizon — Portfolio Lab

NOVA SBE · 2270 Financial Modeling · Group DK

App: https://horizon-portfolio-lab-dk.streamlit.app/

Source: https://github.com/DeBerardinisLuca/horizon-portfolio-lab-dk

An investor-facing Streamlit dashboard around the group's supplied four-ETF strategy. The interface
uses the reviewed Patrimonio patterns: compact metrics, expandable date controls,
clear input/result separation, baseline reset, and bottom navigation on narrow
screens. NOVA SBE's ocean blue and dawn red replace Patrimonio's colours.

## Run

Requires Python 3.12 and internet access.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
streamlit run app.py
```

On Windows, activate with `.venv\Scripts\activate` instead.

## What is shared with the notebook

`source_notebook.ipynb` is the supplied notebook with saved outputs removed.
`engine.py` reads its original parameter cell and extracts its original function
definitions with Python's AST. Market data preparation runs the notebook's data
cells unchanged. The app calls the original `run_backtest`, `benchmark_returns`
and `summary` functions. It does not duplicate those calculations in JavaScript.

Baseline: 60% MSCI World, 15% Emerging Markets, 15% Europe, 10% World Small Cap;
annual rebalancing; 10 basis points per value traded; MSCI ACWI benchmark;
base date 30 April 2008, returns through 30 November 2026. Yahoo's exclusive API
end is 1 December 2026. All defaults are loaded from the notebook.

The initial trading cost is retained in absolute wealth and reported measures.
The cumulative chart is normalized to 1 after the initial purchase. The included
`Horizon_Companion.ipynb` makes that same display correction to the original plot;
the net return and wealth calculations remain unchanged.

The date selectors change only the displayed chart window. They do not silently
change the simulation sample or its full-sample statistics. Weights, frequency
and transaction costs recalculate the strategy and benchmark as appropriate.

The API response is cached for up to 24 hours within the running Streamlit app.
The app's run record includes the retrieval time and a SHA-256 fingerprint of
the prepared price frame. Yahoo can revise historical data; the final report,
notebook and app must be checked against the same final retrieval before hand-in.

## Investor workflow

- **Portfolio:** enter the current EUR market values of the four client ETFs,
  optional acquisition cost basis and a monthly contribution. The dashboard
  displays actual entered balances; it never invents an account or converts the
  strategy backtest into personal account history.
- **Invest:** buy-only allocation of a chosen contribution, net of explicitly
  entered purchase fees, towards the chosen target weights. The planner minimizes
  squared euro target gaps, rounds purchases to cents, and does not place orders.
  It also calculates the minimum additional capital needed to restore targets
  without sales at unchanged market values.
- **Performance:** original lump-sum comparison, drawdowns, calendar-year returns,
  allocation drift, and a separate PAC comparison with equal benchmark cash flows.
  PAC contributions arrive at month-end after the day's return; initial and
  scheduled rebalance costs use the existing rule. Monthly purchases have zero
  broker fees and assume fractional units. No tax modeling.
- **Holdings:** client ETF metadata, current targets, fund fees and account backup.

Account balances and snapshots stay in the individual Streamlit session, outside
shared caches. A JSON download/validated restore preserves them between sessions.
There is no broker connection, user database, persistent login or trade execution.
Daily snapshots are account values including cash flows, not calculated returns.

The original lump-sum calculations are unchanged. Investor planner/PAC/analytics
functions are appended to both notebooks, and the engine extracts those exact
functions. The companion now plots cumulative performance, weight drift,
drawdowns, calendar-year returns, PAC account values and rolling 60-month
alpha/beta. API failures never trigger synthetic app data.

### EUR rate coverage and final reporting

Optional EUR risk-adjusted analysis loads OECD/FRED series IR3TIB01EZM156N via
its CSV API. Annual percent is divided by 100 and 12. This is a 3-month interbank
proxy, with credit risk, rather than a perfectly riskless investment. Missing
rates are never extrapolated. All months inside the selected covered window
must be present. Rolling alpha/beta require 60 consecutive months.

If rate coverage ends before the portfolio sample, risk measures and rolling
charts are explicitly labelled with the shorter covered window. They must not
be reported as full-sample Sharpe/alpha/beta/IR. The full-sample arithmetic mean
return (monthly mean ×12) is now separate from CAGR. Sharpe uses excess returns;
alpha is annualized ×12, beta is not; information ratio uses active returns and
is annualized ×√12. Match the final report's chosen window and definitions.

The original `summary` monthly-volatility convention includes the initial purchase
month, whereas the monthly output folds that cost into the first full month.
Original summaries are preserved for baseline report parity; the additional
risk measures use the explicit monthly output. The group should settle this
convention for the final report. A fresh Colab end-to-end run and final report
reconciliation remain required before submission.

Client ETF names, ISINs and fees are transcribed from the supplied prospectus,
not represented as a fresh independent fund-data verification. No extra ETF,
speculative sleeve, live forecast or personal tax calculator is introduced.

## Checks

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py engine.py content.py
```

Offline tests use a deterministic synthetic market path **only in tests**. They
verify agreement with the original notebook across every supported frequency
and several cost levels, retained initial costs, exact chart normalization,
monthly compounding, calendar dates, past-return independence from future prices,
and invalid inputs. Investor tests also check exact buy-only corrections, cents
and fee conservation, zero targets, PAC cash-flow timing, PAC/lump-sum parity,
known excess-return alpha/beta, missing-rate rejection and backup validation.
Synthetic prices are never served to the app.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository and upload this directory's contents, preserving
   `.streamlit/config.toml` and `tests/`. Do not upload `.venv`, credentials or
   personal Patrimonio data.
2. In Streamlit Community Cloud, select that repository and `app.py`.
3. Use Python 3.12. Dependencies install from `requirements.txt`.
4. Open all four views; test balance entry and contribution planning; change
   weights/frequency/costs; verify reset and errors;
   compare the baseline against a fresh run of `Horizon_Companion.ipynb`.
5. Add the accessible Streamlit app URL and GitHub source URL to the final
   prospectus and notebook. Neither URL is fabricated in this source package.

## Group and AI disclosure

Group DK: Leonardo Corrado; Luca De Berardinis; Milán Márk Andrik;
Madalena Marques Oliveira Morgado; Emanuele Parigi.

Codex assisted with interface design, code adaptation and offline checks.
The backtest logic comes from the group's supplied notebook. The group must
understand and verify the code and include this use in its final AI disclosure.

## Visual references

- NOVA SBE official brand book:
  https://www.novasbe.unl.pt/Portals/0/Files/Newsroom/Documentos/Nova%20SBE%20BrandBook%20Logo.pdf
- Streamlit documentation: https://docs.streamlit.io/
- Patrimonio was inspected as a UX reference only. No account data, balances,
  holdings, source credentials or authentication tokens are included.

## December comparison update

Performance shows original strategy, customized strategy and MSCI ACWI together.
The original strategy uses the notebook defaults. Edits affect only the customized
strategy. MSCI ACWI retains the original entry cost even when custom trading costs
change, including the PAC comparison. Full-sample and rate-covered windows are
labelled separately. Every risk comparison uses identical consecutive months
across all three strategies. The required risk metrics load automatically and
are visible on the Performance page; missing rates are not estimated.

The prepared-price cache is keyed by the SHA-256 of the canonical notebook.
Uploading a changed notebook invalidates that cache; users can also explicitly
refresh market data. Run records contain the notebook hash, prepared-data hash,
original/custom assumptions, fixed benchmark cost and sample dates.

Attachment review completed with the readable reattachment
`core_satellite_backtest (2) (1).ipynb`. It adds a holdings table and regional
exposure figure. Every pre-existing configuration, data-preparation, backtest,
check, return-output and summary cell is identical to the earlier source. The
new notebook is now canonical, with app extension cells appended separately.
Cell roles replace fragile positional offsets. Fund names, ISINs, fees and
regional assumptions are read directly from the notebook.

Regional exposure is an estimate based on the notebook's dated index snapshots,
not live account-level country holdings. It gives 50.047% US at the original
target weights; the older Word prose's approximate 48% uses different rounded
inputs and should be aligned. All risk measures still come from the explicitly
marked shared extension because the received Part C notebook does not include
a final Person D risk-analysis section.

## November investor example and interface cleanup

Fresh sessions start with an explicitly illustrative EUR 100 investment requested
on 1 November 2026, entered at the first available trading close on 2 November.
The original target weights, initial transaction cost and original backtest
function value it through the last available sample date, 30 November. No extra
contributions are added to this example. Market values use strategy proxies;
client fund names and ISINs describe the intended sleeves, not live client-fund
quotes or broker positions. Per-fund investment amounts, current values and
daily example history appear on Portfolio. Targets can change prospectively
without retroactively rewriting the example's actual entry allocation.

Manual account updates replace the example and start a separate personal balance
history. Existing saved manual balances are never overwritten. Validated backups
retain illustrative metadata so a restored example stays labelled correctly.

ISINs appear in investment cards, balance entry, contribution suggestions and
purchase-plan CSVs. The repeated information section appears only in Holdings.
The requested AI paragraph and risk footer were removed from the app interface;
the notebook and this repository retain the project's AI-use disclosure.
