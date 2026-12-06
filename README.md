# Options Payoff Visualizer

An interactive app for understanding option strategies visually: build anything from calls, puts and stock, and see what it pays, what it risks and what it is really betting on.

It covers 16 ready-made strategies:
- iron condors and iron butterflies;
- bull and bear spreads, credit spreads and a ratio spread;
- straddles and strangles;
- covered calls, protective puts and collars;
- butterflies and a calendar spread.

Every strategy can also be edited leg by leg. Everything is priced with Black-Scholes from parameters alone, with no external data.

All base-case numbers come from `outputs/metrics.json`.

![Python](https://img.shields.io/badge/python-3670A0?style=flat-square&logo=python&logoColor=ffdd54)
![JavaScript](https://img.shields.io/badge/javascript-%23323330.svg?style=flat-square&logo=javascript&logoColor=%23F7DF1E)
![Plotly](https://img.shields.io/badge/Plotly-%233F4F75.svg?style=flat-square&logo=plotly&logoColor=white)

![App demo](outputs/app_demo.gif)

**Open `app.html` in any browser.** It is a single file. The 68-second demo for LinkedIn is in `video/options_payoff_visualizer.mp4`.

**What the app shows for any position:**
- **Profit and loss.** At expiry and on any day before it, with the stock anywhere, after a jump or a crush in implied volatility.
- **The key numbers.** Net debit or credit, the part of it lost to the bid-ask spread, maximum profit and loss, breakevens and reward-to-risk.
- **Probability of profit and expected P/L, two ways.** Under the market's own pricing, and under your view of the stock's drift and of the volatility it will actually realise.
- **The Greeks.** Delta, gamma, theta and vega, as numbers and as curves across stock prices.
- **A 3D surface** of P/L over stock price and time.

**Three lessons it makes visible:**
- **Probability of profit is not an edge.** The bull put spread wins 76% of the time, the long call 34%. Priced fairly, every strategy is worth exactly what it costs, so its expected P/L is minus the bid-ask paid: between 4 and 39 cents a share here. A high win rate is paid for with a small reward and a large loss when it fails.
- **Every option strategy is a volatility bet.**
  - With the stock at 100 and 25% implied volatility, a long straddle is worth +$4.04 a share on average if the stock realises 40% volatility, and -$2.93 if it realises 15%.
  - The iron condor and the short straddle take the other side of that bet.
  - The calendar spread is long vega but still loses when the stock moves a lot.
- **Time and volatility pull in opposite directions.**
  - The iron condor earns 2.5 cents a day from time decay and loses 9 cents for every point of implied volatility.
  - The long straddle pays 7.8 cents a day to wait for its move.

![Volatility bet](outputs/03_volatility_bet.png)

---

## Why this project

Payoff diagrams are how most people first meet options, and the static textbook version hides the parts that matter in practice:
- the position is worth something different from its expiry payoff on every day before expiry;
- implied volatility moves;
- the probability of making money says nothing about whether the trade is good.

This app makes all of that interactive, and keeps the maths honest. The Python and JavaScript versions are the same code, tested against each other.

It complements my other derivatives work:
- [quant-finance-toolkit](https://github.com/tomasalarcon10/quant-finance-toolkit) has Black-Scholes and the Greeks from the formulas;
- [rl-derivatives-hedging](https://github.com/tomasalarcon10/rl-derivatives-hedging) hedges a short call;
- [implied-risk-neutral-density](https://github.com/tomasalarcon10/implied-risk-neutral-density) recovers the market's distribution from option prices.

## Strategies (stock at 100, implied volatility 25%, 45 days, rate 4%)

| Strategy | Net debit (+) or credit (-) | Max profit | Max loss | Breakevens | Probability of profit | Expected P/L if realised vol is 15% / 40% |
|---|---|---|---|---|---|---|
| Long call | 3.82 | Unlimited | -3.82 | 103.82 | 34.0% | -1.47 / +2.02 |
| Long put | 3.32 | 96.68 | -3.32 | 96.68 | 34.6% | -1.46 / +2.03 |
| Covered call (stock + short 105 call) | 98.27 | 6.73 | -98.27 | 98.27 | 58.2% | +1.12 / -2.03 |
| Protective put (stock + long 95 put) | 101.38 | Unlimited | -6.38 | 101.38 | 44.3% | -1.01 / +1.76 |
| Collar (stock + 95 put - 105 call) | 99.64 | 5.36 | -4.64 | 99.64 | 52.3% | +0.12 / -0.26 |
| Bull call spread 100/110 | 3.12 | 6.88 | -3.12 | 103.12 | 37.0% | -0.86 / +0.41 |
| Bear put spread 100/90 | 2.92 | 7.08 | -2.92 | 97.08 | 36.4% | -1.10 / +0.78 |
| Bull put spread 95/90 (credit) | -0.89 | 0.89 | -4.11 | 94.11 | 76.0% | +0.54 / -0.62 |
| 1x2 ratio call spread 100/110 | 2.41 | 7.55 | Unlimited | 102.41, 117.59 | 36.3% | -0.26 / -1.19 |
| Long straddle 100 | 7.14 | Unlimited | -7.14 | 92.86, 107.14 | 41.5% | -2.93 / +4.04 |
| Short straddle 100 | -6.86 | 6.86 | Unlimited | 93.14, 106.86 | 56.4% | +2.65 / -4.32 |
| Long strangle 95/105 | 3.18 | Unlimited | -3.18 | 91.82, 108.18 | 35.0% | -2.20 / +3.72 |
| Iron condor 90/95/105/110 | -1.88 | 1.88 | -3.12 | 93.12, 106.88 | 56.7% | +1.03 / -1.08 |
| Iron butterfly 90/100/110 | -5.68 | 5.68 | -4.32 | 94.32, 105.68 | 48.1% | +1.60 / -1.56 |
| Long call butterfly 90/100/110 | 4.48 | 5.52 | -4.48 | 94.48, 105.52 | 47.1% | +1.39 / -1.76 |
| Call calendar 100 (short 30 days, long 75 days) | 2.06 | 1.68 | -2.06 | 96.30, 104.68 | 43.8% | +0.36 / -0.64 |

How to read the table:
- **Units.** Per share, including the bid-ask cost of opening.
- **Probability of profit** is at the first expiry under the market's risk-neutral distribution.
- **The last column** uses a drift equal to the risk-free rate, so it isolates the volatility bet.

![Gallery](outputs/01_strategy_gallery.png)

![Iron condor surface](outputs/02_iron_condor_surface_3d.png)

![Probability vs reward](outputs/04_probability_vs_reward.png)

![Time and volatility](outputs/05_iron_condor_time_and_volatility.png)

## Methodology (`src/options.py`, repeated in `app.html`)

- **Pricing.** Black-Scholes-Merton for European options with a continuous dividend yield. Delta, gamma, theta (per calendar day) and vega (per volatility point) come from the closed forms.
- **Entry.** Each leg is filled at mid plus or minus half the bid-ask spread: the larger of 2% of the option price and 2 cents, and 1 cent for stock. The app reports how much of the net debit or credit is that cost.
- **Horizon.** The first expiry. Legs that expire later, as in the calendar spread, are still valued with Black-Scholes at that date.
- **Profit and loss** on any day is the mid value of all legs minus what was paid, with implied volatility optionally shifted.
- **Maximum profit and loss** come from a grid covering 6 standard deviations either side, plus the stock at zero. A P/L that keeps rising (or falling) at the top of the grid is reported as unlimited.
- **Breakevens.** Sign changes on that grid, refined by bisection to 1e-12.
- **Probability of profit and expected P/L.**
  - **The distribution.** The stock price at the horizon is lognormal.
  - **Market-implied.** Drift equal to the risk-free rate, with the implied volatility.
  - **Your view.** Your drift and the volatility you expect to realise.
  - **Expected P/L** is discounted to today, so a fairly priced position has an expected P/L of minus its bid-ask cost.
  - **Checks.** Both quantities are integrals on the grid; a 200,000-path Monte Carlo confirms them.

## The app (`app.html`)

**Left panel:**
- strategy presets;
- an editable table of legs (buy or sell, quantity, call, put or stock, strike, days), to which you can add or remove legs;
- sliders for the market at entry (stock price, implied volatility, rate);
- sliders for the scenario after entry (days passed, change in implied volatility);
- sliders for your view (drift, realised volatility).

**Centre:** the payoff chart, with profit and loss shaded, today's curve dashed, breakevens marked and your distribution for the stock shown underneath.

**Right:** the bet in plain words, the Greeks and the statistics.

**Below:** the 3D P/L surface over price and time, and the four Greeks across stock prices.

![App](outputs/app_screenshot.png)

## Video

`src/record_video.py` drives the app with Playwright and records a 68-second 1920x1080 demo with captions (`video/options_payoff_visualizer.mp4`), converted with ffmpeg. It walks through:
- the iron condor and its time decay;
- a volatility shock;
- the straddle as a volatility bet;
- a tour of other strategies;
- the 3D surface;
- the main lesson.

## Files

| Path | What it is |
|---|---|
| `data/strategies.json` | Market defaults, bid-ask costs and the 16 strategies with their legs and the bet each one makes |
| `src/options.py` | Black-Scholes, Greeks, strategy valuation and statistics |
| `src/report.py` | Statistics, sweeps and parity scenarios; writes `outputs/metrics.json` |
| `src/charts.py` | Static charts and `app.html` |
| `src/app_template.html` | The app |
| `src/record_video.py` | The LinkedIn video and the README GIF |
| `tests/` | Python tests and the app parity test |

## Reproduce

```
pip install -r requirements.txt
python src/report.py && python src/charts.py
pytest -q tests/test_options.py
node tests/app_test.js          # Playwright
python src/record_video.py      # needs ffmpeg
```

## Verification

**10 tests pass.** They cover:
- put-call parity;
- a textbook value (Hull: call 4.76, put 0.81);
- all four Greeks against finite differences, for calls and puts;
- the iron condor equalling a bull put spread plus a bear call spread;
- closed-form maximum profit, maximum loss and breakevens for the iron condor, and the unlimited cases;
- **expected P/L equal to minus the bid-ask cost** under risk-neutral pricing, for every European strategy (zero when there are no costs);
- probability of profit within half a point of the Monte Carlo;
- the sign of each volatility bet.

**App parity:** the JavaScript reproduces Python for all 16 strategies in three market scenarios (base, stressed, calm), across every statistic, a mid-life value and the Greeks, plus its own `erfc` against Python's. That is 1,092 values, worst relative gap 2.7e-13.

## Limitations

- **Black-Scholes assumptions.** Constant volatility, a lognormal stock and European exercise. Real options have a volatility smile, jumps and (for US stocks) early exercise, which matters most for deep in-the-money puts and around dividends.
- **One volatility for every strike and expiry.** Calendar and ratio spreads depend on the term structure and the skew that this model leaves out.
- **Simplified costs.** No commissions, margin or assignment risk.

## Sources

- Black, F. and Scholes, M. (1973). The pricing of options and corporate liabilities. *Journal of Political Economy* 81(3).
- Merton, R. (1973). Theory of rational option pricing. *Bell Journal of Economics and Management Science* 4(1).
- Hull, J. *Options, Futures, and Other Derivatives* (11th edition), for the test value and the strategy definitions.
- Natenberg, S. *Option Volatility and Pricing* (2nd edition), for the volatility view of each strategy.

## Development process and use of AI

I chose the problem from my portfolio list and decided on the strategies and the lessons the app should make visible. I built it with Claude (Anthropic) as a coding assistant. Claude wrote:
- the pricing code;
- the app and its JavaScript twin of the Python code;
- the charts;
- the tests;
- the recording script.

JavaScript has no built-in `erfc`, so the app computes it from a series and a continued fraction, and the parity test checks it against Python.

The first video ran too long because the 3D chart was being redrawn on every slider step. The app now has a light mode used only while recording.
