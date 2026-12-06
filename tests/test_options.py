import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import options as o  # noqa: E402

M = o.CFG["market"]
COST0 = {"option_half_spread_pct": 0.0, "option_min_half_spread": 0.0, "stock_half_spread": 0.0}


def test_put_call_parity():
    for S, K, T, r, q, v in [(100, 100, 0.5, 0.04, 0.0, 0.25), (80, 110, 1.2, 0.02, 0.03, 0.4), (130, 90, 0.05, 0.06, 0.01, 0.15)]:
        c = o.bs("call", S, K, T, r, q, v)["price"]
        p = o.bs("put", S, K, T, r, q, v)["price"]
        assert abs(c - p - (S * math.exp(-q * T) - K * math.exp(-r * T))) < 1e-12


def test_known_value():
    # Hull, Options Futures and Other Derivatives: S=42, K=40, r=10%, sigma=20%, T=0.5 -> call 4.76, put 0.81
    assert abs(o.bs("call", 42, 40, 0.5, 0.1, 0, 0.2)["price"] - 4.7594) < 1e-4
    assert abs(o.bs("put", 42, 40, 0.5, 0.1, 0, 0.2)["price"] - 0.8086) < 1e-4


@pytest.mark.parametrize("kind", ["call", "put"])
def test_greeks_match_finite_differences(kind):
    S, K, T, r, q, v = 103.0, 100.0, 0.3, 0.04, 0.01, 0.27
    f = lambda **kw: o.bs(kind, kw.get("S", S), K, kw.get("T", T), r, q, kw.get("v", v))["price"]
    g = o.bs(kind, S, K, T, r, q, v)
    h = 1e-4
    assert abs(g["delta"] - (f(S=S + h) - f(S=S - h)) / (2 * h)) < 1e-7
    assert abs(g["gamma"] - (f(S=S + h) - 2 * f() + f(S=S - h)) / h ** 2) < 1e-4
    assert abs(g["vega"] - (f(v=v + h) - f(v=v - h)) / (2 * h) / 100) < 1e-7
    assert abs(g["theta"] - (-(f(T=T + h) - f(T=T - h)) / (2 * h) / 365)) < 1e-7


def test_iron_condor_is_two_credit_spreads():
    S = o.CFG["strategies"]
    ic = S["iron_condor"]["legs"]
    bull_put = [L for L in ic if L["type"] == "put"]
    bear_call = [L for L in ic if L["type"] == "call"]
    for x in (85, 93, 100, 107, 115):
        assert abs(o.value(ic, x, 45, M) - o.value(bull_put, x, 45, M) - o.value(bear_call, x, 45, M)) < 1e-12


def test_expiry_payoffs_and_limits():
    a = o.analyse(o.CFG["strategies"]["iron_condor"]["legs"], M, COST0)
    credit = -a["net_debit"]
    assert abs(a["max_profit"] - credit) < 1e-9 and abs(a["max_loss"] - (credit - 5)) < 1e-9
    assert abs(a["breakevens"][0] - (95 - credit)) < 1e-8 and abs(a["breakevens"][1] - (105 + credit)) < 1e-8
    assert o.analyse(o.CFG["strategies"]["long_call"]["legs"], M, COST0)["max_profit"] is None
    assert o.analyse(o.CFG["strategies"]["short_straddle"]["legs"], M, COST0)["max_loss"] is None
    lp = o.analyse(o.CFG["strategies"]["long_put"]["legs"], M, COST0)
    assert abs(lp["max_profit"] - (100 - lp["net_debit"])) < 1e-6


def test_risk_neutral_expected_pl_is_minus_costs():
    """Priced fairly, every European strategy is worth what it costs: the expected P/L is only the bid-ask paid."""
    for k, s in o.CFG["strategies"].items():
        if k == "calendar_spread":
            continue
        a = o.analyse(s["legs"], M, o.CFG["costs"])
        assert abs(a["ev_risk_neutral"] + a["cost_of_spread"]) < 2e-3, k
        z = o.analyse(s["legs"], M, COST0)
        assert abs(z["ev_risk_neutral"]) < 2e-3, k


def test_probability_matches_monte_carlo():
    for k in ("iron_condor", "long_straddle", "covered_call", "calendar_spread"):
        s = o.CFG["strategies"][k]
        a = o.analyse(s["legs"], M, o.CFG["costs"])
        mc, _ = o.monte_carlo_pop(s["legs"], M, o.CFG["costs"])
        assert abs(a["pop_risk_neutral"] - mc) < 0.005, k


def test_volatility_bet_signs():
    s = o.CFG["strategies"]
    lo = lambda k: o.analyse(s[k]["legs"], M, o.CFG["costs"], drift=M["r"], real_vol=0.15)["ev_real_world"]
    hi = lambda k: o.analyse(s[k]["legs"], M, o.CFG["costs"], drift=M["r"], real_vol=0.40)["ev_real_world"]
    assert lo("long_straddle") < 0 < hi("long_straddle")
    assert lo("iron_condor") > 0 > hi("iron_condor")


def test_metrics_json():
    Mx = json.load(open(ROOT / "outputs/metrics.json"))
    assert set(Mx["strategies"]) == set(o.CFG["strategies"])
    a = o.analyse(o.CFG["strategies"]["iron_condor"]["legs"], M, o.CFG["costs"])
    assert abs(a["pop_risk_neutral"] - Mx["strategies"]["iron_condor"]["pop_risk_neutral"]) < 1e-12
