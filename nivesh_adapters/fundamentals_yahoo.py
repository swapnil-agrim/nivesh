"""India statements from Yahoo Finance's unofficial timeseries (ADR-0017): the free, LOWER
QUALITY fallback, used only when no earlier provider produced statements. Annual figures only:
there is no EPS, shareholding or filing date, so every `filed_at` is an estimate. Anything that
cannot be trusted (not INR, a lender, no revenue) stores nothing, with the reason."""

import json
import math
import re
from collections.abc import Mapping
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any
from urllib.parse import quote

import httpx

from nivesh_adapters.base import Adapter
from nivesh_adapters.providers import (
    MAPPING_ERRORS,
    Capability,
    CollectContext,
    FundamentalsProvider,
    Ident,
    ProviderInfo,
    ProviderResult,
)
from nivesh_adapters.quality import DataQualityError
from nivesh_adapters.recorder import make_client
from nivesh_core.errors import MarketDataError, RateLimited, SourceUnavailable
from nivesh_core.timeutil import utcnow
from nivesh_engine.statements import StatementRow

SOURCE = "yahoo_est"  # `_est`: every filing date is a guess
URL = "https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{symbol}"
TIMEOUT_S = 30.0
ANNUAL_LAG = timedelta(days=60)  # ponytail: the usual filing deadline, approximate
MAX_CELL = 1e17  # absolute INR; still fits DECIMAL(28,4)
LENDER_RATIO = Decimal("0.3")  # interest expense over revenue
LENDER_NAME = re.compile(
    r"bank|financ|finserv|insurance|assurance|housing fin|fin homes|cards|capital|credit|leasing",
    re.I,
)
ITEMS = {  # Yahoo type (after "annual") -> stored item
    "OperatingRevenue": "revenue",
    "NetIncomeCommonStockholders": "net_income",
    "InterestExpense": "interest_expense",
    "ReconciledDepreciation": "depreciation_amortization",
    "TotalAssets": "total_assets",
    "StockholdersEquity": "total_equity",
    "TotalDebt": "total_debt",
    "OperatingCashFlow": "cfo",
    "CapitalExpenditure": "capex",
    "OrdinarySharesNumber": "shares_out",
}
NOTE = (
    "statements from Yahoo Finance: unofficial and lower quality than a paid source; annual "
    "figures only, filing dates estimated, profit is the parent's share, no EPS (so no P/E), "
    "shareholding and promoter pledge NOT checked"
)


class YahooFundamentals(Adapter):
    name = "fundamentals_yahoo"
    source = SOURCE

    def __init__(self, client: httpx.Client | None = None) -> None:
        self._client = client

    def _fetch(self, **params: Any) -> tuple[Any, datetime]:
        if self._client is None:
            self._client = make_client(self.name)
        query = {
            "type": ",".join(f"annual{t}" for t in ITEMS),
            "period1": "1420070400",
            "period2": str(int(utcnow().timestamp())),
        }
        try:
            resp = self._client.get(
                URL.format(symbol=quote(f"{params['symbol']}.NS", safe="")),
                params=query,
                headers={"User-Agent": "nivesh/0.1"},
                timeout=TIMEOUT_S,
            )
        except (MarketDataError, AssertionError):  # a test's network block must stay loud
            raise
        except Exception as e:  # noqa: BLE001 - a transport error is only its type name
            raise SourceUnavailable(f"Yahoo request failed ({type(e).__name__})") from None
        if resp.status_code == 429:
            raise RateLimited("Yahoo rate-limited the request; try again later")
        if resp.status_code != 200:
            raise SourceUnavailable(f"Yahoo returned HTTP {resp.status_code}")
        try:
            result = json.loads(resp.text)["timeseries"]["result"]
            doc = {
                kind: [
                    [c["asOfDate"], c["currencyCode"], c["reportedValue"]["raw"]]
                    for c in entry.get(kind, [])
                    if c
                ]
                for entry in result
                for kind in entry["meta"]["type"]
            }
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            raise SourceUnavailable("Yahoo returned an unexpected response shape") from None
        return doc, utcnow()

    def validate(self, data: Any) -> None:
        for cells in data.values():
            for _, _, value in cells:
                if not isinstance(value, int | float) or isinstance(value, bool):
                    raise DataQualityError("yahoo", "cell", str(value)[:40], "expected a number")
                # size first: isfinite() overflows on a huge int
                if abs(value) > MAX_CELL or not math.isfinite(value):
                    raise DataQualityError("yahoo", "cell", value, "out of range")


