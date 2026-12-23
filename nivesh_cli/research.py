"""`nivesh research TICKER [quick|deep]`: the full committee on one security, saved as a
checked research note (ST-10.3). Spends model budget under the same gate as `ideas`."""

import asyncio
import sqlite3
from contextlib import closing
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Annotated, Any

import typer

from nivesh_adapters import analysis_service as svc
from nivesh_adapters.analysis_data import benchmark_for
from nivesh_adapters.ideas_service import IdeaFacts, gather_facts, ledger_rows
from nivesh_adapters.report import save_report, to_json, to_markdown
from nivesh_adapters.report_check import finalize
from nivesh_adapters.research_service import ResearchFacts, gather_research, research_report
from nivesh_agents.committee import CommitteeInputs, prepare_inputs, run_committee
from nivesh_agents.prompts import load_prompt
from nivesh_agents.schemas import CommitteeVerdict
from nivesh_cli.common import Metered, metered_run, profile_of, settings_of, user_errors
from nivesh_cli.deliver import DeliverFlag, after_save
from nivesh_cli.engine import AsJson, Symbol, _as_of, reader
from nivesh_core.db.sqlite import open_sqlite
from nivesh_core.errors import NiveshError
from nivesh_core.ledger import record_calls
from nivesh_core.timeutil import utcnow

research_app = typer.Typer()
TIERS = ("quick", "deep")
# the score card's horizon name -> the verdict and ledger one
LEDGER_HORIZON = {"long_term": "long_term_1y_plus", "positional": "positional_1_6m"}


def _prepare(
    ctx: typer.Context, ticker: str, horizon: str
) -> tuple[CommitteeInputs, ResearchFacts, IdeaFacts]:
    settings, profile = settings_of(ctx), profile_of(ctx)
    with reader(ctx) as rd:  # closed again before any agent call
        day = _as_of(None)
        inputs = prepare_inputs(
            rd.duck, rd.sql, settings, profile, [ticker], day,
            starter_weight_pct=settings.agents.starter_weight_pct, horizon=horizon,
        )  # fmt: skip
        sid = inputs.securities[0].target.security_id
        facts = gather_research(rd.duck, rd.sql, settings, sid, day)
        at_call = gather_facts(rd.duck, rd.sql, settings, [sid], day)
        bench = benchmark_for(rd.sql, facts.security, settings.analysis)
    level, why = at_call.benchmark.get(sid, (None, "no benchmark read"))
    card = inputs.securities[0].card
    call_time: dict[str, Any] = {
        "horizon": LEDGER_HORIZON[horizon],
        "sector": facts.security.sector,
        "industry": facts.security.industry,
        "entry_rule": "next_session_close",  # applied by scoring from #165
        "close": at_call.last_close.get(sid),
        "close_date": at_call.closing_date.get(sid),
        "benchmark_symbol": bench.symbol,
        "benchmark_level": level,
        "benchmark_reason": why,
        "valuation": facts.valuation_result,  # multiples with inputs (EPS), implied growth
        "gaps": list(facts.gaps),
        # the simple rival the committee has to beat
        "score_card_only": None
        if card is None
        else {"band": card.band, "composite": card.composite},
        # beta and normal volatility can be rebuilt from stored bars up to close_date
        "next_results_date": None,
        "next_results_date_reason": "not read at call time",
    }
    return replace(inputs, horizon=LEDGER_HORIZON[horizon], call_time=call_time), facts, at_call


def _record(
    data_dir: str | Path, verdict: CommitteeVerdict, m: Metered, day: date, at_call: IdeaFacts
) -> None:
    """One ledger row per finished run, followed or not (the saved report stays either way)."""
    try:
        rows = ledger_rows(
            [verdict], run_id=m.run_id, run_dir=m.run_dir, facts=at_call, day=day, preset_of={},
            reported_ids=frozenset({verdict.security_id}),
        )  # fmt: skip
        with closing(open_sqlite(Path(data_dir) / "nivesh.sqlite")) as sql:
            record_calls(sql, rows)
    except (sqlite3.Error, ValueError, OSError) as e:
        raise NiveshError(f"the report is saved in {m.run_dir} but was not recorded ({e})") from e


@research_app.command("research")
def research_cmd(
    ctx: typer.Context,
    ticker: Symbol,
    tier: Annotated[str, typer.Argument(help="quick or deep (default: deep).")] = "deep",
    force: Annotated[bool, typer.Option("--force", help="Allow a deep run near the cap.")] = False,
    horizon: Annotated[
        str, typer.Option(help="long_term or positional (1-6 months).")
    ] = "long_term",
    as_json: AsJson = False,
    deliver: DeliverFlag = False,
) -> None:
    """Run the committee on one security and save the research note beside its trace."""
    if tier not in TIERS:
        raise typer.BadParameter(f"must be one of {', '.join(TIERS)}", param_hint="TIER")
    if horizon not in svc.HORIZONS:
        raise typer.BadParameter(
            f"must be one of {', '.join(svc.HORIZONS)}", param_hint="--horizon"
        )
    settings, profile = settings_of(ctx), profile_of(ctx)
    cfg = settings.agents
    with user_errors():
        inputs, facts, at_call = _prepare(ctx, ticker, horizon)
        with metered_run(settings, profile, "research", tier, force=force) as m:
            m.tracer.start("research", f"pm:v{load_prompt('pm', pins=cfg.prompt_pins).version}")
            result = asyncio.run(
                run_committee(
                    inputs,
                    tier=m.tier,
                    cfg=cfg,
                    settings=settings,
                    tracer=m.tracer,
                    run_dir=m.run_dir,
                    run_id=m.run_id,
                    prices=settings.prices,
                    usd_inr=settings.usd_inr,
                    env=m.env,
                )  # fmt: skip
            )
            if not result.results:
                raise NiveshError(f"the committee returned nothing for {ticker!r}")
            m.status = "ok"
            try:  # the check may lower the status to needs_review, never raise it
                note, shown = research_report(
                    result.results[0], facts, inputs.securities[0].card, utcnow(), m.run_id
                )
                note = finalize(
                    note, shown, m.run_dir, max_digits=settings.report.max_tolerance_digits,
                    metered=m,
                )  # fmt: skip
                save_report(m.run_dir, note, shown, m.tracer)
                after_save(settings, m, deliver)
            except Exception:
                m.status = "error"
                raise
        if not result.results[0].views:  # nobody answered: an outage, not a verdict
            raise NiveshError(f"no analyst answered, so nothing was recorded; see {m.run_dir}")
        _record(settings.data_dir, result.results[0].verdict, m, inputs.as_of, at_call)
    if note.banner:
        typer.echo(f"warning: {note.banner}; see {m.run_dir}/report.md", err=True)
    typer.echo(to_json(note) if as_json else to_markdown(note))
    typer.echo(f"saved: {m.run_dir}", err=True)
