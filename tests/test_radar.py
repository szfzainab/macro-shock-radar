from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from radar import load_signals, BusinessProfile, scan, render_markdown
from radar.alerts import _priority, cost_alerts, fx_alerts
from radar.profile import Notifications, CostExposure, Market
from radar.signals import state, cross_rate

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def signals():
    s, src = load_signals(live=False)
    assert src == "snapshot"
    return s


def _series(values, start="2010-01"):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), freq="MS"), dtype=float)


def test_state_math_and_no_lookahead():
    s = _series(np.r_[np.full(200, 100.0), 150.0])     # flat, then a 50% jump
    st = state(s, "x")
    assert st.chg_3m == pytest.approx(50.0)
    assert st.z_3m > 5 or st.z_3m == 0               # flat history -> sd 0 handled
    before = state(s, "x", as_of=s.index[-2])
    assert before.chg_3m == pytest.approx(0.0)        # future jump is invisible in the past


def test_priority_rules():
    n = Notifications()
    assert _priority(-2.5, 2.5, n, 0.10) == "CRITICAL"
    assert _priority(-2.5, 1.0, n, 0.10) == "HIGH"      # big but not unusual, not severe
    assert _priority(-6.0, 1.0, n, 0.10) == "CRITICAL"  # wipes out > half the profit
    assert _priority(+9.0, 5.0, n, 0.10) == "HIGH"      # windfalls are never CRITICAL
    assert _priority(-0.5, 0.2, n, 0.10) == "WATCH"
    assert _priority(-0.1, 0.2, n, 0.10) == "INFO"


def test_cost_impact_formula():
    sig = {"oil": _series(np.r_[np.full(200, 100.0), 120.0])}
    p = BusinessProfile("T", "", "USD", 0.1,
                        costs=[CostExposure("oil", "fuel", 0.25, pass_through=0.6)])
    a = cost_alerts(p, sig)[0]
    assert a.margin_impact_pp == pytest.approx(-20 * 0.25 * 0.4)   # -2.0 pp


def test_fx_cross_rate_and_sign():
    idx = pd.date_range("2010-01", periods=200, freq="MS")
    eur = pd.Series(np.r_[np.full(199, 0.9), 0.99], index=idx)        # EUR per US$ up 10%
    sig = {"fx_EUR": eur, "fx_USD": pd.Series(1.0, index=idx)}
    assert cross_rate(sig, "EUR", "USD").iloc[-1] == pytest.approx(0.99)
    p = BusinessProfile("T", "", "USD", 0.1,
                        markets=[Market("EU", "EUR", 0.5), Market("US", "USD", 0.5)])
    a = fx_alerts(p, sig)[0]
    assert a.margin_impact_pp == pytest.approx(-10 * 0.5)            # long EUR, EUR weakened


@pytest.mark.parametrize("f", sorted((ROOT / "profiles").glob("*.yaml")))
def test_profiles_load_and_scan(f, signals):
    p = BusinessProfile.from_yaml(f)
    alerts = scan(p, signals)
    md = render_markdown(p, alerts, "test", "snapshot")
    assert p.name in md
    ranks = [a.rank for a in alerts]
    assert ranks == sorted(ranks, reverse=True)


def test_backtest_2022_flags_fuel_crisis(signals):
    p = BusinessProfile.from_yaml(ROOT / "profiles" / "atlas_freight.yaml")
    top = scan(p, signals, as_of="2022-03-01")[0]
    assert top.priority == "CRITICAL" and top.signal == "oil_brent"


def test_bad_profile_rejected(tmp_path):
    f = tmp_path / "bad.yaml"
    f.write_text("name: X\nmarkets:\n  - {name: A, currency: USD, share_of_revenue: 0.5}\n")
    with pytest.raises(ValueError):
        BusinessProfile.from_yaml(f)
