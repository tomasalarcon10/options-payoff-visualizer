"""Black-Scholes pricing, Greeks, multi-leg strategies and their risk statistics.

The browser app (app.html) repeats these functions line by line; tests/app_test.js checks that both agree.
Prices are per share. A leg is a dict: type ('call', 'put' or 'stock'), side (+1 long, -1 short), qty, K, dte.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CFG = json.load(open(ROOT / "data/strategies.json"))
GRID_N = 1201


def ncdf(x):
    return 0.5 * math.erfc(-x / math.sqrt(2))


def npdf(x):
    return math.exp(-0.5 * x * x) / math.sqrt(2 * math.pi)


def bs(kind, S, K, T, r, q, vol):
    """Price and Greeks of a European option. theta per calendar day, vega per volatility point."""
    if kind == "stock":
        return {"price": S, "delta": 1.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    if T <= 0:
        intrinsic = max(S - K, 0.0) if kind == "call" else max(K - S, 0.0)
        d = (1.0 if S > K else 0.0) if kind == "call" else (-1.0 if S < K else 0.0)
        return {"price": intrinsic, "delta": d, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    sq = vol * math.sqrt(T)
    d1 = (math.log(S / K) + (r - q + 0.5 * vol * vol) * T) / sq
    d2 = d1 - sq
    dq, dr = math.exp(-q * T), math.exp(-r * T)
    gamma = dq * npdf(d1) / (S * sq)
    vega = S * dq * npdf(d1) * math.sqrt(T) / 100
    if kind == "call":
        price = S * dq * ncdf(d1) - K * dr * ncdf(d2)
        delta = dq * ncdf(d1)
        theta = -S * dq * npdf(d1) * vol / (2 * math.sqrt(T)) - r * K * dr * ncdf(d2) + q * S * dq * ncdf(d1)
    else:
        price = K * dr * ncdf(-d2) - S * dq * ncdf(-d1)
        delta = -dq * ncdf(-d1)
        theta = -S * dq * npdf(d1) * vol / (2 * math.sqrt(T)) + r * K * dr * ncdf(-d2) - q * S * dq * ncdf(-d1)
    return {"price": price, "delta": delta, "gamma": gamma, "theta": theta / 365, "vega": vega}


def half_spread(kind, price, cost):
    if kind == "stock":
        return cost["stock_half_spread"]
    return max(cost["option_min_half_spread"], cost["option_half_spread_pct"] * price)


def entry(legs, mkt, cost):
    """Cash paid per share to open (positive = debit), at mid plus half the bid-ask spread on every leg."""
    total, mid_total, lines = 0.0, 0.0, []
    for L in legs:
        p = bs(L["type"], mkt["S"], L.get("K", 0), L.get("dte", 0) / 365, mkt["r"], mkt["q"], mkt["vol"])["price"]
        hs = half_spread(L["type"], p, cost)
        fill = p + hs if L["side"] > 0 else p - hs
        total += L["side"] * L["qty"] * fill
        mid_total += L["side"] * L["qty"] * p
        lines.append({"mid": p, "fill": fill})
    return total, mid_total, lines


def horizon(legs):
    d = [L["dte"] for L in legs if L["type"] != "stock"]
    return min(d) if d else 30


def value(legs, S, days_passed, mkt, vol_shift=0.0):
    """Mid value per share of the position at spot S after days_passed, with implied volatility moved by vol_shift."""
    v = 0.0
    for L in legs:
        T = max(L.get("dte", 0) - days_passed, 0) / 365
        v += L["side"] * L["qty"] * bs(L["type"], S, L.get("K", 0), T, mkt["r"], mkt["q"], max(mkt["vol"] + vol_shift, 0.01))["price"]
    return v


def greeks(legs, S, days_passed, mkt, vol_shift=0.0):
    g = {"delta": 0.0, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    for L in legs:
        T = max(L.get("dte", 0) - days_passed, 0) / 365
        x = bs(L["type"], S, L.get("K", 0), T, mkt["r"], mkt["q"], max(mkt["vol"] + vol_shift, 0.01))
        for k in g:
            g[k] += L["side"] * L["qty"] * x[k]
    return g


def grid(mkt, T_days, vol=None):
    """Log-spaced spot grid covering +-6 standard deviations of the horizon."""
    s = (vol or mkt["vol"]) * math.sqrt(max(T_days, 1) / 365)
    lo, hi = math.log(mkt["S"]) - 6 * s, math.log(mkt["S"]) + 6 * s
    return [math.exp(lo + (hi - lo) * i / (GRID_N - 1)) for i in range(GRID_N)]


def lognormal_pdf(x, S0, mu, vol, T):
    """Density of log(S_T) at log(x), so integrals over the log grid are plain sums."""
    m = math.log(S0) + (mu - 0.5 * vol * vol) * T
    s = vol * math.sqrt(T)
    z = (math.log(x) - m) / s
    return math.exp(-0.5 * z * z) / (s * math.sqrt(2 * math.pi))


def analyse(legs, mkt, cost, drift=None, real_vol=None):
    """Risk statistics at the horizon (the first expiry) for a position opened today at market."""
    H = horizon(legs)
    paid, mid, _ = entry(legs, mkt, cost)
    rv = real_vol if real_vol is not None else mkt.get("real_vol", mkt["vol"])
    xs = grid(mkt, H, max(mkt["vol"], rv))
    pnl = [value(legs, x, H, mkt) - paid for x in xs]
    T = H / 365
    out = {"horizon_days": H, "net_debit": paid, "net_debit_mid": mid, "cost_of_spread": paid - mid}
    # open-ended only above (the stock can rise without limit); below, the worst case is the stock going to zero
    hi_slope = (pnl[-1] - pnl[-2]) / (xs[-1] - xs[-2])
    at_zero = value(legs, 1e-9, H, mkt) - paid
    out["max_profit"] = None if hi_slope > 1e-6 else max(max(pnl), at_zero)
    out["max_loss"] = None if hi_slope < -1e-6 else min(min(pnl), at_zero)
    # breakevens: sign changes refined by bisection on the exact P/L
    be = []
    f = lambda x: value(legs, x, H, mkt) - paid
    for i in range(GRID_N - 1):
        if (pnl[i] <= 0 < pnl[i + 1]) or (pnl[i] > 0 >= pnl[i + 1]):
            a, b = xs[i], xs[i + 1]
            fa = pnl[i]
            for _ in range(60):
                m = 0.5 * (a + b)
                fm = f(m)
                if (fa <= 0) == (fm <= 0):
                    a, fa = m, fm
                else:
                    b = m
            be.append(0.5 * (a + b))
    out["breakevens"] = be
    dl = (math.log(xs[-1]) - math.log(xs[0])) / (GRID_N - 1)
    for name, mu, vv in (("risk_neutral", mkt["r"] - mkt["q"], mkt["vol"]),
                         ("real_world", (drift if drift is not None else mkt.get("drift", CFG["market"]["drift"])) - mkt["q"], rv)):
        w = [lognormal_pdf(x, mkt["S"], mu, vv, T) * dl for x in xs]
        w[0] *= 0.5
        w[-1] *= 0.5
        tot = sum(w)
        out[f"pop_{name}"] = sum(wi for wi, p in zip(w, pnl) if p > 0) / tot
        # expected P/L in today's money: discounted expected value at the horizon minus what was paid today
        ev_value = sum(wi * (p + paid) for wi, p in zip(w, pnl)) / tot
        out[f"ev_{name}"] = math.exp(-mkt["r"] * T) * ev_value - paid
    g = greeks(legs, mkt["S"], 0, mkt)
    out.update({f"greek_{k}": v for k, v in g.items()})
    risk = -out["max_loss"] if out["max_loss"] is not None else None
    out["reward_to_risk"] = (out["max_profit"] / risk) if (out["max_profit"] is not None and risk and risk > 0) else None
    return out


def surface(legs, mkt, n_s=61, n_t=31, vol_shift=0.0):
    """P/L per share over spot (+-3 sd) and days passed (0 to the horizon)."""
    H = horizon(legs)
    paid = entry(legs, mkt, CFG["costs"])[0]
    s = mkt["vol"] * math.sqrt(H / 365)
    xs = [mkt["S"] * math.exp(-3 * s + 6 * s * i / (n_s - 1)) for i in range(n_s)]
    ts = [H * j / (n_t - 1) for j in range(n_t)]
    Z = [[value(legs, x, t, mkt, vol_shift) - paid for x in xs] for t in ts]
    return xs, ts, Z


def monte_carlo_pop(legs, mkt, cost, n=200_000, seed=30):
    """Independent check of the probability of profit with simulated risk-neutral prices."""
    import numpy as np
    H = horizon(legs)
    T = H / 365
    paid = entry(legs, mkt, cost)[0]
    rng = np.random.default_rng(seed)
    z = rng.standard_normal(n)
    ST = mkt["S"] * np.exp((mkt["r"] - mkt["q"] - 0.5 * mkt["vol"] ** 2) * T + mkt["vol"] * np.sqrt(T) * z)
    xs = np.array(grid(mkt, H))
    pnl = np.array([value(legs, x, H, mkt) - paid for x in xs])
    p = np.interp(ST, xs, pnl)
    return float((p > 0).mean()), float(np.exp(-mkt["r"] * T) * (p + paid).mean() - paid)
