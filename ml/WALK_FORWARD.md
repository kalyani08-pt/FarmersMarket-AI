# Pune rolling-origin experiment

Run `python ml/walk_pune.py` and `python ml/test_walk_pune.py` from the repository root with NumPy, pandas and scikit-learn (local run 1.7.2). The checked-in CSV at e95269e and its provenance in PUNE.md define this snapshot. No API credentials are needed. Only walk_results.json is regenerated. The deployed model and its report remain unchanged.

Each calendar month, refit using only labels observed before the first of that month. Forecast after the origin price is known. Match exact calendar horizons and omit unavailable labels. Drop cross-period targets. Use November 2024–February 2025 for selection by MAE, March–June 2025 for the 90th percentile absolute error radius and July 2025–20 April 2026 for retrospective comparison. The original test period informed the investigation, so this comparison is exploratory. Historical observations may be revised and publication timestamps were unavailable.

Seven observations fell outside one third to three times the previous 28-day median. This flags unusual prices without assuming they are mistakes. Replace only those predictor inputs with the prior median. Keep raw outcomes and the persistence baseline. Compare persistence, guarded current price, weekly median, relative ridge regression on log price changes and Extra Trees. Inputs include trailing medians, volatility, trend and annual sine/cosine terms. See walk_results.json for flagged dates, validation errors, MAE, RMSE, R² and interval coverage.

| Crop | Days | Matched | Deployed MAE | Persistence MAE | Selected MAE | Selected method |
|---|---:|---:|---:|---:|---:|---|
| Onion | 7 | 78 | 416.03 | 416.03 | 214.17 | Relative ridge |
| Onion | 30 | 54 | 1371.17 | 457.41 | 973.28 | Extra trees |
| Potato | 7 | 66 | 552.27 | 552.27 | 552.27 | Persistence |
| Potato | 30 | 44 | 1008.06 | 465.91 | 465.91 | Persistence |
| Tomato | 7 | 88 | 485.73 | 426.70 | 408.40 | Relative ridge |
| Tomato | 30 | 55 | 1038.39 | 794.55 | 732.19 | Relative ridge |

All errors are INR per quintal. On the November–December 2026 snapshot through 16 December, only nine matched 7-day origins per crop were available after warm-up. Onion MAE was 311.42 versus 333.33 for persistence, potato tied at 111.11, and tomato lost at 203.82 versus 150.00. There were no eligible 30-day pairs after the long gap. The recent sample was already visible during development. Overlapping dates limit independence.

Keep the experiment offline. The 30-day onion interval covered only about 19% of outcomes. Record forecasts before new prices arrive and collect a fresh evaluation period before promoting any model.

## Median blend follow-up

This retrospective experiment uses the same Pune snapshot (CSV blob 12e4661), dates and monthly refits as above. The evaluation period was already visible during design. These are exploratory comparisons, not independent confirmation.

For each origin take the median of the guarded current price, trailing weekly median and relative ridge prediction. Keep all actual target prices. Estimate a symmetric range from the upper empirical 90th percentile of the last 60 absolute errors with target dates strictly before the origin (minimum 20). A 120-day window left gaps, so this study uses observation counts. The range can become stale after market gaps.

### July 2025 to 20 April 2026

Errors and average range radii are in INR per quintal. Previous refers to the original walk-forward validation winner for each row. Coverage is measured, not guaranteed.

| Crop and days | Pairs | Last MAE | Previous MAE | Blend MAE | Blend RMSE | Blend R² | Coverage | Mean radius |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Onion 7 | 78 | 416.03 | 214.17 | 186.41 | 1112.51 | 0.021 | 97.4% | 180.77 |
| Onion 30 | 54 | 457.41 | 973.28 | 123.68 | 149.94 | -0.721 | 98.1% | 331.13 |
| Potato 7 | 66 | 552.27 | 552.27 | 331.16 | 1766.91 | 0.015 | 80.3% | 219.05 |
| Potato 30 | 44 | 465.91 | 465.91 | 145.21 | 200.40 | 0.069 | 81.8% | 252.27 |
| Tomato 7 | 88 | 426.70 | 408.40 | 408.76 | 599.39 | 0.062 | 87.5% | 1015.30 |
| Tomato 30 | 55 | 794.55 | 732.19 | 768.47 | 912.91 | -1.423 | 81.8% | 1305.97 |

### Sensitivity to unusual starting prices

Exclude only origins flagged by the existing factor-of-three check against the prior 28-day median. Future outcomes are never screened. The full results above remain primary.

| Crop and days | Pairs | Last MAE | Blend MAE |
|---|---:|---:|---:|
| Onion 7 | 76 | 183.55 | 187.37 |
| Onion 30 | 52 | 120.19 | 123.62 |
| Potato 7 | 65 | 336.92 | 332.41 |
| Potato 30 | 43 | 139.53 | 143.93 |
| Tomato 7 | 88 | 426.70 | 408.76 |
| Tomato 30 | 55 | 794.55 | 768.47 |

The blend beats persistence on six full samples but only three after the sensitivity check. On the later November–December snapshot, each crop has just nine seven-day pairs. Blend versus persistence MAE was 309.41 vs 333.33 for onion, 104.62 vs 111.11 for potato and 169.55 vs 150.00 for tomato. No thirty-day comparison was possible after the gap.

Keep this model offline. Collect prospective predictions and verify suspect quotes against their source before changing the deployed method.

From the repository root run `python ml/robust_pune.py` and `python -m unittest discover -s ml -p "test_*pune.py"`. The JSON output lists MAE, RMSE and R² in that order for each method. Diagnostic arrays contain pair count, persistence MAE and blend MAE.
