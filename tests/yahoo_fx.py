"""A synthetic Yahoo fundamentals-timeseries double (made-up figures, no network)."""

from typing import Any

import httpx

from nivesh_adapters.fundamentals_yahoo import YahooFundamentals

ENDS = ("2023-03-31", "2024-03-31", "2025-03-31", "2026-03-31")
FIGURES = {  # type -> one value per year end, absolute INR
    "annualOperatingRevenue": (1000e7, 1100e7, 1200e7, 1300e7),
    "annualNetIncomeCommonStockholders": (100e7, 110e7, 120e7, 130e7),
    "annualInterestExpense": (10e7, 11e7, 12e7, 13e7),
    "annualTotalAssets": (2000e7, 2100e7, 2200e7, 2300e7),
    "annualStockholdersEquity": (900e7, 950e7, 1000e7, 1050e7),
    "annualTotalDebt": (300e7, 300e7, 300e7, 300e7),
    "annualOperatingCashFlow": (150e7, 160e7, 170e7, 180e7),
    "annualCapitalExpenditure": (-50e7, -55e7, -60e7, -65e7),
    "annualOrdinarySharesNumber": (5e7, 1e8, 1e8, 1e8),
}


class Yahoo:
    """MockTransport handler; records every request."""

    def __init__(self, drop: str = "", currency: str = "INR", **figures: Any) -> None:
        self.data = {**FIGURES, **figures}
        self.data.pop(drop, None)
        self.currency = currency
        self.requests: list[httpx.Request] = []

    def __call__(self, req: httpx.Request) -> httpx.Response:
        self.requests.append(req)
        result = []
        for kind in req.url.params["type"].split(","):
            cells = [
                {"asOfDate": end, "currencyCode": self.currency, "reportedValue": {"raw": v}}
                for end, v in zip(ENDS, self.data.get(kind, ()), strict=False)
            ]
            result.append({"meta": {"type": [kind]}, **({kind: cells} if cells else {})})
        return httpx.Response(200, json={"timeseries": {"result": result, "error": None}})


def adapter(double: Any) -> YahooFundamentals:
    return YahooFundamentals(httpx.Client(transport=httpx.MockTransport(double)))
