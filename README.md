# Horizon — Portfolio Lab

NOVA SBE · 2270 Financial Modeling · Group DK

App: https://horizon-portfolio-lab-dk.streamlit.app/

Source: https://github.com/DeBerardinisLuca/horizon-portfolio-lab-dk

A Streamlit interface around the group's supplied four-ETF notebook. The interface
uses the reviewed Patrimonio patterns: compact metrics, expandable date controls,
clear input/result separation, baseline reset, and bottom navigation on narrow
screens. NOVA SBE's ocean blue and dawn red replace Patrimonio's colours.

## Run

Requires Python 3.11 or newer and internet access.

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

## Content boundaries and remaining group work

This build displays only the existing notebook's CAGR, monthly-based volatility,
maximum drawdown, final wealth, turnover, rebalances, trading costs and weight
drift. CAGR is labelled correctly rather than presented as arithmetic average
return. No PAC simulation, rolling alpha/beta, forecasts, extra investments,
personal tax calculator or invented performance statistics are added.

The supplied notebook is Part C, not a finished submission: it does not yet
retrieve the EUR risk-free series or compute the required annualized arithmetic
mean, Sharpe ratio, alpha, beta and information ratio. Person D's final section
must be integrated into the canonical notebook before those appear in the app.
The prospectus must be updated to exactly the same definitions and final run.
The `summary` function's calendar-month volatility includes the initial purchase
month, whereas the monthly output series folds the initial cost into the first
full month. This original convention is preserved for current app/report parity;
the group should choose one convention for its final performance section.

The app avoids reproducing several overstrong draft claims: EUR quotation alone
does not imply currency hedging; poor historical satellite performance does not
prove absence of selection bias; retrospective data cleaning is distinct from
information used by the allocation rule. Align the final prospectus wording.

Client ETF names, ISINs and fees are transcribed from the supplied prospectus.
They are not represented as a fresh independent fund-data verification.

`Horizon_Companion.ipynb` remains self-contained for Colab and retrieves data via
the API. `source_notebook.ipynb` must stay beside `engine.py` in the repository.
No separate market data files are required or bundled.

## Checks

```bash
python -m unittest discover -s tests -v
python -m compileall -q app.py engine.py content.py
```

Offline tests use a deterministic synthetic market path **only in tests**. They
verify agreement with the original notebook across every supported frequency
and several cost levels, retained initial costs, exact chart normalization,
monthly compounding, calendar dates, past-return independence from future prices,
and invalid inputs. Synthetic prices are never served to the app.

## Deploy to Streamlit Community Cloud

1. Create a GitHub repository and upload this directory's contents, preserving
   `.streamlit/config.toml` and `tests/`. Do not upload `.venv`, credentials or
   personal Patrimonio data.
2. In Streamlit Community Cloud, select that repository and `app.py`.
3. Use Python 3.11 or 3.12. Dependencies install from `requirements.txt`.
4. Open all four views; change weights/frequency/costs; verify reset and errors;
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
