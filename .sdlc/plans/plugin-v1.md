# Plan: plugin-v1 (Nivesh as a public Claude Code plugin)

Acceptance: `.sdlc/acceptance/plugin-v1.md`. Engine code is not changed.

## Research findings
- Repo root can be the plugin: marketplace `source: "./"`. GitHub installs copy it to a per-version cache.
- Root `.mcp.json` also loads for a plugin; a same-named `mcpServers` entry in `plugin.json` replaces it, so all
  8 registry servers must be declared there.
- Config defaults to `./config` and `data_dir` to `./data`, both relative to cwd: a plugin user needs absolute
  paths outside the plugin. `NIVESH_CONFIG_DIR` already exists; the Dockerfile already rewrites `data_dir` with sed.
- `.claude/commands` and `.claude/settings.json` are used by the headless runtime and pinned by tests: leave them.
- `review holdings` needs a thesis per holding; `score`, `flags`, `ta`, `xray` do not, so the first portfolio pass
  uses those.
- `secrets set` and `thesis onboard` are interactive: the user runs them in a terminal.

## Files
- create `.claude-plugin/plugin.json`: identity, version, the 8 MCP servers launched through the launcher.
- create `.claude-plugin/marketplace.json`: one plugin, source `./`.
- create `bin/nivesh`: POSIX sh launcher, the one home of "where config, data and venv live" (`NIVESH_HOME`,
  default `~/.nivesh`); first run copies `config/` there with an absolute `data_dir`; never overwrites.
- create `skills/{setup,stock,portfolio,status}/SKILL.md`.
- create `LICENSE` (MIT).
- modify `README.md`: plugin install and disclaimer.
- create `tests/agents/test_plugin.py`.

## Tasks
1. Tests first for manifest, launcher and skills; watch them fail.
2. Manifests and launcher; green.
3. Four skills; green (every `bin/nivesh` subcommand they name exists in the CLI).
4. LICENSE and README.

## Definition of done
- `make check` green.
- `claude plugin validate --strict .` passes.
- Install into a throwaway `CLAUDE_CONFIG_DIR`; `NIVESH_HOME` throwaway; MCP servers start; `init`, CSV import of the
  synthetic template, and `xray` work from a directory outside the repo.
- Live research verdict (metered model run) is reported as unverified unless the owner approves the spend.

## Tests
- `tests/agents/test_plugin.py`

## Plan review (independent reviewer): verdict REVISE, all applied
- Stock skill ingests data (`master build`, `market prices`, `market fundamentals`), runs the free engine checks
  first, and stops without a verdict when data is insufficient; asks before any metered run; `quick`, in background.
- Launcher: `uv run --frozen --no-dev`, venv under `NIVESH_HOME`, exports an absolute `NIVESH_CONFIG_DIR`,
  writes `nivesh.yaml` last so concurrent starts never read a partial copy. Setup runs it once, then MCP reconnect.
- First-run config drops the `example.invalid` feed and sets the IN benchmark to "NIFTY 50".
- Portfolio skill states its limits (cost-basis valuation, USD needs FRED, unclassified sectors) and never opens
  the raw broker export (it can carry account numbers).
- Replace local `/Users/...` paths in tracked `.sdlc` notes. Git history and vendor-looking fixtures: owner decides.
