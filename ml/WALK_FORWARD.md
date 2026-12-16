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