def map_statements(
    doc: Mapping[str, Any], name: str, today: date
) -> tuple[list[StatementRow], list[str], int]:
    """(rows, skipped reasons, clamped filing dates). Pure: no I/O."""
    cells: dict[str, dict[date, Decimal]] = {}
    for kind, item in ITEMS.items():
        for end_text, currency, value in doc.get(f"annual{kind}", []):
            if currency != "INR":
                return [], [f"Yahoo reports in {str(currency)[:8]}, not INR: nothing stored"], 0
            end = date.fromisoformat(end_text)
            if end <= today:
                cells.setdefault(item, {})[end] = Decimal(str(value))
    revenue, interest = cells.get("revenue", {}), cells.get("interest_expense", {})
    if not revenue:
        return [], ["Yahoo has no annual revenue: nothing stored"], 0
    if (
        LENDER_NAME.search(name)
        or max(revenue) not in interest  # cannot be judged for the newest year
        or any(revenue[end] <= 0 for end in revenue)
        or any(
            end in revenue and abs(v) / revenue[end] > LENDER_RATIO for end, v in interest.items()
        )
    ):
        return (
            [],
            [
                "looks like a lender, insurer or highly indebted company, where Yahoo figures are "
                "unreliable: nothing stored (a Tapetide plan covers these)"
            ],
            0,
        )
    skipped = [
        f"{item}: Yahoo has no annual values" for item in ITEMS.values() if item not in cells
    ]
    if "shares_out" in cells:  # older counts are restated for later splits and bonuses
        latest = max(cells["shares_out"])
        cells["shares_out"] = {latest: cells["shares_out"][latest]}
    rows: list[StatementRow] = []
    clamped = 0
    for item, by_end in cells.items():
        for end, value in sorted(by_end.items()):
            filed = min(end + ANNUAL_LAG, today)
            clamped += filed < end + ANNUAL_LAG
            rows.append(StatementRow(
                period_end=end, period_type="A", item=item,
                value=abs(value) if item == "capex" else value,
                currency="shares" if item == "shares_out" else "INR", filed_at=filed,
            ))  # fmt: skip
    return rows, skipped, clamped


class YahooProvider(FundamentalsProvider):
    """Free fallback keyed on the NSE symbol, statements only."""

    info = ProviderInfo(
        name="yahoo", label="Yahoo Finance", sources=(SOURCE,),
        capabilities=frozenset({Capability.statements}),
        keyed_on=Ident.nse_symbol, credential=None, metered=False,
        revenue_basis="Yahoo operating revenue (unofficial, lower quality)",
        profit_basis="profit attributable to common shareholders, as Yahoo reports it",
        filing_dates="estimated",
    )  # fmt: skip

    def collect(self, ctx: CollectContext) -> ProviderResult:
        sym = ctx.sec.symbol
        if ctx.sec.exchange != "NSE":  # `SYMBOL.NS` could be another company
            return ProviderResult(skipped=[f"{sym}: Yahoo is asked for NSE listings only"])
        ya = (self._make or YahooFundamentals)()
        params = {"resource": "annual", "symbol": sym}
        doc = ctx.get(ya, params, "fundamentals", f"{sym} yahoo", soft=True)
        res = ProviderResult()
        if doc is None:
            return res
        try:
            rows, res.skipped, res.clamped = map_statements(doc, ctx.sec.name or "", ctx.today)
        except MAPPING_ERRORS as e:
            ctx.failed.append(f"fundamentals {sym} statements: unusable Yahoo data ({e})"[:200])
            return res
        res.groups.append((SOURCE, rows))
        res.estimated = len(rows)
        if rows:
            res.notes.append(NOTE)
        return res
