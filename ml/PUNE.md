# Pune market outlook

This experiment uses reported wholesale modal prices in INR per quintal. The original Lasalgaon monthly analysis remains separate.

## Sources and refresh

The initial 1,666 observations come from the [AGMARKNET archive](https://huggingface.co/datasets/DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026) for 2024–2026. The initial archive ended on 20 April 2026. A separate 60-row snapshot uses AGMARKNET reports via TodayMarketRates for Pune [onions](https://todaymarketrates.com/mandi/onion/pune-maharashtra/), [potatoes](https://todaymarketrates.com/mandi/potato/pune-maharashtra/) and [tomatoes](https://todaymarketrates.com/mandi/tomato/pune-maharashtra/) retrieved 16 December 2026. Modal INR/kg was multiplied by 100 for INR/quintal. The gap between April and November is left empty. The snapshot stays in the checked-in CSV. Archive bootstrap alone will omit it. The script checks each file's SHA-256, groups Pune and Pune APMC together and pools grade labels for Local variety. It keeps positive prices within the published min/max and uses the median modal price for duplicate crop dates. Large reported spikes remain, including ₹16,000 for potatoes on 14 July 2025. Source errors and changes in grade labels may distort comparisons.

Run python ml/pune.py from the root with the versions in .github/workflows/pune.yml. Existing CSV data avoids the archive download. The JSON contains only market data, embedded at build time. No private account data is needed.

For daily imports, set OGD_API_KEY in GitHub Actions secrets using the [government data API](https://data.gov.in/apis/9ef84268-d588-465a-a308-a864a43d0070). Keep the key out of Vite. Both hosted runner types encountered connection errors in December. The key has not been validated. Check Pune market report for failures. Run python ml/pune.py from a network with API access and the key in the local process environment if needed. Never commit credentials. The daily schedule runs at 21:50 IST. New reports need a frontend rebuild and deployment. The feed may omit markets or holidays and cannot guarantee historical backfill. A gap requires at least 2 observations in 7 days and 5 in 28 to resume estimates. The UI flags data over three days old as archived.

## Evaluation

For each horizon, both observation and exact target date must lie within the same period. Missing targets are skipped. There is no forward filling. Inputs include the current reported price, trailing means and calendar seasonality. This assumes prices are available at the end of the observation date.

- Fit on January–October 2024.
- Select by lowest MAE on November 2024–February 2025, including persistence.
- Estimate the 90th percentile of absolute errors on March–June 2025.
- Evaluate once on July 2025–20 April 2026. Report MAE, RMSE, R² and observed interval coverage.

The model parameters stay fixed for comparability. The report refreshes features with new observations. The intervals are empirical and coverage can deteriorate sharply. The selected methods failed to beat persistence on test MAE in all six comparisons, including two ties with persistence. Treat these projections as a research demo. Use a new untouched period before claiming gains from model revisions.
