// app/mle.js against src/mle.py, then the built page in Chromium.
const fs = require("fs"), path = require("path");
const root = path.resolve(__dirname, "..");
const M = require(path.join(root, "app/mle.js"));
const P = JSON.parse(fs.readFileSync(path.join(root, "outputs/parity.json"), "utf8"));
const A = JSON.parse(fs.readFileSync(path.join(root, "outputs/app_data.json"), "utf8"));
const X = JSON.parse(fs.readFileSync(path.join(root, "outputs/metrics.json"), "utf8"));
let gap = 0, cd = 0;
for (const c of P.cases) {
  const [g] = M.gaps(A.series[c.series].r, c.th);
  for (const n of Object.keys(M.MODELS)) {
    const t = M.test(g, n, A.edges, A.min_expected);
    for (const k of Object.keys(c[n].params)) gap = Math.max(gap, Math.abs(t.params[k] - c[n].params[k]) / Math.abs(c[n].params[k]));
    gap = Math.max(gap, Math.abs(t.chi2 - c[n].chi2) / c[n].chi2, Math.abs(t.loglik - c[n].ll) / Math.abs(c[n].ll), Math.abs((t.p_value ?? 0) - (c[n].p ?? 0)));
    cd += t.cells.length !== c[n].cells;
  }
}
console.log(`mle parity: ${P.cases.length} cases x 3 models, max relative gap ${gap.toExponential(1)}, ${cd} cell-count differences`);
(async () => {
  const { chromium } = require("playwright");
  const b = await chromium.launch(process.env.BP ? { executablePath: process.env.BP } : {});
  const p = await b.newPage({ viewport: { width: 1450, height: 950 } });
  const errs = []; p.on("pageerror", e => errs.push(String(e)));
  if (process.env.PLOTLY_JS) await p.route(/cdnjs/, r => r.fulfill({ path: process.env.PLOTLY_JS, contentType: "text/javascript" }));
  await p.goto("file://" + path.join(root, "outputs/mle_calibrator.html"));
  await p.waitForTimeout(2500);
  const shown = await p.evaluate(() => document.getElementById("h_fit").textContent);
  const want = `${X.main.events} drops, ${X.main.gaps} gaps, mean ${X.main.mean_gap.toFixed(1)} trading days`;
  if (process.env.SHOT) await p.screenshot({ path: process.env.SHOT, fullPage: true });
  console.log(`browser: "${shown}" (python "${want}"); ${errs.length} page errors`);
  await b.close();
  const ok = gap < 1e-9 && cd === 0 && shown === want && errs.length === 0;
  console.log(ok ? "PASS" : "FAIL"); process.exit(ok ? 0 : 1);
})();
