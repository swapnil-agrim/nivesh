# ADR-0017: Yahoo Finance as a free, lower-quality fallback for India statements

Status: accepted (2026-12-23, owner's decision). Overrides the rejection of Yahoo in ADR-0015;
extends ADR-0016.

## Context
Tapetide's free access lasts seven days and the BSE fallback does not answer, so a user without a
paid plan had no India statements and no verdict. ADR-0015 rejected Yahoo: its terms forbid
automated collection, there is no filing date, and several figures disagreed with filings. The
owner chose it anyway, as a fallback only, with Tapetide staying primary.

## Decision
- Provider `yahoo`, role `fallback`, after `bse_xbrl`: asked only when no earlier provider produced
  statements. Source `yahoo_est`, so every paid or filed row outranks it.
- Annual figures only: revenue, parent's profit, interest, depreciation, assets, equity, debt,
  operating cash flow, capex, and the latest share count (Yahoo restates old counts).
- Nothing is stored when a value is not INR (INFY reports in USD), there is no revenue, or the
  company looks like a lender or insurer (name, no interest line, or interest over 30% of revenue).
- Filing dates are estimated as period end plus 60 days.

## Consequences
- No EPS, so no P/E; no shareholding, so promoter pledge is not checked; no quarterly figures.
- The terms risk is the user's and is stated in the README. Disable it with `enabled: false`.
- Rows left from Yahoo can fill a figure Tapetide lacks, on a slightly different basis (debt
  includes leases; revenue is defined differently). Revenue is labelled by the best source that has it.
- `fa` labels Yahoo's parent profit as consolidated, because the engine's labels assume Tapetide's. For the
  same reason `cfo_to_pat` divides consolidated cash flow by the parent's profit, which can flatter
  a group with a large minority.
