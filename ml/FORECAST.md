# Lasalgaon onion backtest
Monthly INR per quintal. Krishikosh Appendix XI, page 131, transposed into 240 month and price pairs.
https://krishikosh.egranth.ac.in/server/api/core/bitstreams/59f0862d-2f01-469c-ad13-9465bed119b6/content#page=131

Run python -m ml.train then python -m ml.predict from the repository root. Training used Python with pandas 2.3.3, numpy 2.3.5, scikit-learn 1.7.2 and joblib 1.5.2. Retrain locally before using predict. Only load trusted models. The farmer API reads the saved JSON without requiring a model. Include ml/reports/lasalgaon.json in deployment. The existing gitignore excludes ml/data. Keep the installer for offline reproduction.

2001 provides lag history. Fit 2002–2014, select by 2015–2017 MAE, refit through 2017, evaluate 2018–2020. Fixed coefficients within each window, with prior actual prices available each month. This is one month ahead, not a 36-month forecast. The separate final model uses all data for a January 2021 historical projection only. The validation winner underperformed persistence on test. Obtain newer observations and a fresh holdout before use for market decisions.
