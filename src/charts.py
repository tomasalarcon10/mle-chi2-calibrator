"""Charts for the MLE calibrator: outputs/charts/*.png and *.html."""
import json
import sys
from pathlib import Path

import numpy as np
import plotly.graph_objects as go

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mle as M  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "outputs" / "charts"
INK, MUTED, GRID = "#1F2430", "#5B6475", "#E3E7EE"
TEAL, ORANGE, RED, LIGHT = "#00798C", "#D9822B", "#B3412E", "#7FB8C2"


def style(fig, title, subtitle=None, h=500, w=1000):
    t = f"<b>{title}</b>" + (f"<br><span style='font-size:13px;color:{MUTED}'>{subtitle}</span>" if subtitle else "")
    fig.update_layout(title=dict(text=t, x=0.01, xanchor="left", y=0.96), font=dict(family="Calibri, Carlito, Arial", size=14, color=INK),
                      paper_bgcolor="white", plot_bgcolor="white", height=h, width=w, margin=dict(l=70, r=30, t=100, b=60))
    fig.update_xaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor="#9AA3B2", linecolor=GRID)
    return fig


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.write_html(OUT / f"{name}.html", include_plotlyjs="cdn")
    fig.write_image(OUT / f"{name}.png", scale=2)


import math  # noqa: E402

from plotly.subplots import make_subplots  # noqa: E402

COL = {"exponential": ORANGE, "lognormal": TEAL, "weibull": INK}
NAME = {"exponential": "Exponential", "lognormal": "Lognormal", "weibull": "Weibull"}


def timeline(m, d):
    r = np.array(d["index_r"]) * 100
    ev = set(m["event_dates"])
    xs = [x for x in d["index_dates"] if x in ev]
    ys = [r[i] for i, x in enumerate(d["index_dates"]) if x in ev]
    fig = go.Figure([go.Scatter(x=d["index_dates"], y=r, mode="lines", line=dict(color="#9AA3B2", width=1), name="Daily return"),
                     go.Scatter(x=xs, y=ys, mode="markers", marker=dict(color=RED, size=7), name=f"Falls of {m['threshold'] * 100:.0f}% or more")])
    fig.update_yaxes(title="Daily return of the equal-weight index (%)"); fig.update_layout(legend=dict(orientation="h", y=-0.12))
    r_ = m["main"]
    style(fig, f"{r_['events']} days with a fall of 2% or more in ten years, and {r_['share_next_day'] * 100:.0f}% of them came the day after another",
          f"Equal-weight index of the {m['n_universe']} stocks in my universe with ten years of data, each in its own currency, {m['first_day']} to {m['last_day']}", h=520)
    save(fig, "drops_timeline")


def obs_exp(m):
    fig = make_subplots(rows=1, cols=3, subplot_titles=[f"{NAME[k]}: χ² = {m['main'][k]['chi2']:.1f}, df {m['main'][k]['df']}, p = {m['main'][k]['p_value']:.1e}" for k in M.MODELS], horizontal_spacing=0.06)
    for j, k in enumerate(M.MODELS):
        c = m["main"][k]["cells"]
        lab = [f"{x['from']}{'+' if x['to'] is None else ('' if x['to'] == x['from'] else '–' + str(x['to']))}" for x in c]
        fig.add_trace(go.Bar(x=lab, y=[x["observed"] for x in c], marker_color="#C9CFDA", name="Observed", showlegend=j == 0), 1, j + 1)
        fig.add_trace(go.Scatter(x=lab, y=[x["expected"] for x in c], mode="lines+markers", line=dict(color=COL[k], width=2.5), name="Expected", showlegend=False), 1, j + 1)
        fig.update_xaxes(title="Gap (trading days)", row=1, col=j + 1, tickangle=-45)
    fig.update_yaxes(title="Gaps", row=1, col=1)
    e = m["main"]["exponential"]["cells"][0]
    style(fig, f"The exponential expects {e['expected']:.1f} gaps of 1-3 days; there were {e['observed']}. Drops cluster, so arrivals are not Poisson",
          f"Observed vs expected counts with cells merged until each expects at least 5 gaps. Only the lognormal is not rejected at 5% (p = {m['main']['lognormal']['p_value']:.2f})", h=520, w=1450)
    save(fig, "observed_vs_expected")


