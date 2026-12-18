import json
import math
import sys
from pathlib import Path

import numpy as np
from openpyxl import load_workbook
from scipy import optimize, stats

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import mle as M  # noqa: E402

X = np.ceil(np.random.default_rng(0).weibull(0.7, 400) * 20)


def test_closed_forms_are_the_maximum():
    lam = M.exp_fit(X)["lam"]
    assert all(M.exp_loglik(X, lam) > M.exp_loglik(X, lam * f) for f in (0.9, 1.1))
    p = M.lnorm_fit(X)
    s, loc, sc = stats.lognorm.fit(X, floc=0)
    assert abs(p["sigma"] - s) < 1e-9 and abs(p["mu"] - math.log(sc)) < 1e-9
    assert abs(M.lnorm_loglik(X, p["mu"], p["sigma"]) - stats.lognorm.logpdf(X, s, scale=sc).sum()) < 1e-8


def test_weibull_bisection_matches_numerical_optimum():
    w = M.weib_fit(X)
    res = optimize.minimize(lambda t: -M.weib_loglik(X, math.exp(t[0]), math.exp(t[1])), [0, 3], method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 5000})
    assert abs(w["k"] - math.exp(res.x[0])) < 1e-4 and abs(w["scale"] - math.exp(res.x[1])) < 1e-2
    assert abs(M.weib_loglik(X, w["k"], w["scale"]) - stats.weibull_min.logpdf(X, w["k"], scale=w["scale"]).sum()) < 1e-8


def test_chi2_sf_and_cells():
    for x, df in ((3.2, 1), (14.25, 7), (87.4, 7), (0.5, 3)):
        assert abs(M.chi2_sf(x, df) - stats.chi2.sf(x, df)) < 1e-12 * max(1, 1 / stats.chi2.sf(x, df)) * stats.chi2.sf(x, df) + 1e-15
    for name in M.MODELS:
        t = M.chi2_test(X, name)
        assert sum(c["observed"] for c in t["cells"]) == len(X) and abs(sum(c["expected"] for c in t["cells"]) - len(X)) < 1e-9
        assert all(c["expected"] >= 5 for c in t["cells"][:-1])
        assert t["df"] == len(t["cells"]) - 1 - t["k"]


def test_chi2_does_not_reject_true_model_too_often():
    rng = np.random.default_rng(3)
    rej = sum(M.chi2_test(np.ceil(rng.exponential(30, 200)), "exponential")["p_value"] < 0.05 for _ in range(200))
    assert rej <= 25          # about 5% of 200 expected; generous bound for rounding to whole days


def test_excel_matches_python():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    wb = load_workbook(ROOT / "excel" / "84_Esqueleto_Calibrador.xlsx", data_only=True)
    e = wb["EMV"]
    assert abs(e["B7"].value - m["main"]["exponential"]["params"]["lam"]) < 1e-12 and abs(e["B9"].value - m["main"]["lognormal"]["params"]["sigma"]) < 1e-12
    for r, k in ((14, "exponential"), (15, "lognormal"), (16, "weibull")):
        assert abs(e[f"C{r}"].value - m["main"][k]["loglik"]) < 1e-8
    for k, s in (("exponential", "Chi2_Exponencial"), ("lognormal", "Chi2_Lognormal"), ("weibull", "Chi2_Weibull")):
        assert abs(wb[s]["I8"].value - m["main"][k]["chi2"]) < 1e-8 and abs(wb[s]["I11"].value - m["main"][k]["p_value"]) < 1e-9


def test_readme_numbers_match_metrics():
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    readme = (ROOT / "README.md").read_text()
    r = m["main"]
    c0 = r["exponential"]["cells"][0]
    for x in (str(r["events"]), f"{r['mean_gap']:.1f}", f"{r['exponential']['params']['lam']:.4f}", f"{r['exponential']['chi2']:.1f}", f"{r['lognormal']['chi2']:.2f}",
              f"{r['lognormal']['p_value']:.3f}", f"{r['weibull']['params']['k']:.2f}", f"{r['lognormal']['params']['mu']:.3f}", f"{r['lognormal']['params']['sigma']:.3f}",
              f"{c0['expected']:.1f}", f"{r['lognormal']['aic']:.1f}", f"{r['exponential']['aic']:.1f}", f"{m['memory']['p_gt_s_plus_t_given_gt_s'] * 100:.0f}%"):
        assert x in readme, x
