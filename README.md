# FarmersMarket V2

Farmers list produce and consumers buy from multiple farms in one cart. Checkout creates one order per farm. The dashboard compares one-month-ahead onion price forecasts for Lasalgaon, Maharashtra.

## Order flow

React and Vite send authenticated requests under /api to Flask. Clerk provides the identity. Flask checks the registered role and record ownership in PostgreSQL. Checkout locks product rows in ID order and reads current prices. The orders, purchase prices, inventory changes and cart removal commit together. Consumers can cancel pending orders. Farmers can confirm or cancel pending orders and complete or cancel confirmed ones. Cancellation restores inventory.

## Start locally

Use Python 3.11, Node 22.20 or compatible, an isolated PostgreSQL database and a Clerk application. Run commands from the root with a virtual environment activated.

1. For a fresh setup run `python -m pip install -r backend/requirements.txt` and `npm ci --prefix frontend`.
2. Copy each .env.example to .env in its own folder if absent. Configure DATABASE_URL, CLERK_SECRET_KEY, CLERK_JWT_KEY and CLERK_AUTHORIZED_PARTIES in backend. Use http://localhost:5173 as the allowed development origin. Put only VITE_CLERK_PUBLISHABLE_KEY in frontend.
3. For an empty development database run `python backend/init_db.py`. Start Flask with `python backend/app.py`.
4. In another terminal run `npm run dev --prefix frontend` and open http://localhost:5173.

## Historical forecasting

[Krishikosh Appendix XI](https://krishikosh.egranth.ac.in/server/api/core/bitstreams/59f0862d-2f01-469c-ad13-9465bed119b6/content#page=131) provides monthly wholesale prices in INR per quintal from 2001–2020. The first year supplies lag history. Fit on 2002–2014, select by MAE over 2015–2017, refit through 2017 and evaluate one month ahead over 2018–2020. Observed lag inputs update each month. See [method](ml/FORECAST.md) and [monthly results](ml/reports/backtest.csv).

| Method | MAE | RMSE | R² |
|---|---:|---:|---:|
| Last month | 595.69 | 949.69 | 0.498 |
| Linear regression | 631.73 | 1043.44 | 0.393 |
| Random forest | 559.01 | 995.35 | 0.448 |
| Gradient boosting | 547.75 | 1032.38 | 0.406 |

Linear regression won validation but underperformed the baseline on the held-out test. Gradient boosting had the lowest test MAE. Historical results do not establish current market performance. The dashboard reads ml/reports/lasalgaon.json. Retraining requires the locally retained ml/data/lasalgaon.csv with month and price columns, excluded by .gitignore. Run `python -m ml.train` then `python -m ml.predict`. Load only trusted local models.

## Testing

Run `python tests/marketplace.py` and `npm run build --prefix frontend`. The offline tests simulate Clerk and adapt the SQL to in-memory SQLite without row locks. GitHub Actions uses temporary PostgreSQL tables. Sequential stock checks do not simulate simultaneous buyers.

Before release, use separate staging accounts to purchase from two farms. Verify each farmer sees only their order. Confirm one order and cancel the other. Refresh to verify restored stock and order history. Test simultaneous checkouts of the last unit with two buyers and confirm only one purchase succeeds.

## Deployment

Build Dockerfile.v2 from the root with the public VITE_CLERK_PUBLISHABLE_KEY build argument. Supply the four backend variables at runtime. Keep credentials outside Git and the image. Configure the HTTPS origin in Clerk and CLERK_AUTHORIZED_PARTIES. Initialize an empty database separately. The container serves the frontend and API on PORT (default 8080). Check /api/health and both roles before sharing.

V2 uses backend/app.py and backend/schema.sql. The root app.py and earlier SQL file belong to the prototype.
