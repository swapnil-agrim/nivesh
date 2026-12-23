---
name: portfolio
description: Import and analyse the user's holdings and say what to keep, trim or sell and why. Use when the user shares or mentions a holdings CSV, broker export, CAS statement or demat account, or asks "how does my portfolio look?", "what should I sell?", about allocation, concentration, risk or rebalancing.
---
# Nivesh: portfolio

In this file `nivesh` means `"${CLAUDE_PLUGIN_ROOT}/bin/nivesh"`. If it has never been set up, use the
`setup` skill first.

**Do not open the user's broker export or statement.** It can carry account numbers and names. Pass its
path to the importer, which keeps only what it needs.

## 1. Import
Run `nivesh master build` first, so ISINs resolve. Zerodha, Groww and Upstox exports have presets:

    nivesh master build
    nivesh import-csv 'PATH' --preset zerodha --label main

Keep the single quotes around paths and symbols.

US: add `--market us` (presets `alpaca`, `robinhood`). Any other broker, HDFC Securities included, has no
preset yet: ask the user to copy their rows into the layout of
`${CLAUDE_PLUGIN_ROOT}/templates/holdings.csv` (US: `holdings_us.csv`), then import without `--preset`. CAS PDFs go in
`~/.nivesh/data/inbox/` and use `nivesh ingest` (needs `CAS_PASSWORD` and `FOLIO_SALT` secrets).

## 2. Data

    nivesh xray --json
    nivesh quota status

`xray` lists each holding by `ref`. Name it to other commands as its ISIN, `'NSE:SYMBOL'` or `'US:SYMBOL'`
(a `SYMBOL:NSE` ref is rejected as written). For each one fetch prices (two years), then fundamentals. The
first price fetch can take several minutes: run it in the background. NSE holidays ship only up to 2027;
never write holiday dates from memory.

    nivesh market prices 'NSE:SYMBOL' --start YYYY-MM-DD --end YYYY-MM-DD
    nivesh market fundamentals 'NSE:SYMBOL'

If a fetch says the statements are from Yahoo Finance, say so for that holding: lower quality, annual
only, promoter pledge not checked.

Fundamentals cost 6 Tapetide calls per company. If more than 10 companies need them, say the total and
ask first.

## 3. Free analysis

    nivesh xray
    nivesh risk
    nivesh score
    nivesh ta 'NSE:SYMBOL'
    nivesh flags 'NSE:SYMBOL'

Run `score` once, with no symbol: named one at a time, every company scores about 50 / hold. It ranks the
stocks stored here against each other, not against the market; say so, and with fewer than two stocks
report no score.

Report allocation, concentration and limit breaches, then one row per holding: score and band, red
flags, trend, and what is unavailable. These bands are the engine's; do not turn them into your own
sell calls.

State the limits that apply: CSV holdings are always valued at average cost, even after prices are fetched,
so weights, limit breaches and risk weights are cost weights, not market weights; US holdings need `FRED_API_KEY` and `nivesh market macro` to show in INR; sectors may
read unclassified; an unavailable figure is not zero.

## 4. Keep / trim / sell with reasons (spends model budget)
This reviews each holding against a written thesis. Offer it; do not start it unasked. Drafting the theses
and the review both cost money or plan usage: say so before giving the line below. The user accepts
each thesis themselves, so give them this line for their own terminal (add `--only 'NSE:SYMBOL'` to start with
the largest holdings):
`"${CLAUDE_PLUGIN_ROOT}/bin/nivesh" thesis onboard`
Then, after they agree to the cost:

    nivesh review holdings

Report HOLD, ADD, TRIM, EXIT or REVIEW exactly as printed, with its reasons. `nivesh review tax 'SYMBOL'`
estimates tax only for US lots and mutual funds, not Indian shares.

End with: *This is research from your own data, not investment advice. Verify before acting.*
Nivesh is read-only and places no orders.
