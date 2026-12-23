"""The free Yahoo fallback (ADR-0017). Synthetic data through a MockTransport."""

import dataclasses
from datetime import date
from decimal import Decimal
from typing import Any

import httpx
import pytest

from nivesh_adapters.providers import provider_class, revenue_basis_of
from nivesh_core.fundamentals_config import FundamentalsSettings
from tests import tapetide_fx as tx
from tests.adapters.test_provider_contract import World, collect, ingest, sources, world
from tests.provider_fx import HARNESSES
from tests.yahoo_fx import Yahoo, adapter

__all__ = ["world"]  # the fixture
CRORE = Decimal(10) ** 7
H = next(h for h in HARNESSES if h.name == "yahoo")


def rows(res: Any) -> dict[tuple[str, date], Decimal]:
    return {(r.item, r.period_end): r.value for _, rs in res.groups for r in rs}


def test_maps_annual_figures_with_estimated_dates(world: World) -> None:
    double = Yahoo()
    res = collect(world, H, double).res
    got = rows(res)
    fy = date(2026, 3, 31)
    assert got[("revenue", fy)] == 1300 * CRORE and got[("net_income", fy)] == 130 * CRORE
    assert got[("capex", fy)] == 65 * CRORE  # a positive outflow
    assert [k for k in got if k[0] == "shares_out"] == [("shares_out", fy)]  # latest year only
    assert [src for src, _ in res.groups] == ["yahoo_est"]
    filed = {r.period_end: r.filed_at for _, rs in res.groups for r in rs}
    assert filed[date(2025, 3, 31)] == date(2025, 5, 30)
    assert any("lower quality" in n and "pledge" in n for n in res.notes)
    assert all("quarterly" not in r.url.params["type"] for r in double.requests)


@pytest.mark.parametrize(
    ("double", "why"),
    [
        (Yahoo(currency="USD"), "not INR"),
        (Yahoo(annualInterestExpense=(10e7, 11e7, 400e7, 13e7)), "lender"),
        (Yahoo(drop="annualInterestExpense"), "lender"),
        (Yahoo(drop="annualOperatingRevenue"), "no annual revenue"),
        (Yahoo(annualInterestExpense=(10e7, 11e7, 12e7)), "lender"),  # none for the newest year
        (Yahoo(annualOperatingRevenue=(1000e7, 1100e7, 1200e7, 0)), "lender"),
    ],
)
def test_stores_nothing_it_cannot_trust(world: World, double: Yahoo, why: str) -> None:
    res = collect(world, H, double).res
    assert not res.statements and any(why in line for line in res.skipped)


@pytest.mark.parametrize(
    "name",
    [
        "Example Bank Limited",
        "Example Finserv",
        "Example Insurance",
        "SBI Cards and Payment",
        "Can Fin Homes",
        "Aditya Birla Capital",
    ],
)
def test_a_lender_or_insurer_by_name_is_refused(world: World, name: str) -> None:
    world.sec = dataclasses.replace(world.sec, name=name)
    res = collect(world, H, Yahoo()).res
    assert not res.statements and any("lender" in line for line in res.skipped)


def test_an_ampersand_symbol_stays_in_the_path(world: World) -> None:
    world.sec = dataclasses.replace(world.sec, symbol="M&M")
    double = Yahoo()
    collect(world, H, double)
    assert double.requests[0].url.raw_path.split(b"?")[0].endswith(b"/M%26M.NS")


@pytest.mark.parametrize(
    "reply",
    [httpx.Response(429), httpx.Response(404), httpx.Response(200, text="{not json")],
)
def test_a_bad_reply_is_a_reason(world: World, reply: httpx.Response) -> None:
    out = collect(world, H, lambda req: reply)
    assert out.failed and not (out.result and out.result.statements)


def test_an_absurd_value_is_refused(world: World) -> None:
    out = collect(world, H, Yahoo(annualTotalAssets=(1e30,)))
    assert out.failed and not (out.result and out.result.statements)


def test_it_serves_only_when_tapetide_has_nothing(world: World) -> None:
    double = Yahoo()
    srv = tx.Tapetide()
    world.mp.setenv("TAPETIDE_TOKEN", tx.token())
    make = {"yahoo": lambda: adapter(double)}
    rep = ingest(world, world.settings, tapetide=lambda: tx.adapter(srv), adapters=make)
    assert double.requests == [] and "yahoo_est" not in sources(world) and rep.rows > 0


def test_without_a_token_the_ingest_falls_through_to_yahoo(world: World) -> None:
    make = {"yahoo": lambda: adapter(Yahoo())}
    empty = next(h for h in HARNESSES if h.name == "bse_xbrl")
    bse = empty.serve()
    bse.filings, bse.share = [], []
    from tests.adapters.test_fundamentals_ingest import india

    rep = ingest(world, world.settings, india=india(bse), adapters=make)
    assert sources(world) == ["yahoo_est"] and rep.estimated_rows == rep.rows > 0


def test_the_revenue_basis_follows_the_source_of_the_rows() -> None:
    cfg = FundamentalsSettings()
    yahoo = provider_class("yahoo").info.revenue_basis
    assert revenue_basis_of(cfg, "IN", {"yahoo_est"}) == yahoo
    both = revenue_basis_of(cfg, "IN", {"yahoo_est", "tapetide"})
    assert both == provider_class("tapetide").info.revenue_basis


def test_a_bse_only_listing_is_not_fetched_as_nse(world: World) -> None:
    world.sec = dataclasses.replace(world.sec, exchange="BSE")
    double = Yahoo()
    res = collect(world, H, double).res
    assert double.requests == [] and not res.statements and any("NSE" in x for x in res.skipped)


def test_a_huge_integer_is_a_reason_not_a_crash(world: World) -> None:
    out = collect(world, H, Yahoo(annualTotalAssets=(10**400,)))
    assert out.error is None and out.failed
