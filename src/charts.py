"""Static charts (PNG and interactive HTML in outputs/) and the app (app.html).

    python src/charts.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import plotly.graph_objects as go
from plotly.subplots import make_subplots

import options as o

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
M = json.load(open(OUT / "metrics.json"))
C = o.CFG
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"


def style(fig, title, h=540, w=1050):
    fig.update_layout(title=dict(text=title, x=0.02, font=dict(size=19, color=INK)), height=h, width=w,
                      paper_bgcolor="white", plot_bgcolor="white", margin=dict(l=60, r=30, t=80, b=50),
                      font=dict(family="Calibri, Arial", color=MUTED, size=12), legend=dict(orientation="h", y=-0.12, x=0.02))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#C9CED8")
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2")
    return fig


def save(fig, name):
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


def gallery():
    ks = list(M["strategies"])
    fig = make_subplots(rows=4, cols=4, subplot_titles=[M["strategies"][k]["name"] for k in ks], vertical_spacing=0.08, horizontal_spacing=0.05)
    for i, k in enumerate(ks):
        s = M["strategies"][k]
        r, c = i // 4 + 1, i % 4 + 1
        y = s["payoff"]["expiry"]
        fig.add_trace(go.Scatter(x=s["payoff"]["S"], y=[max(v, 0) for v in y], fill="tozeroy", fillcolor="rgba(0,121,140,0.2)", line=dict(width=0), showlegend=False, hoverinfo="skip"), r, c)
        fig.add_trace(go.Scatter(x=s["payoff"]["S"], y=[min(v, 0) for v in y], fill="tozeroy", fillcolor="rgba(179,65,46,0.18)", line=dict(width=0), showlegend=False, hoverinfo="skip"), r, c)
        fig.add_trace(go.Scatter(x=s["payoff"]["S"], y=y, line=dict(color=INK, width=2.2), name="At expiry", showlegend=(i == 0)), r, c)
        fig.add_trace(go.Scatter(x=s["payoff"]["S"], y=s["payoff"]["today"], line=dict(color="#D9822B", width=1.6, dash="dash"), name="Today", showlegend=(i == 0)), r, c)
    fig.update_annotations(font_size=13)
    style(fig, "Sixteen strategies at a glance: profit and loss per share against the stock price (stock at 100, implied volatility 25%)", h=1100, w=1400)
    save(fig, "01_strategy_gallery")


def surface():
    s = M["surface_iron_condor"]
    fig = go.Figure(go.Surface(x=s["S"], y=s["days"], z=s["pnl"], colorscale=[[0, "#B3412E"], [0.5, "#F7F7F7"], [1, "#00798C"]], cmid=0,
                               colorbar=dict(title="P/L per share")))
    fig.update_layout(scene=dict(xaxis_title="Stock price", yaxis_title="Days passed", zaxis_title="P/L", camera=dict(eye=dict(x=1.5, y=-1.6, z=0.85))))
    style(fig, "Iron condor 90/95/105/110: time turns a flat curve into a plateau, if the stock stays in the range", h=700)
    save(fig, "02_iron_condor_surface_3d")


def vol_bet():
    fig = go.Figure()
    col = {"long_straddle": "#2B4C9B", "long_strangle": "#7FB7BE", "long_call": "#9AA3B2", "covered_call": "#E9A23B", "iron_condor": "#00798C",
           "short_straddle": "#B3412E", "call_butterfly": "#7A5195"}
    for k, cc in col.items():
        s = M["strategies"][k]
        fig.add_trace(go.Scatter(x=[v * 100 for v in s["ev_vs_realised_vol"]["vol"]], y=s["ev_vs_realised_vol"]["ev"], name=s["name"], mode="lines+markers", line=dict(color=cc, width=2.5)))
    fig.add_vline(x=C["market"]["vol"] * 100, line=dict(color=INK, dash="dot"), annotation_text="implied 25%")
    fig.update_layout(xaxis_title="Volatility the stock actually realises, %", yaxis_title="Expected P/L per share (today's money, drift = risk-free rate)")
    style(fig, "Every option strategy is a bet on volatility: it wins when realised volatility is on its side of the implied 25%")
    save(fig, "03_volatility_bet")


def pop_vs_payoff():
    fig = go.Figure()
    for k, s in M["strategies"].items():
        if s["max_profit"] is None or s["max_loss"] is None or s["max_loss"] > -1e-9:
            continue
        rr = s["max_profit"] / -s["max_loss"]
        pos = {"bear_put_spread": "bottom center", "call_butterfly": "bottom center", "calendar_spread": "bottom center"}.get(k, "top center")
        fig.add_trace(go.Scatter(x=[s["pop_risk_neutral"] * 100], y=[rr], mode="markers+text", text=[s["name"]], textposition=pos,
                                 marker=dict(size=14, color="#00798C" if s["net_debit"] < 0 else "#D9822B"), showlegend=False,
                                 hovertext=f"expected P/L {s['ev_risk_neutral']:+.2f}"))
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=12, color="#00798C"), name="Opened for a credit"))
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=12, color="#D9822B"), name="Opened for a debit"))
    fig.update_layout(xaxis_title="Probability of profit at expiry, market-implied, %", yaxis_title="Max profit / max loss", yaxis_type="log")
    style(fig, "A high probability of profit is paid for with a small reward: priced fairly, every point here has the same expected P/L (minus costs)")
    save(fig, "04_probability_vs_reward")


def decay():
    legs = C["strategies"]["iron_condor"]["legs"]
    m = C["market"]
    paid = o.entry(legs, m, C["costs"])[0]
    xs = [80 + 40 * i / 200 for i in range(201)]
    fig = make_subplots(rows=1, cols=2, subplot_titles=("Time passes (implied volatility unchanged)", "Implied volatility moves on day 0"))
    for d, cc in ((0, "#C9CED8"), (15, "#7FB7BE"), (30, "#00798C"), (45, INK)):
        fig.add_trace(go.Scatter(x=xs, y=[o.value(legs, x, d, m) - paid for x in xs], name=f"day {d}", line=dict(color=cc, width=2.5)), 1, 1)
    for dv, cc in ((-0.1, "#00798C"), (0, "#9AA3B2"), (0.1, "#B3412E")):
        fig.add_trace(go.Scatter(x=xs, y=[o.value(legs, x, 0, m, dv) - paid for x in xs], name=f"IV {dv * 100:+.0f} pts", line=dict(color=cc, width=2.5, dash="dash")), 1, 2)
    fig.update_xaxes(title_text="Stock price")
    fig.update_yaxes(title_text="P/L per share", row=1, col=1)
    style(fig, "The iron condor earns from time and loses from rising volatility (theta positive, vega negative)", w=1200)
    save(fig, "05_iron_condor_time_and_volatility")


def app():
    tpl = (ROOT / "src/app_template.html").read_text()
    (ROOT / "app.html").write_text(tpl.replace("__CFG__", json.dumps(C)))


if __name__ == "__main__":
    gallery(); surface(); vol_bet(); pop_vs_payoff(); decay(); app()
    print("charts done")
