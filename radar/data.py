"""Signal ingestion: fetch live public series, fall back to the committed snapshot.

Every signal is returned as a monthly pandas Series indexed by month-start Timestamps.
"""
from __future__ import annotations

from pathlib import Path
import io
import urllib.request

import pandas as pd

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "snapshot"
BASE = "https://raw.githubusercontent.com/datasets"

FEEDS = {
    "oil_wti":   (f"{BASE}/oil-prices/main/data/wti-monthly.csv",   "Date",  "Price"),
    "oil_brent": (f"{BASE}/oil-prices/main/data/brent-monthly.csv", "Date",  "Price"),
    "natgas":    (f"{BASE}/natural-gas/main/data/monthly.csv",      "Month", "Price"),
    "gold":      (f"{BASE}/gold-prices/main/data/monthly.csv",      "Date",  "Price"),
    "us_cpi":    (f"{BASE}/cpi-us/main/data/cpiai.csv",             "Date",  "Index"),
}
FX_FEED = f"{BASE}/exchange-rates/main/data/monthly.csv"

# Human-readable metadata used in alerts and the dashboard.
SIGNAL_INFO = {
    "oil_wti":   ("WTI crude oil", "US$/bbl"),
    "oil_brent": ("Brent crude oil", "US$/bbl"),
    "natgas":    ("Henry Hub natural gas", "US$/MMBtu"),
    "gold":      ("Gold", "US$/oz"),
    "us_cpi":    ("US consumer prices", "index"),
}

# ISO code -> name used in the FX feed (rates are quoted as local currency per US$).
CURRENCIES = {
    "EUR": "Euro", "GBP": "United Kingdom", "JPY": "Japan", "CNY": "China", "INR": "India",
    "BRL": "Brazil", "MXN": "Mexico", "CAD": "Canada", "AUD": "Australia", "CHF": "Switzerland",
    "KRW": "South Korea", "SGD": "Singapore", "ZAR": "South Africa", "SEK": "Sweden",
    "NOK": "Norway", "DKK": "Denmark", "HKD": "Hong Kong", "MYR": "Malaysia", "THB": "Thailand",
    "TWD": "Taiwan", "NZD": "New Zealand", "LKR": "Sri Lanka",
}


def _get(url: str, timeout: int = 15) -> str | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.read().decode()
    except Exception:
        return None


def _monthly(df: pd.DataFrame, date_col: str, val_col: str) -> pd.Series:
    s = df[[date_col, val_col]].dropna()
    idx = pd.to_datetime(s[date_col].astype(str).str[:7], format="%Y-%m")
    return pd.Series(s[val_col].astype(float).to_numpy(), index=idx).groupby(level=0).mean().sort_index()


def load_signals(live: bool = True) -> tuple[dict[str, pd.Series], str]:
    """Return ({signal_name: monthly series}, source) where source is 'live' or 'snapshot'."""
    raw, source = {}, "live"
    for name, (url, _, _) in FEEDS.items():
        text = _get(url) if live else None
        if text is None:
            source = "snapshot"
            text = (SNAPSHOT / f"{name}.csv").read_text()
        raw[name] = text
    fx_text = _get(FX_FEED) if live else None
    if fx_text is None:
        source = "snapshot"
        fx_text = (SNAPSHOT / "fx.csv").read_text()

    signals = {}
    for name, (_, dcol, vcol) in FEEDS.items():
        signals[name] = _monthly(pd.read_csv(io.StringIO(raw[name])), dcol, vcol)
    fx = pd.read_csv(io.StringIO(fx_text))
    for iso, country in CURRENCIES.items():
        sub = fx[fx.Country == country]
        if len(sub):
            signals[f"fx_{iso}"] = _monthly(sub, "Date", "Exchange rate")
    signals["fx_USD"] = pd.Series(1.0, index=signals["oil_wti"].index)
    return signals, source


def describe(name: str) -> tuple[str, str]:
    if name.startswith("fx_"):
        return f"{name[3:]} per US$", "rate"
    return SIGNAL_INFO.get(name, (name, ""))
