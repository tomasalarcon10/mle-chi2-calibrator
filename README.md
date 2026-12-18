# How Long Between Market Drops? A Maximum-Likelihood Calibrator with χ² Goodness of Fit

**How do you estimate λ, μ and σ for the time between market drops, and how do you check whether the data really follow that distribution?** This project fits three models by maximum likelihood (MLE), deriving ln L(θ) for each, to the waiting times between days when my stock universe fell 2% or more:
- exponential (λ), the memoryless model behind Poisson arrivals;
- lognormal (μ, σ);
- Weibull (shape k, scale).

Each fit is then tested with Pearson's χ² goodness-of-fit test. Two Spanish Excel workbooks in `excel/` derive ln L step by step and rebuild every observed-vs-expected table with native formulas (DISTR.EXP.N, DISTR.LOGNORM, DISTR.WEIBULL, DISTR.CHICUAD.CD).

All numbers come from `outputs/metrics.json`.

![Lognormal log-likelihood](outputs/charts/loglik_lognormal_3d.png)

## Answer

**Data.**
- The index is an equal-weight average of the 76 stocks in my 85-company universe that have ten years of daily prices. Each stock's return is in its own currency and on its own trading calendar.
- The index runs from January 2016 to December 2026.
- A "drop" is a day the index fell 2% or more. There were 74, so 73 waiting times, measured in trading days.

1. **The estimators.** Each comes from setting d ln L/dθ = 0.
   - Exponential: ln L(λ) = n ln λ − λΣx, so λ̂ = n/Σx = 0.0267, one drop every 37.5 trading days on average.
   - Lognormal: μ̂ = mean of ln x = 2.308 and σ̂ = 1.690, with σ̂² dividing by n, not n − 1.
   - Weibull: no closed form. The shape solves 1/k + mean(ln x) − Σxᵏ ln x / Σxᵏ = 0, found by bisection: k̂ = 0.61, scale 23.8.
2. **The exponential is rejected: drops are not Poisson.**
   - It expects 6.5 waiting times of 1 to 3 days; there were 25.
   - χ² = 71.6 with 7 degrees of freedom, p ≈ 7×10⁻¹³.
   - It also fails at every drop size tested (1%, 1.5%, 2% and 2.5%).
   - Memorylessness fails too: of the waits that had already lasted 10 days, 81% lasted 10 more, against 42% of all waits.
   - Drops cluster. After a bad day the next one tends to come soon (16% the very next day), and after a calm spell calm tends to continue.
3. **The lognormal is the model to use.**
   - It has the highest likelihood (AIC 624.7, against 636.2 for the Weibull and 677.1 for the exponential).
   - It is not rejected at 5%: χ² = 10.79 with 7 degrees of freedom, p = 0.148.
   - It also passes at 1% and 1.5% drops, though not at 2.5%, where only 43 drops remain.
   - The Weibull's shape k̂ = 0.61 < 1 confirms the clustering: the hazard of a new drop is highest right after one. The Weibull is still rejected narrowly (p = 0.049).
4. **Single stocks differ.**
   - Tesla's 5% drops (k̂ = 1.04) and Vale's 3% drops look exponential: the exponential is not rejected.
   - NVIDIA, MercadoLibre and Intel cluster like the index.
   - Every result is in `metrics.json` and the app.

![Drops](outputs/charts/drops_timeline.png)

![Observed vs expected](outputs/charts/observed_vs_expected.png)

![Exponential log-likelihood](outputs/charts/loglik_exponential.png)

![P-values by threshold](outputs/charts/pvalues_by_threshold.png)

## Method

- **The χ² test.**
  - The waiting times are whole trading days, so a cell "a to b days" covers (a − 0.5, b + 0.5] of the continuous model, and the first cell starts at 0 so the cells cover the whole model.
  - Cells are merged until the fitted model expects at least 5 waiting times in each, and the degrees of freedom are cells − 1 − estimated parameters.
