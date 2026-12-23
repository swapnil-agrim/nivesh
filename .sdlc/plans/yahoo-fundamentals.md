# Plan: Yahoo as a free, lower-quality fallback for India statements (yahoo-fundamentals)

Goal: a user with no paid plan gets labelled India statements for non-lenders, enough for a verdict.
Branch `sdlc/yahoo-fundamentals`, stacked on `sdlc/plugin-v1` (PR 157). Owner chose this on 2026-12-23,
overriding the ADR-0015 rejection (terms forbid automated collection); record that in ADR-0017.

## Observed live (2026-12-23, RELIANCE HDFCBANK INFY TCS ITC, User-Agent nivesh/0.1)
`GET query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{SYM}.NS?type=...`
- Annual, 4 years: OperatingRevenue, NetIncomeCommonStockholders (parent's profit), InterestExpense,
  ReconciledDepreciation, TotalAssets, StockholdersEquity, TotalDebt, OperatingCashFlow,
  CapitalExpenditure (negative), OrdinarySharesNumber. Absolute currency units.
- Quarterly: patchy (gaps, no revenue). No EPS, TotalRevenue, shareholding or filing date.
- INFY is in USD. HDFCBANK profit matches no published figure; its interest expense is ~75% of revenue.

## Design
- `nivesh_adapters/fundamentals_yahoo.py`: `YahooFundamentals(Adapter)` (one GET, symbol URL-quoted,
  errors reduced to status or type name) and `YahooProvider` (source `yahoo_est`, statements only, keyed
  on the NSE symbol, unmetered, no credential, filing_dates `estimated`: period end +45/+60 days, never
  after today; periods ending after today skipped).
- Store nothing, with a reason, when: any value is not INR; no annual operating revenue; interest
  expense over 30% of revenue (lender: Yahoo's bank figures are wrong). Non-finite or huge values are
  rejected by `validate()`. A missing item is listed as skipped, never zero.
- Every run that stores rows adds a note: Yahoo, unofficial, lower quality, no EPS so no P/E.
- `providers.BUILTIN["yahoo"]`; default spec `{name: yahoo, role: fallback}` after `bse_xbrl`, in
  `fundamentals_config.py` and `config/nivesh.yaml`. So it runs only when no earlier provider gave
  statements.
- Docs: ADR-0017; README, setup and stock skills (say the source in the answer; lenders get no verdict
  without Tapetide).

## Tests first
- `tests/adapters/test_fundamentals_yahoo.py`: mapping and scaling, USD, lender, no revenue, future
  period, clamp, `M&M` URL, HTTP errors, huge value, ingest with no Tapetide token falls through to
  Yahoo, and Yahoo is not asked when Tapetide produced statements. Synthetic fixtures only.
- Contract suite: a Yahoo harness; the two shareholding assertions apply only to providers that declare
  shareholding.
- Update default-config expectations in existing tests; no existing test may reach the network.

## Done when
`make check` green; a live run in a throwaway `NIVESH_HOME` with no Tapetide token gives RELIANCE
statements and a `score` that is not `insufficient_data` (if it is, report that and do not claim AC-3).

## Not doing
Deriving EPS, bank support, Yahoo shareholding or estimates, engine changes.

## Plan review (independent): revise, all applied
- Request annual types only; capex as a positive number; shares_out for the latest year only (old counts are restated).
- Lender guard: over 30% in any year, or no interest expense at all, or a bank/finance/insurance name.
- Revenue basis follows the source whose revenue rows the security has (adapter layer), not the first provider.
- Adapter re-raises AssertionError so tests see network attempts; `_yahoo` seam in the CLI; cache name `fundamentals_yahoo`.
- Note says pledge is not checked and profit is the parent's; setup skill says how old configs add Yahoo.
