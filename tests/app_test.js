// The app's JavaScript must reproduce src/options.py for every preset in three market scenarios.
const {chromium} = require("playwright"); const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, ".."); const M = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json")));
(async () => {
  let html = fs.readFileSync(path.join(root, "app.html"), "utf8");
  if (fs.existsSync("/tmp/plotly.min.js")) html = html.replace(/<script src="https:\/\/cdn\.plot\.ly[^"]+"><\/script>/, () => "<script>" + fs.readFileSync("/tmp/plotly.min.js", "utf8") + "</script>");
  const tmp = path.join(require("os").tmpdir(), "opt_app.html"); fs.writeFileSync(tmp, html);
  const b = await chromium.launch({executablePath: process.env.BP}); const p = await b.newPage({viewport: {width: 1600, height: 1200}});
  const errs = []; p.on("pageerror", e => errs.push(String(e))); await p.goto("file://" + tmp);
  const R = await p.evaluate((scs) => { const api = window.__api, C = api.C, out = [];
    for (const sc of scs) { const res = {};
      for (const [k, s] of Object.entries(C.strategies)) { const A = api.analyse(s.legs, sc.mkt, C.costs, sc.drift, sc.real_vol);
        delete A._xs; delete A._pnl; delete A._w;
        A.value_day10 = api.value(s.legs, sc.mkt.S * 1.03, 10, sc.mkt, 0.05); A.greeks_day10 = api.greeks(s.legs, sc.mkt.S * 1.03, 10, sc.mkt, 0.05); res[k] = A; }
      out.push(res); }
    const e = []; for (const x of [-6, -3, -1, -0.2, 0, 0.3, 1.5, 2.4, 2.6, 4, 8]) e.push(api.erfc(x));
    return {out, erfc: e, page: window.__last.A.ev_real_world}; }, M.scenarios);
  let n = 0, bad = 0, worst = 0;
  const eq = (js, py, w, tol = 1e-9) => { n++;
    if (py === null || js === null) { if (py !== js) { bad++; console.log("MISMATCH", w, js, py); } return; }
    const g = Math.abs(js - py) / Math.max(1, Math.abs(py)); worst = Math.max(worst, g); if (!(g < tol)) { bad++; console.log("MISMATCH", w, js, py); } };
  M.scenarios.forEach((sc, i) => { for (const [k, py] of Object.entries(sc.results)) { const js = R.out[i][k];
    for (const f of Object.keys(py)) {
      if (f === "breakevens") { eq(js.breakevens.length, py.breakevens.length, `${sc.name} ${k} n breakevens`); py.breakevens.forEach((x, j) => eq(js.breakevens[j], x, `${sc.name} ${k} be ${j}`, 1e-8)); }
      else if (f === "greeks_day10") { for (const g of Object.keys(py[f])) eq(js[f][g], py[f][g], `${sc.name} ${k} ${g}`); }
      else eq(js[f], py[f], `${sc.name} ${k} ${f}`);
    } } });
  // erfc against Python's math.erfc
  const pyErfc = [2.0, 1.9999779095030015, 1.842700792949715, 1.2227025892104786, 1.0, 0.6713732405408726, 0.033894853524689274, 0.0006885138966450789, 0.00023603441652934908, 1.541725790028002e-08, 1.1224297172982928e-29];
  pyErfc.forEach((x, i) => { n++; const g = Math.abs(R.erfc[i] - x) / Math.max(Math.abs(x), 1e-300); if (g > 1e-12) { bad++; console.log("ERFC", i, R.erfc[i], x, g); } });
  eq(R.page, M.strategies.iron_condor.ev_real_world, "page on load (iron condor)");
  await p.waitForTimeout(600); await p.screenshot({path: path.join(root, "outputs/app_screenshot.png"), fullPage: true});
  if (errs.length) { bad += errs.length; console.log(errs); }
  console.log(`app: checked ${n} values, mismatches ${bad}, worst relative gap ${worst.toExponential(1)}`); await b.close(); process.exit(bad ? 1 : 0);
})();
