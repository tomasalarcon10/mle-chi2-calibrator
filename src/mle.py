"""Maximum-likelihood fits for waiting times (exponential, lognormal, Weibull) and the Pearson χ² goodness-of-fit test.
Everything is written out by hand (no scipy fitting) so the browser twin can follow the same steps."""
from __future__ import annotations

import math

import numpy as np

EDGES = [1, 2, 3, 5, 8, 12, 18, 27, 40, 60, 90, 135, 200, 300, 450]   # upper ends (inclusive) of candidate cells, in trading days
MIN_EXPECTED = 5.0


def gaps(dates_idx):
    """Trading days between consecutive events (1 = the next day)."""
    return np.diff(np.asarray(dates_idx))


# exponential ------------------------------------------------------------------------------------------
def exp_fit(x):
    return {"lam": 1 / np.mean(x)}


def exp_loglik(x, lam):
    return len(x) * math.log(lam) - lam * float(np.sum(x))


def exp_cdf(t, p):
    return 1 - math.exp(-p["lam"] * t) if t > 0 else 0.0


# lognormal --------------------------------------------------------------------------------------------
def lnorm_fit(x):
    lx = np.log(x)
    mu = float(lx.mean())
    return {"mu": mu, "sigma": float(math.sqrt(((lx - mu) ** 2).mean()))}   # MLE divides by n


def lnorm_loglik(x, mu, sigma):
    lx = np.log(x)
    return float(-lx.sum() - len(x) / 2 * math.log(2 * math.pi * sigma ** 2) - ((lx - mu) ** 2).sum() / (2 * sigma ** 2))


def lnorm_cdf(t, p):
    return 0.5 * math.erfc(-(math.log(t) - p["mu"]) / (p["sigma"] * math.sqrt(2))) if t > 0 else 0.0


# Weibull ----------------------------------------------------------------------------------------------
def weib_fit(x, lo=0.05, hi=20.0, it=200):
    """Shape k solves 1/k + mean(ln x) − Σ x^k ln x / Σ x^k = 0 (bisection); then scale = (mean x^k)^(1/k)."""
    x = np.asarray(x, float)
    lx = np.log(x)
    ml = lx.mean()

    def g(k):
        xk = x ** k
        return 1 / k + ml - (xk * lx).sum() / xk.sum()
    for _ in range(it):
        mid = (lo + hi) / 2
        if g(mid) > 0:
            lo = mid
        else:
            hi = mid
    k = (lo + hi) / 2
    return {"k": k, "scale": float(np.mean(x ** k) ** (1 / k))}


def weib_loglik(x, k, scale):
    x = np.asarray(x, float)
    return float(len(x) * (math.log(k) - k * math.log(scale)) + (k - 1) * np.log(x).sum() - ((x / scale) ** k).sum())


def weib_cdf(t, p):
    return 1 - math.exp(-((t / p["scale"]) ** p["k"])) if t > 0 else 0.0


MODELS = {"exponential": (exp_fit, exp_cdf, 1), "lognormal": (lnorm_fit, lnorm_cdf, 2), "weibull": (weib_fit, weib_cdf, 2)}


def loglik(name, x, p):
    return {"exponential": lambda: exp_loglik(x, p["lam"]), "lognormal": lambda: lnorm_loglik(x, p["mu"], p["sigma"]),
            "weibull": lambda: weib_loglik(x, p["k"], p["scale"])}[name]()


# χ² ---------------------------------------------------------------------------------------------------
def cells(x, name="exponential"):
    """Cells (upper ends, inclusive; the last is open) merged until the fitted model expects at least 5 per cell.
    Gaps are whole days, so a cell 'a+1..b' covers (a + 0.5, b + 0.5] of the continuous model; the first cell starts at 0."""
    n = len(x)
    fit, cdf, _ = MODELS[name]
    p = fit(x)
    tops = [e for e in EDGES if e < max(x)] + [math.inf]
    out, acc, lo = [], 0.0, 0.0
    for t in tops:
        hi = t + 0.5 if t != math.inf else math.inf
        acc += n * ((1.0 if hi == math.inf else cdf(hi, p)) - cdf(lo, p))
        lo = hi
        if acc >= MIN_EXPECTED:
            out.append(t)
            acc = 0.0
    if acc > 0:                       # leftover tail joins the last cell
        if out:
            out[-1] = math.inf
        else:
            out = [math.inf]
    if out[-1] != math.inf:
        out[-1] = math.inf
    return out


def chi2_sf(x, df):
    """P(χ²_df > x) through the regularized upper incomplete gamma Q(df/2, x/2)."""
    a, z = df / 2, x / 2
    if z <= 0:
        return 1.0
    if z < a + 1:                     # series for P
        s = term = 1 / a
        ap = a
        for _ in range(1000):
            ap += 1
            term *= z / ap
            s += term
            if abs(term) < abs(s) * 1e-16:
                break
        return 1 - s * math.exp(-z + a * math.log(z) - math.lgamma(a))
    b, c, d = z + 1 - a, 1e300, 1 / (z + 1 - a)   # continued fraction for Q
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        de = d * c
        h *= de
        if abs(de - 1) < 1e-16:
            break
    return math.exp(-z + a * math.log(z) - math.lgamma(a)) * h


def chi2_test(x, name, tops=None):
    x = np.asarray(x, float)
    fit, cdf, k = MODELS[name]
    p = fit(x)
    tops = tops or cells(x, name)
    n = len(x)
    rows, lo_int, chi = [], 0, 0.0
    for t in tops:
        obs = int(((x > lo_int) & (x <= t)).sum()) if t != math.inf else int((x > lo_int).sum())
        a, b = (lo_int + 0.5 if lo_int > 0 else 0.0), (t + 0.5 if t != math.inf else math.inf)   # the first cell starts at 0 so the cells cover the whole model
        prob = (1.0 if b == math.inf else cdf(b, p)) - cdf(a, p)
        exp_ = n * prob
        chi += (obs - exp_) ** 2 / exp_
        rows.append({"from": lo_int + 1, "to": None if t == math.inf else int(t), "observed": obs, "prob": prob, "expected": exp_})
        lo_int = t
    df = len(tops) - 1 - k
    return {"params": p, "loglik": loglik(name, x, p), "aic": 2 * k - 2 * loglik(name, x, p), "cells": rows, "chi2": chi, "df": df,
            "p_value": chi2_sf(chi, df) if df > 0 else None, "k": k}
