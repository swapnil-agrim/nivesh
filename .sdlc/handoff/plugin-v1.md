# Handoff: plugin-v1 (reviewed, PR opened)

Branch `sdlc/plugin-v1`, cut from `main` at 34678ac. Pushed; PR open, not merged.
This file is in a public repo: keep personal data, keys and holdings out of it.

## The owner's aim
- A research assistant they can rely on for India first, then US: "should I buy Reliance now?", and
  "here is my portfolio (HDFC Securities or CSV), what should I keep or sell, and why?".
- Packaged as a Claude Code plugin like Sigma: free-text prompts route to skills, with a setup/config flow.
- Decided in brainstorm: public and free for anyone, this repo is the plugin, MIT license, verdicts shown
  with a not-advice disclaimer. Four skills in v1. Ideas, brief, watch and scorecard skills come later.
- Also asked for earlier and **not done**: a Claude Code cloud environment named `Nivesh-Fleet`.
- Market comparison done (nse-trading-skills, indian-stock-analyst, TradingAgents, broker MCPs, Anthropic
  finance plugins): none does it end to end; keep this engine and ledger.

## Read first
- Acceptance (AC-1..7): `.sdlc/acceptance/plugin-v1.md`; goal: `.sdlc/goals/plugin-v1.md`
- Plan and plan-review outcomes: `.sdlc/plans/plugin-v1.md`
- The change: `git diff main...sdlc/plugin-v1` (the `.sdlc/plans|research` edits only replace home paths)

## State
Built: `.claude-plugin/`, `bin/nivesh`, `skills/{setup,stock,portfolio,status}`, `LICENSE`, README section,
`tests/agents/test_plugin.py`. Engine code unchanged.

Verified:
- Full `make check`: 3998 passed, 1 skipped. That ran **before** the last wording and launcher edits.
- After those edits: `tests/agents tests/safety tests/test_deploy_files.py` 380 passed, ruff clean,
  `claude plugin validate --strict .` passed.
- Install from a clean copy into a throwaway `CLAUDE_CONFIG_DIR`: 8 MCP servers connected; `init`, template
  CSV import and `xray` worked; real Reliance and Nifty prices and `ta` worked; `score` without statements
  correctly said insufficient data.

Not verified: plain-text prompts routing to the right skill (the `claude` CLI login had expired); a
research verdict (needs statements and spends model budget); install from GitHub (needs `main`); the US path.

## Review: done (2026-12-23)
Independent review run; launcher, skill and path findings fixed; `make check` 4002 passed, 1 skipped;
`claude plugin validate --strict .` passed. Not fixed, because it needs engine code or data: NSE holidays end
at 2026; `research` ranks a lone stock against itself and records no ledger call.

## Remaining steps
1. Merge the PR when the owner asks.
2. After merge: test `/plugin marketplace add swapnil-agrim/nivesh` and `/plugin install nivesh@nivesh`,
   and check the three routing prompts.

## Open problems (AC-3 is not met)
- **No working India statements source.** Tapetide refused: its free access lasts 7 days after signup. The
  BSE fallback and the NSE corporate-actions feed return HTTP 301. Owner to confirm a Tapetide plan, or
  approve a free fallback (for example Yahoo fundamentals, labelled lower quality).
- HDFC CSV has no import preset (issue 137). `review holdings` needs a thesis per holding, heavy for a
  large portfolio.
- Before announcing: git history carries the owner's work email; `tests/fixtures/market/tapetide_*.json`
  may be captured vendor data (unchecked); issue 137 describes the owner's holdings; SEBI question open;
  license holder is written as "Nivesh contributors".

## Cautions
- The OS keychain is not isolated by `NIVESH_HOME`: a test fetch uses the owner's real keys and vendor quota.
- `.sdlc/work/132` (branch `sdlc/132`, a different goal) has **uncommitted work** on the owner's machine that
  is not pushed. Do not remove that worktree.