def profile(m, d):
    lams, ll = np.array(d["lams"]), np.array(d["ll_exp"])
    lam = m["main"]["exponential"]["params"]["lam"]
    top = ll.max()
    inside = lams[ll >= top - 1.92]
    fig = go.Figure(go.Scatter(x=lams, y=ll, mode="lines", line=dict(color=ORANGE, width=2.5), name="ln L(λ)"))
    fig.add_vline(x=lam, line=dict(color=INK, dash="dash"), annotation_text=f"λ̂ = 1/x̄ = {lam:.4f}", annotation_position="top right")
    fig.add_hline(y=top - 1.92, line=dict(color=MUTED, dash="dot"), annotation_text="ln L(λ̂) − 1.92 → 95% interval", annotation_position="bottom left")
    fig.add_vrect(x0=inside.min(), x1=inside.max(), fillcolor=ORANGE, opacity=0.08, line_width=0)
    fig.update_xaxes(title="λ (drops per trading day)"); fig.update_yaxes(title="Log-likelihood")
    style(fig, f"ln L(λ) = n ln λ − λ Σx peaks at λ̂ = {lam:.4f}: one drop every {1 / lam:.1f} trading days",
          f"Setting d ln L/dλ = n/λ − Σx = 0 gives λ̂ = n/Σx. Likelihood interval (95%): {inside.min():.4f} to {inside.max():.4f}")
    save(fig, "loglik_exponential")


def surface3d(m, d):
    mu, sg = m["main"]["lognormal"]["params"]["mu"], m["main"]["lognormal"]["params"]["sigma"]
    z = np.array(d["ll_ln"])
    fig = go.Figure(go.Surface(x=d["mus"], y=d["sgs"], z=z, colorscale=[[0, "#F6F7F9"], [0.6, LIGHT], [1, TEAL]], colorbar=dict(title="ln L", len=0.6)))
    fig.add_trace(go.Scatter3d(x=[mu], y=[sg], z=[m["main"]["lognormal"]["loglik"]], mode="markers", marker=dict(size=7, color=RED)))
    fig.update_layout(scene=dict(xaxis_title="μ", yaxis_title="σ", zaxis_title="ln L(μ, σ)", camera=dict(eye=dict(x=1.6, y=-1.5, z=0.9))), showlegend=False)
    style(fig, f"The lognormal likelihood has one peak, at μ̂ = {mu:.3f} and σ̂ = {sg:.3f}",
          "μ̂ is the mean of ln x and σ̂² the mean squared deviation of ln x (divided by n, not n − 1): both come from setting the two partial derivatives to zero", h=660, w=1000)
    save(fig, "loglik_lognormal_3d")


def thresholds(m):
    th = list(m["thresholds"])
    x = [f"{float(t) * 100:g}%" for t in th]
    fig = go.Figure([go.Scatter(x=x, y=[max(m["thresholds"][t][k]["p"], 1e-16) for t in th], mode="lines+markers", line=dict(color=COL[k], width=2.5), marker=dict(size=10), name=NAME[k]) for k in M.MODELS])
    fig.add_hline(y=0.05, line=dict(color=RED, dash="dash"), annotation_text="5% significance", annotation_position="bottom right")
    fig.update_yaxes(type="log", title="χ² p-value (floored at 1e-16)", exponentformat="power", dtick=2); fig.update_xaxes(title="Size of the daily fall that counts as a drop")
    fig.update_layout(legend=dict(x=0.02, y=0.98))
    ks = [m["thresholds"][t]["weibull_k"] for t in th]
    ok = [f"{float(t) * 100:g}%" for t in th if m["thresholds"][t]["lognormal"]["p"] >= 0.05]
    style(fig, f"The exponential is rejected at every drop size; the lognormal is not rejected at {', '.join(ok)}",
          f"Weibull shape k̂ falls from {ks[0]:.2f} to {ks[-1]:.2f} as drops get bigger (k < 1 means the risk of a new drop is highest right after one)")
    save(fig, "pvalues_by_threshold")


if __name__ == "__main__":
    m = json.loads((ROOT / "outputs" / "metrics.json").read_text())
    d = json.loads((ROOT / "outputs" / "chart_data.json").read_text())
    timeline(m, d); obs_exp(m); profile(m, d); surface3d(m, d); thresholds(m)
    print("charts done")
