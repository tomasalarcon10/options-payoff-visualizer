"""Statistics for every preset strategy, the sweeps behind the charts, and parity scenarios for the app.

    python src/report.py      writes outputs/metrics.json
"""
from __future__ import annotations

import json
from pathlib import Path

import options as o

ROOT = Path(__file__).resolve().parents[1]
C = o.CFG
KEYS = ["horizon_days", "net_debit", "net_debit_mid", "cost_of_spread", "max_profit", "max_loss", "breakevens", "pop_risk_neutral",
        "pop_real_world", "ev_risk_neutral", "ev_real_world", "greek_delta", "greek_gamma", "greek_theta", "greek_vega", "reward_to_risk"]
SCENARIOS = [
    {"name": "base", "mkt": {**C["market"]}, "drift": C["market"]["drift"], "real_vol": C["market"]["real_vol"]},
    {"name": "stressed", "mkt": {**C["market"], "S": 108, "vol": 0.4, "r": 0.05}, "drift": -0.1, "real_vol": 0.55},
    {"name": "calm", "mkt": {**C["market"], "S": 95, "vol": 0.12, "r": 0.02}, "drift": 0.15, "real_vol": 0.1},
]


def main():
    m, c = C["market"], C["costs"]
    out = {"market": m, "costs": c, "strategies": {}, "scenarios": []}
    for k, s in C["strategies"].items():
        a = o.analyse(s["legs"], m, c)
        mc_pop, mc_ev = o.monte_carlo_pop(s["legs"], m, c)
        rv_grid = [0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.50]
        ev_rv = [o.analyse(s["legs"], m, c, drift=m["r"], real_vol=v)["ev_real_world"] for v in rv_grid]
        mu_grid = [-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3]
        ev_mu = [o.analyse(s["legs"], m, c, drift=v, real_vol=m["vol"])["ev_real_world"] for v in mu_grid]
        H = o.horizon(s["legs"])
        xs = [m["S"] * (0.7 + 0.6 * i / 120) for i in range(121)]
        paid = a["net_debit"]
        out["strategies"][k] = {"name": s["name"], "group": s["group"], "bet": s["bet"], **{x: a[x] for x in KEYS},
                                "mc_pop_risk_neutral": mc_pop, "mc_ev_risk_neutral": mc_ev,
                                "ev_vs_realised_vol": {"vol": rv_grid, "ev": ev_rv}, "ev_vs_drift": {"drift": mu_grid, "ev": ev_mu},
                                "payoff": {"S": xs, "expiry": [o.value(s["legs"], x, H, m) - paid for x in xs],
                                           "today": [o.value(s["legs"], x, 0, m) - paid for x in xs]}}
    for sc in SCENARIOS:
        res = {}
        for k, s in C["strategies"].items():
            a = o.analyse(s["legs"], sc["mkt"], c, drift=sc["drift"], real_vol=sc["real_vol"])
            g = o.greeks(s["legs"], sc["mkt"]["S"] * 1.03, 10, sc["mkt"], 0.05)
            res[k] = {**{x: a[x] for x in KEYS}, "value_day10": o.value(s["legs"], sc["mkt"]["S"] * 1.03, 10, sc["mkt"], 0.05), "greeks_day10": g}
        out["scenarios"].append({"name": sc["name"], "mkt": sc["mkt"], "drift": sc["drift"], "real_vol": sc["real_vol"], "results": res})
    xs, ts, Z = o.surface(C["strategies"]["iron_condor"]["legs"], m)
    out["surface_iron_condor"] = {"S": xs, "days": ts, "pnl": Z}
    (ROOT / "outputs").mkdir(exist_ok=True)
    json.dump(out, open(ROOT / "outputs/metrics.json", "w"), indent=1)
    return out


if __name__ == "__main__":
    o_ = main()
    for k, v in o_["strategies"].items():
        print(f"{v['name']:28s} POP {v['pop_risk_neutral']:.3f} (MC {v['mc_pop_risk_neutral']:.3f}) EV {v['ev_risk_neutral']:+.3f} (MC {v['mc_ev_risk_neutral']:+.3f}) "
              f"EV@rv10 {v['ev_vs_realised_vol']['ev'][0]:+.2f} @rv50 {v['ev_vs_realised_vol']['ev'][-1]:+.2f}")
