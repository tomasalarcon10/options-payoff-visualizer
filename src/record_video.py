"""Records the LinkedIn demo of the app (video/options_payoff_visualizer.mp4) with Playwright and ffmpeg.

    python src/record_video.py      (BP=<chromium path> if Playwright's browser is not the default)
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "video"
W, H = 1920, 1080          # output size
VW, VH = 1366, 768          # browser viewport, scaled up so the text reads on a phone


def main():
    html = (ROOT / "app.html").read_text()
    local = Path("/tmp/plotly.min.js")
    if local.exists():          # record offline with a local copy of Plotly
        import re
        html = re.sub(r'<script src="https://cdn\.plot\.ly[^"]+"></script>', lambda m: "<script>" + local.read_text() + "</script>", html)
    page_file = Path("/tmp/opt_app_video.html")
    page_file.write_text(html)
    tmp = Path("/tmp/opt_video")
    shutil.rmtree(tmp, ignore_errors=True)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("BP") or None)
        ctx = b.new_context(viewport={"width": VW, "height": VH}, device_scale_factor=1, record_video_dir=str(tmp), record_video_size={"width": VW, "height": VH})
        pg = ctx.new_page()
        pg.goto(page_file.as_uri())
        pg.wait_for_timeout(1200)
        pg.evaluate("() => window.__api.setLite(true)")

        def cap(text, ms):
            pg.evaluate("t => window.__api.setCaption(t)", text)
            pg.wait_for_timeout(ms)

        def slide(id_, a, b_, steps, ms):
            for i in range(steps + 1):
                v = a + (b_ - a) * i / steps
                pg.evaluate("([id, v]) => { const e = document.getElementById(id); e.value = v; e.dispatchEvent(new Event('input')); }", [id_, v])
                pg.wait_for_timeout(ms)

        def pick(k, text, ms):
            pg.evaluate("k => window.__api.pick(k)", k)
            cap(text, ms)

        cap("Options payoff visualizer: any strategy, priced with Black-Scholes", 3000)
        cap("Iron condor: you collect $1.88 and win if the stock stays between $95 and $105", 3500)
        cap("Watch time pass: the dashed line (value today) climbs into the expiry payoff", 600)
        slide("t", 0, 45, 45, 70)
        cap("Time is on its side. Volatility is not: implied volatility +12 points on day 10", 600)
        slide("t", 45, 10, 10, 40)
        slide("dv", 0, 0.12, 24, 60)
        pg.wait_for_timeout(1200)
        slide("dv", 0.12, 0, 6, 30)
        slide("t", 10, 0, 5, 30)
        pick("long_straddle", "Long straddle: pays $7.14 and needs a big move, either way", 3000)
        cap("Time works against it: every day without a move costs about 8 cents a share", 600)
        slide("t", 0, 40, 40, 60)
        pg.wait_for_timeout(1000)
        slide("t", 40, 0, 8, 30)
        cap("Every strategy is a volatility bet. Realise 45% volatility instead of the 25% implied...", 500)
        slide("rv", 0.25, 0.45, 20, 70)
        pg.wait_for_timeout(1500)
        cap("...or only 12%, and the same straddle loses on average", 500)
        slide("rv", 0.45, 0.12, 33, 45)
        pg.wait_for_timeout(1500)
        slide("rv", 0.12, 0.25, 6, 30)
        pick("bull_call_spread", "Bull call spread: a capped bet on a moderate rise", 2200)
        pick("covered_call", "Covered call: income in exchange for the upside above $105", 2200)
        pick("call_butterfly", "Butterfly: cheap, but the stock has to end near $100", 2200)
        pick("calendar_spread", "Calendar spread: sell the 30-day call, own the 75-day one", 2500)
        pick("iron_condor", "Below: profit and loss across price and time, and the Greeks", 800)
        pg.evaluate("() => window.__api.setLite(false)")
        pg.evaluate("window.scrollTo({top: 760, behavior: 'smooth'})")
        pg.wait_for_timeout(900)
        for i in range(40):
            import math
            ang = -0.9 + 1.8 * i / 39
            pg.evaluate("a => Plotly.relayout('surf', {'scene.camera.eye': {x: 2.1 * Math.cos(a), y: -2.1 * Math.sin(a + 0.8), z: 0.9}})", ang)
            pg.wait_for_timeout(70)
        pg.wait_for_timeout(800)
        pg.evaluate("window.scrollTo({top: 0, behavior: 'smooth'})")
        cap("Probability of profit is not an edge: priced fairly, every strategy is worth what it costs", 3800)
        cap("github.com/tomasalarcon10/options-payoff-visualizer", 3000)
        ctx.close()
        b.close()
    webm = next(tmp.glob("*.webm"))
    OUT.mkdir(exist_ok=True)
    mp4 = OUT / "options_payoff_visualizer.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "0.8", "-i", str(webm), "-vf", f"scale={W}:{H}:flags=lanczos", "-r", "30", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-crf", "22", "-preset", "slow", "-movflags", "+faststart", str(mp4)], check=True)
    gif = ROOT / "outputs/app_demo.gif"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "7", "-t", "16", "-i", str(mp4), "-vf",
                    "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer", str(gif)], check=True)
    print("video:", mp4, round(mp4.stat().st_size / 1e6, 1), "MB; gif:", round(gif.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
