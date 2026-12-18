// Browser twin of src/mle.py.
const MLE = (() => {
  const sum = a => a.reduce((s, x) => s + x, 0), mean = a => sum(a) / a.length;
  function lgamma(x) {
    const cf = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1; let s = cf[0]; for (let i = 1; i < 9; i++) s += cf[i] / (x + i); const t = x + 7.5; return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(s);
  }
  function erfc(x) {
    if (x < 0) return 2 - erfc(-x);
    if (x < 3) { let s = x, t = x, n = 0; while (Math.abs(t) > 1e-17 * Math.abs(s)) { n++; t *= -x * x / n; s += t / (2 * n + 1); } return 1 - 2 / Math.sqrt(Math.PI) * s; }
    let f = x, C = x, D = 0; for (let i = 1; i < 300; i++) { const a = i / 2; D = 1 / (x + a * D); C = x + a / C; const d = C * D; f *= d; if (Math.abs(d - 1) < 1e-16) break; }
    return Math.exp(-x * x) / Math.sqrt(Math.PI) / f;
  }
  const expFit = x => ({ lam: 1 / mean(x) });
  const expLL = (x, p) => x.length * Math.log(p.lam) - p.lam * sum(x);
  const expCdf = (t, p) => t > 0 ? 1 - Math.exp(-p.lam * t) : 0;
  function lnFit(x) { const l = x.map(Math.log), mu = mean(l); return { mu, sigma: Math.sqrt(mean(l.map(v => (v - mu) ** 2))) }; }
  const lnLL = (x, p) => { let s = 0, q = 0; for (const v of x) { const l = Math.log(v); s += l; q += (l - p.mu) ** 2; } return -s - x.length / 2 * Math.log(2 * Math.PI * p.sigma ** 2) - q / (2 * p.sigma ** 2); };
  const lnCdf = (t, p) => t > 0 ? 0.5 * erfc(-(Math.log(t) - p.mu) / (p.sigma * Math.SQRT2)) : 0;
  function wbFit(x) {
    const lx = x.map(Math.log), ml = mean(lx); let lo = 0.05, hi = 20;
    const g = k => { let a = 0, b = 0; x.forEach((v, i) => { const xk = v ** k; a += xk * lx[i]; b += xk; }); return 1 / k + ml - a / b; };
    for (let i = 0; i < 200; i++) { const m = (lo + hi) / 2; if (g(m) > 0) lo = m; else hi = m; }
    const k = (lo + hi) / 2; return { k, scale: mean(x.map(v => v ** k)) ** (1 / k) };
  }
  const wbLL = (x, p) => { let s = 0, q = 0; for (const v of x) { s += Math.log(v); q += (v / p.scale) ** p.k; } return x.length * (Math.log(p.k) - p.k * Math.log(p.scale)) + (p.k - 1) * s - q; };
  const wbCdf = (t, p) => t > 0 ? 1 - Math.exp(-((t / p.scale) ** p.k)) : 0;
  const MODELS = { exponential: [expFit, expCdf, 1, expLL], lognormal: [lnFit, lnCdf, 2, lnLL], weibull: [wbFit, wbCdf, 2, wbLL] };
  function cells(x, name, edges, minExp) {
    const [fit, cdf] = MODELS[name], p = fit(x), n = x.length, mx = Math.max(...x);
    const tops = edges.filter(e => e < mx).concat([Infinity]), out = []; let acc = 0, lo = 0;
    for (const t of tops) { const hi = t === Infinity ? Infinity : t + 0.5; acc += n * ((hi === Infinity ? 1 : cdf(hi, p)) - cdf(lo, p)); lo = hi; if (acc >= minExp) { out.push(t); acc = 0; } }
    if (acc > 0) { if (out.length) out[out.length - 1] = Infinity; else out.push(Infinity); }
    out[out.length - 1] = Infinity; return out;
  }
  function chi2sf(x, df) {
    const a = df / 2, z = x / 2; if (z <= 0) return 1;
    if (z < a + 1) { let s = 1 / a, term = 1 / a, ap = a; for (let i = 0; i < 1000; i++) { ap += 1; term *= z / ap; s += term; if (Math.abs(term) < Math.abs(s) * 1e-16) break; } return 1 - s * Math.exp(-z + a * Math.log(z) - lgamma(a)); }
    let b = z + 1 - a, c = 1e300, d = 1 / b, h = d;
    for (let i = 1; i < 1000; i++) { const an = -i * (i - a); b += 2; d = an * d + b; if (Math.abs(d) < 1e-300) d = 1e-300; c = b + an / c; if (Math.abs(c) < 1e-300) c = 1e-300; d = 1 / d; const de = d * c; h *= de; if (Math.abs(de - 1) < 1e-16) break; }
    return Math.exp(-z + a * Math.log(z) - lgamma(a)) * h;
  }
  function test(x, name, edges, minExp) {
    const [fit, cdf, k, ll] = MODELS[name], p = fit(x), tops = cells(x, name, edges, minExp), n = x.length, rows = []; let lo = 0, chi = 0;
    for (const t of tops) {
      const obs = x.filter(v => v > lo && (t === Infinity || v <= t)).length, a = lo > 0 ? lo + 0.5 : 0, b = t === Infinity ? Infinity : t + 0.5;
      const prob = (b === Infinity ? 1 : cdf(b, p)) - cdf(a, p), e = n * prob; chi += (obs - e) ** 2 / e;
      rows.push({ from: lo + 1, to: t === Infinity ? null : t, observed: obs, expected: e }); lo = t;
    }
    const df = tops.length - 1 - k, L = ll(x, p);
    return { params: p, loglik: L, aic: 2 * k - 2 * L, cells: rows, chi2: chi, df, p_value: df > 0 ? chi2sf(chi, df) : null, k };
  }
  function gaps(r, th) { const ev = []; r.forEach((v, i) => { if (v <= -th) ev.push(i); }); const g = []; for (let i = 1; i < ev.length; i++) g.push(ev[i] - ev[i - 1]); return [g, ev]; }
  return { test, gaps, chi2sf, MODELS, expCdf, lnCdf, wbCdf };
})();
if (typeof module !== "undefined") module.exports = MLE;