- **Comparing models.** AIC = 2k − 2 ln L ranks the models, penalizing extra parameters.
- **Written by hand.** The fitting and the χ² survival function are written out (series and continued fraction for the incomplete gamma), so the browser twin follows exactly the same steps. The tests check them against scipy.

## Excel workbooks (Spanish, `excel/`)

- **`84_Teoria_EMV_Chi2.xlsx`**, the theory:
  - the derivation of ln L(θ) for the exponential and the lognormal on an 8-point example: likelihood, log, derivative, setting it to zero, second derivative, and why the Weibull needs Solver. It checks that ln L summed point by point equals the closed form and that the derivative is 0 at the estimate;
  - the χ² recipe;
  - the exam traps: σ̂ divides by n, DISTR.EXP.N takes λ, subtracting parameters from the degrees of freedom, the right tail, whole-day data, "not rejected" is not "accepted", PRUEBA.CHICUAD not subtracting parameters;
  - a phrase translator and the Spanish functions.
- **`84_Esqueleto_Calibrador.xlsx`**, the worked model:
  - the 73 waiting times with their dates;
  - all estimators, ln L and AIC as formulas, with each derivative checked to be 0;
  - the profile of ln L(λ) with its 95% likelihood interval;
  - three observed-vs-expected tables (COUNTIFS and DISTR.EXP.N, DISTR.LOGNORM and DISTR.WEIBULL differences) with χ², degrees of freedom, p-value, critical value and decision;
  - the drop-size table and six exam-style exercises with answers.

## App

`outputs/mle_calibrator.html` lets you pick the universe index or one of eight stocks (Ecopetrol, Bancolombia, Tesla, NVIDIA, Petrobras, MercadoLibre, Intel, Vale) and any drop size from 0.5% to 8%. It refits the three models in the browser and shows:
- their estimates, ln L, AIC, χ² and p-values;
- the observed-vs-expected table and the histogram of waiting times with the three fits.

## Checks

- **`tests/test_mle.py` (pytest, 6 tests):**
  - the closed forms are the maximum and match scipy's lognormal fit;
  - the Weibull bisection matches a numerical optimizer;
  - the χ² survival function matches scipy, and the cells cover every observation with expected counts of at least 5;
  - on simulated exponential data the test rejects about 5% of the time;
  - the recalculated Excel workbook matches Python;
  - the README's numbers match `metrics.json`.
- **`tests/parity_test.js` (Node and Playwright).** The JavaScript twin (`app/mle.js`) reproduces Python on 14 cases × 3 models (relative gap 3e-14, the same cells). The page shows the same counts.

## Limitations

- **The index.** An equal-weight average across markets and currencies smooths country-specific drops. A single market index would give fewer but sharper events.
- **Exploration.** Several models and thresholds are tested on the same data, so one p-value near 5% should not carry much weight.
- **Independent waits.** The χ² test treats waiting times as independent. Clustering means consecutive waits are correlated, which the lognormal captures in shape but not in sequence (a Hawkes process would).

## Development process and use of AI

I chose the question, the event definition and the models, and decided what the workbooks should drill for the course's exams. I built the project with Claude (Anthropic) as a coding assistant. It helped write the likelihoods, the χ² test, the browser twin, the workbooks, the charts and this README. I ran the data download on my own computer. Every number here is produced by the code and checked by the tests.

## Run

```bash
pip install -r requirements.txt
python src/fetch.py       # data/raw/ from Yahoo Finance (same download as project 81)
python src/run.py         # outputs/metrics.json and the app
python src/excel.py       # excel/*.xlsx
python src/charts.py
pytest -q
```

## Sources

- Price data: Yahoo Finance, through the `yfinance` package.
- Pearson, K. (1900). On the criterion that a given system of deviations from the probable... *Philosophical Magazine*, 50(302), 157-175.
- Akaike, H. (1974). A new look at the statistical model identification. *IEEE Transactions on Automatic Control*, 19(6), 716-723.
