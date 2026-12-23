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
Zerodha, Groww and Upstox exports have presets:

    nivesh import-csv PATH --preset zerodha --label main

US: add `--market us` (presets `alpaca`, `robinhood`). Any other broker, HDFC Securities included, has no
preset yet: ask the user to copy their rows into the layout of
`${CLAUDE_PLUGIN_ROOT}/templates/holdings.csv`, then import without `--preset`. CAS PDFs go in
`~/.nivesh/data/inbox/` and use `nivesh ingest` (needs `CAS_PASSWORD` and `FOLIO_SALT` secrets).

## 2. Data

    nivesh master build
    nivesh xray --json
    nivesh quota status

For each held symbol fetch prices (two years), then fundamentals:

    nivesh market prices SYMBOL --start YYYY-MM-DD --end YYYY-MM-DD
    nivesh market fundamentals SYMBOL

Fundamentals cost 6 Tapetide calls per company. If more than 10 companies need them, say the total and
ask first.

## 3. Free analysis

    nivesh xray
    nivesh risk
    nivesh score SYMBOL
    nivesh flags SYMBOL

Report allocation, concentration and limit breaches, then one row per holding: score and band, red
flags, trend, and what is unavailable. These bands are the engine's; do not turn them into your own
sell calls.

State the limits that apply: holdings without stored prices are valued at average cost, so weights are
not market weights; US holdings need `FRED_API_KEY` and `nivesh market macro` to show in INR; sectors may
read unclassified; an unavailable figure is not zero.

## 4. Keep / trim / sell with reasons (spends model budget)
This reviews each holding against a written thesis. Offer it; do not start it unasked. The user accepts
each thesis themselves, so give them this line for their own terminal (add `--only SYMBOL` to start with
the largest holdings):
`"${CLAUDE_PLUGIN_ROOT}/bin/nivesh" thesis onboard`
Then, after they agree to the cost:

    nivesh review holdings

Report HOLD, ADD, TRIM, EXIT or REVIEW exactly as printed, with its reasons. `nivesh review tax SYMBOL`
shows the tax estimate before any sale.

End with: *This is research from your own data, not investment advice. Verify before acting.*
Nivesh is read-only and places no orders.
