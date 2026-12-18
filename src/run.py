"""Times between market drops: maximum-likelihood fits and χ² goodness of fit.

    python src/run.py   # data/raw/ comes from src/fetch.py (the same ten-year download as project 81)
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd

import mle as M

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs"
START = "2016-01-04"
THRESH = 0.02
THRESHOLDS = [0.01, 0.015, 0.02, 0.025]
STOCKS = ["EC", "CIB", "TSLA", "NVDA", "PBR", "MELI", "INTC", "VALE"]
MIN_COVER = 0.6


def load():
    px = pd.read_csv(ROOT / "data" / "raw" / "daily_close.csv", index_col=0, parse_dates=True)
    info = json.loads((ROOT / "data" / "raw" / "info.json").read_text(encoding="utf-8"))
    stocks = [c for c in px.columns if info.get(c, {}).get("sector") not in ("Commodity", "Currency") and px[c].notna().sum() > 2400]
    lr = pd.concat({c: np.log(px[c].dropna()).diff() for c in stocks}, axis=1, sort=True)   # each stock on its own calendar
    lr = lr.where(lr.abs() < 0.5)
    lr = lr[lr.index >= pd.Timestamp(START)]
    cover = lr.notna().mean(axis=1)
    idx = np.expm1(lr[cover >= MIN_COVER].mean(axis=1))        # equal-weighted universe index, days most markets traded
    series = {"universe": idx}
    for s in STOCKS:
        r = (px[s] / px[s].shift(1) - 1).dropna()
        series[s] = r[r.index >= pd.Timestamp(START)]
    names = {"universe": f"My universe ({len(stocks)} stocks, equal weight)", **{s: info[s]["name"] for s in STOCKS}}
    return series, names, len(stocks)


def analyse(r, th):
    ev = np.flatnonzero(r.to_numpy() <= -th)
    g = M.gaps(ev).astype(float)
    out = {"days": len(r), "events": len(ev), "gaps": len(g), "mean_gap": float(g.mean()), "median_gap": float(np.median(g)), "share_next_day": float((g == 1).mean())}
    for name in M.MODELS:
        out[name] = M.chi2_test(g, name)
    return out, g, ev


def main():
    series, names, n_universe = load()
    m = {"start": START, "threshold": THRESH, "n_universe": n_universe, "names": names}
    main_r = series["universe"]
    res, g, ev = analyse(main_r, THRESH)
    m["main"] = res
    m["first_day"], m["last_day"] = str(main_r.index[0].date()), str(main_r.index[-1].date())
    m["event_dates"] = [str(main_r.index[i].date()) for i in ev]
    # memorylessness check on the observed gaps
    s, t = 10, 10
    m["memory"] = {"s": s, "t": t, "p_gt_t": float((g > t).mean()), "p_gt_s_plus_t_given_gt_s": float((g > s + t).sum() / (g > s).sum()),
                   "exp_theory": math.exp(-res["exponential"]["params"]["lam"] * t)}
    m["thresholds"] = {}
    for th in THRESHOLDS:
        r_, _, _ = analyse(main_r, th)
        m["thresholds"][str(th)] = {"events": r_["events"], "mean_gap": r_["mean_gap"], **{k: {"p": r_[k]["p_value"], "chi2": r_[k]["chi2"], "df": r_[k]["df"], "aic": r_[k]["aic"]} for k in M.MODELS},
                                    "weibull_k": r_["weibull"]["params"]["k"]}
    m["stocks"] = {}
    for s_ in STOCKS:
        r_, _, _ = analyse(series[s_], 0.05 if s_ in ("TSLA", "NVDA", "MELI") else 0.03)
        m["stocks"][s_] = {"threshold": 0.05 if s_ in ("TSLA", "NVDA", "MELI") else 0.03, "events": r_["events"], "mean_gap": r_["mean_gap"],
                           **{k: {"p": r_[k]["p_value"], "aic": r_[k]["aic"]} for k in M.MODELS}, "weibull_k": r_["weibull"]["params"]["k"]}
    # log-likelihood profiles for the charts
    lam = res["exponential"]["params"]["lam"]
    lams = np.linspace(lam * 0.4, lam * 2.0, 200)
    mu, sg = res["lognormal"]["params"]["mu"], res["lognormal"]["params"]["sigma"]
    mus, sgs = np.linspace(mu - 0.8, mu + 0.8, 81), np.linspace(sg * 0.6, sg * 1.6, 81)
    chart = {"gaps": g.tolist(), "lams": lams.tolist(), "ll_exp": [M.exp_loglik(g, l_) for l_ in lams],
             "mus": mus.tolist(), "sgs": sgs.tolist(), "ll_ln": [[M.lnorm_loglik(g, a, b) for a in mus] for b in sgs],
             "index_dates": [d.strftime("%Y-%m-%d") for d in main_r.index], "index_r": main_r.tolist()}
    OUT.mkdir(exist_ok=True)
    (OUT / "metrics.json").write_text(json.dumps(m, indent=1, default=float))
    (OUT / "chart_data.json").write_text(json.dumps(chart))
    app = {"names": names, "series": {k: {"dates": [d.strftime("%Y-%m-%d") for d in v.index], "r": np.round(v.to_numpy(), 6).tolist()} for k, v in series.items()},
           "edges": M.EDGES, "min_expected": M.MIN_EXPECTED}
    (OUT / "app_data.json").write_text(json.dumps(app, separators=(",", ":")))
    par = {"cases": []}
    for k in ("universe", "EC", "TSLA", "INTC"):
        r_ = np.array(app["series"][k]["r"])
        for th in (0.015, 0.02, 0.03, 0.05):
            ev_ = np.flatnonzero(r_ <= -th)
            if len(ev_) < 25:
                continue
            g_ = M.gaps(ev_).astype(float)
            par["cases"].append({"series": k, "th": th, "n": len(g_),
                                 **{n: {"params": (t_ := M.chi2_test(g_, n))["params"], "chi2": t_["chi2"], "p": t_["p_value"], "ll": t_["loglik"], "cells": len(t_["cells"])} for n in M.MODELS}})
    (OUT / "parity.json").write_text(json.dumps(par, default=float))
    build_app(app)
    return m


def build_app(app):
    html = (ROOT / "app" / "index.html").read_text(encoding="utf-8")
    js = (ROOT / "app" / "mle.js").read_text(encoding="utf-8")
    html = html.replace("/*MLE_JS*/", js).replace("/*APP_DATA*/", "const DATA = " + json.dumps(app, separators=(",", ":")) + ";")
    (OUT / "mle_calibrator.html").write_text(html, encoding="utf-8")


if __name__ == "__main__":
    m = main()
    r = m["main"]
    print(m["first_day"], m["last_day"], r["days"], r["events"], r["mean_gap"], r["median_gap"], r["share_next_day"])
    for k in M.MODELS:
        print(k, r[k]["params"], round(r[k]["loglik"], 2), round(r[k]["aic"], 2), round(r[k]["chi2"], 2), r[k]["df"], r[k]["p_value"])
        print("   ", [(c["from"], c["to"], c["observed"], round(c["expected"], 2)) for c in r[k]["cells"]])
    print(m["memory"])
    for th, v in m["thresholds"].items(): print(th, v["events"], round(v["mean_gap"], 1), {k: (round(v[k]["p"], 4), round(v[k]["aic"], 1)) for k in M.MODELS}, round(v["weibull_k"], 3))
    for s, v in m["stocks"].items(): print(s, v["threshold"], v["events"], round(v["mean_gap"], 1), {k: (round(v[k]["p"], 4) if v[k]["p"] is not None else None, round(v[k]["aic"], 1)) for k in M.MODELS}, round(v["weibull_k"], 3))
