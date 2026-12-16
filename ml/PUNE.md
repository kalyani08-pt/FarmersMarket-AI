# Pune market outlook

This experiment uses reported wholesale modal prices in INR per quintal. The original Lasalgaon monthly analysis remains separate.

## Sources and refresh

The initial 1,666 observations come from the [AGMARKNET archive](https://huggingface.co/datasets/DHIVAKARNAIDUSUNKARI/mandi-india-daily-prices-2001-2026) for 2024–2026. The initial archive ended on 20 April 2026. A separate 60-row snapshot uses AGMARKNET reports via TodayMarketRates for Pune [onions](https://todaymarketrates.com/mandi/onion/pune-maharashtra/), [potatoes](https://todaymarketrates.com/mandi/potato/pune-maharashtra/) and [tomatoes](https://todaymarketrates.com/mandi/tomato/pune-maharashtra/) retrieved 16 December 2026. Modal INR/kg was multiplied by 100 for INR/quintal. The gap between April and November is left empty. The snapshot stays in the checked-in CSV. Archive bootstrap alone will omit it. The script checks each file's SHA-256, groups Pune and Pune APMC together and pools grade labels for Local variety. It keeps positive prices within the published min/max and uses the median modal price for duplicate crop dates. Large reported spikes remain, including ₹16,000 for potatoes on 14 July 2025. Source errors and changes in grade labels may distort comparisons.

Run python ml/pune.py from the root with the versions in .github/workflows/pune.yml. Existing CSV data avoids the archive download. The JSON contains only market data, embedded at build time. No private account data is needed.

The daily job is scheduled at 21:50 IST. It tries the [government API](https://data.gov.in/apis/9ef84268-d588-465a-a308-a864a43d0070) using the OGD_API_KEY Actions secret. GitHub-hosted runners encountered network failures before authentication. Keep the key outside Vite. With PUNE_REFRESH=1 the job also checks [Market Bhav](https://www.marketbhav.com/mandi-bhav/onion/maharashtra/pune) for missing dates, substituting potato and tomato in the same Pune route. It accepts only the target crop's Local variety, in INR per quintal, from the Pune table. It validates the price bounds, date and overlapping values and appends newer observations without overwriting existing records. Both feeds may lag, change format or omit trading days. A gap requires at least two observations in seven days and five in 28 to resume estimates.

The job only commits the CSV and generated JSON when they change. The deployed client checks the public main branch JSON at mount and hourly, without credentials. It retains the current report on invalid, older or unavailable responses and marks observations older than three days as archived. Check the Pune market report Actions log for stale data warnings. If the repository becomes private, redeploy to update the bundled copy or replace the public data endpoint.

## Evaluation

For each horizon, both observation and exact target date must lie within the same period. Missing targets are skipped. There is no forward filling. Inputs include the current reported price, trailing means and calendar seasonality. This assumes prices are available at the end of the observation date.

- Fit on January–October 2024.
- Select by lowest MAE on November 2024–February 2025, including persistence.
- Estimate the 90th percentile of absolute errors on March–June 2025.
- Evaluate once on July 2025–20 April 2026. Report MAE, RMSE, R² and observed interval coverage.

The model parameters stay fixed for comparability. The report refreshes features with new observations. The intervals are empirical and coverage can deteriorate sharply. The selected methods failed to beat persistence on test MAE in all six comparisons, including two ties with persistence. Treat these projections as a research demo. Use a new untouched period before claiming gains from model revisions.
