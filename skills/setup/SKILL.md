---
name: setup
description: First-time setup and configuration of Nivesh. Use when the user installs Nivesh, asks to set up, configure or connect it, add a data source or API key, edit their risk profile, or when a Nivesh command fails because something is missing.
---
# Nivesh setup

In this file `nivesh` means `"${CLAUDE_PLUGIN_ROOT}/bin/nivesh"`. Config lives in `~/.nivesh/config/`,
data in `~/.nivesh/data/`.

**Never ask the user to paste a key, token or password into the chat, and never read one.** Secrets are
typed by the user into their own terminal.

1. Run `uv --version`. If it is missing, link https://docs.astral.sh/uv/ and stop; do not install it yourself.
2. Create the config and databases (the first run also installs Python packages and can take minutes):

       nivesh init
       nivesh master build

3. Ask what they need, then check each secret it uses:

       nivesh secrets check TAPETIDE_TOKEN

   | Secret | Needed for | Without it |
   |---|---|---|
   | `TAPETIDE_TOKEN` (tapetide.com/settings/tokens; free for 7 days after signup, then a paid plan) | India financial statements | the lower-quality Yahoo fallback; no verdict for banks, lenders or insurers |
   | `EDGAR_CONTACT` (their email, sent to the SEC) | US securities and filings | US is skipped |
   | `FRED_API_KEY` (free) | macro, and USD holdings in INR | those say unavailable |
   | `FMP_API_KEY` (free tier) | analyst estimates | unavailable |

   For a missing one, give them this line to run in their own terminal, with the name filled in:
   `"${CLAUDE_PLUGIN_ROOT}/bin/nivesh" secrets set NAME`
4. Profile: show `~/.nivesh/config/profile.yaml` (risk tolerance, allocation targets, position and sector
   limits, exclusions, monthly model-cost cap). Change only what they ask for.
5. Report a short ready / missing list. Say that mutual-fund holdings, news feeds and delivery channels
   are not configured by default (`~/.nivesh/config/nivesh.yaml`).
6. A config made before the Yahoo fallback needs this line under `fundamentals.providers` in
   `~/.nivesh/config/nivesh.yaml`: `- {name: yahoo, enabled: true, role: fallback}`.
7. If this was the first run, ask them to reconnect the `nivesh` MCP servers (`/mcp`) or restart.

NSE holidays ship for 2024-2026. If a command reports an unknown calendar year, add that year's
holidays from the NSE circular under `market.nse_holidays` in `nivesh.yaml`.
