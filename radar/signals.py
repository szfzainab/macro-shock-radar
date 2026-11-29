"""Turn raw series into signal states: how big and how unusual is the latest move?"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class SignalState:
    name: str
    as_of: pd.Timestamp
    level: float
    chg_1m: float       # simple % change
    chg_3m: float
    chg_12m: float
    z_3m: float         # how unusual the 3-month move is vs the trailing 10 years
    pct_10y: float      # where today's level sits in its 10-year range (0-100)

    @property
    def unusual(self) -> bool:
        return abs(self.z_3m) >= 2


def log_change(s: pd.Series, months: int) -> pd.Series:
    return 100 * (np.log(s) - np.log(s.shift(months)))


def pct_change(s: pd.Series, months: int) -> float:
    return float(100 * (s.iloc[-1] / s.iloc[-1 - months] - 1))


def state(series: pd.Series, name: str, as_of: pd.Timestamp | None = None,
          window_years: int = 10) -> SignalState:
    """Compute the state of one signal using ONLY data available at `as_of` (no look-ahead)."""
    s = series.dropna().sort_index()
    if as_of is not None:
        s = s[s.index <= as_of]
    if len(s) < 24:
        raise ValueError(f"not enough history for {name}")
    c3 = log_change(s, 3)          # z-scores use log changes (symmetric, better behaved)
    hist = c3.iloc[-(12 * window_years) - 1:-1].dropna()   # exclude the current reading
    sd = hist.std()
    z = float((c3.iloc[-1] - hist.mean()) / sd) if sd > 0 else 0.0
    lvl = s.iloc[-(12 * window_years):]
    return SignalState(
        name=name, as_of=s.index[-1], level=float(s.iloc[-1]),
        chg_1m=pct_change(s, 1), chg_3m=pct_change(s, 3),
        chg_12m=pct_change(s, 12), z_3m=z,
        pct_10y=float((lvl < s.iloc[-1]).mean() * 100),
    )


def cross_rate(signals: dict[str, pd.Series], ccy: str, home: str) -> pd.Series:
    """Units of `ccy` per 1 unit of `home` currency (feed quotes everything per US$)."""
    c, h = signals[f"fx_{ccy}"], signals[f"fx_{home}"]
    both = pd.concat([c, h], axis=1, join="inner").dropna()
    return both.iloc[:, 0] / both.iloc[:, 1]
