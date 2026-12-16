# FarmersMarket AI

Shop from several farms in one checkout. Each farmer manages their own orders and inventory, and can compare Pune wholesale price forecasts with recent market prices.

**[Open the marketplace](https://farmersmarket-ai.onrender.com/)** · **[Watch the 58-second demo](https://raw.githubusercontent.com/kalyani08-pt/FarmersMarket-AI/main/docs/demo/FarmersMarket-AI-Demo.mp4)** · [Forecast results](#price-forecasting) · [Local setup](#run-locally) · [API](backend/app.py)

[![FarmersMarket storefront — open the video walkthrough](docs/images/marketplace.jpg)](https://raw.githubusercontent.com/kalyani08-pt/FarmersMarket-AI/main/docs/demo/FarmersMarket-AI-Demo.mp4)

*The video follows a sample milk order from cart to fulfilment, then compares 7-day and 30-day price forecasts. The demo uses fictional accounts and a saved market report.*

> Browse the sample market, inventory and Pune forecasts without signing in. Real listings, profiles and orders require owner approval. Checkout is a demo and does not collect payment.

## Access management

1. In the correct Clerk instance, set sign-up mode to **Invite-only**. Keep your existing farmer and consumer accounts. Disable any unintended enterprise sign-up routes.
2. In Clerk Users, verify each account and copy its **user ID**. Set the backend environment variable `FM_APPROVED_CLERK_IDS` to a comma-separated list containing both existing IDs before deployment. Keep these values out of source control. Empty or missing configuration denies all private access.
3. After a private request, invite the verified email via Clerk. Once accepted, add that account's ID to the backend list, retaining prior IDs. Restart the service and have the visitor check approval. An invitation alone does not authorize database access. Approved accounts select a permanent role at first registration.
4. To revoke access remove the ID, restart all instances and revoke the Clerk session. Check that a fresh private request is denied. Existing database records are preserved.

The preview uses fictional listings and no customer records. The public Pune report, category names and service health remain public. Member APIs check the verified session subject against the server list before loading private data or processing changes. Existing role and ownership checks still apply.

## Explore the application

| Farmer | Consumer |
| --- | --- |
| Create, edit or deactivate listings and monitor stock. | Search produce, filter by category and compare unit prices. |
| Confirm, cancel or complete orders for the farm. | Adjust cart quantities, check out and cancel pending orders. |
| Explore reported prices, projections and model errors. | Review order history with prices recorded at checkout. |

<details>
<summary>View the farmer dashboard and mobile cart</summary>

![Farmer inventory dashboard with stock counts and listing controls](docs/images/farmer.jpg)

<img src="docs/images/cart.jpg" width="320" alt="Mobile cart showing quantity controls, subtotal and demo checkout">

</details>

### What happens at checkout?

Suppose a shopper adds two litres of milk from one farm and tomatoes from another. [Flask](backend/orders.py) locks the product rows in ID order, checks stock and reads the current prices. It creates two orders and stores each item's purchase price. Stock changes, order creation and cart removal share one PostgreSQL transaction. If either farm's order fails, the transaction rolls back.

A farmer can move a pending order to confirmed or cancelled, then a confirmed order to completed or cancelled. A consumer can cancel only their own pending order. Cancellation restores the reserved stock once.

## Architecture

```mermaid
flowchart LR
    UI["React + Vite"] <-->|Sign in| Clerk["Clerk"]
    UI -->|Bearer token| API["Flask + Gunicorn"]
    API -->|Verified profile at registration| Clerk
    API -->|Transactions| DB[("Neon PostgreSQL")]
    API -->|Farmer endpoint| Archive["Lasalgaon report"]
    Sources["OGD and Market Bhav"] --> Job["GitHub Actions + Python"]
    Job -->|Publish| Report["Pune CSV and JSON"]
    Report -->|Public JSON| UI
```

Render serves the frontend and API from one Docker container. [Authentication middleware](backend/auth.py) verifies the session and authorized origin. Flask uses the stored role and record ownership to authorize operations. The Pune report contains public market data. Model fitting runs outside the request path.

### Database relationships

```mermaid
erDiagram
    users ||--o| farmer_profiles : has
    users ||--o| customer_profiles : has
    farmer_profiles ||--o{ products : lists
    categories ||--o{ products : groups
    customer_profiles ||--o{ cart_items : adds
    products ||--o{ cart_items : appears_in
    customer_profiles ||--o{ orders : places
    farmer_profiles ||--o{ orders : receives
    orders ||--|{ order_items : contains
    products ||--o{ order_items : identifies
```

The [schema](backend/schema.sql) maps a unique Clerk ID to each user. Registration creates one role-specific profile. A customer can have one cart row per product, and each product appears at most once per order.

## Price forecasting

![Pune tomato outlook with reported prices, a seven-day projection and model comparison](docs/images/forecast.jpg)

The dashboard separates **wholesale prices in ₹ per quintal** from retail listing prices. A forecast never sets a farmer's selling price.

### Pune daily prices

For onions, potatoes and tomatoes of the Local variety, the model estimates the price **7 or 30 calendar days after the last observation**. A missing target date is skipped. The dashed line connects the observation to a single estimate.

```mermaid
flowchart TD
    A["Validate dates, market, variety and price bounds"] --> B["Current price, trailing 7 and 28 day means, seasonal terms"]
    B --> C["Fit separate models for each crop and horizon"]
    C --> D["Select lowest validation MAE including persistence"]
    D --> E["Calibrate an error range on a later period"]
    E --> F["Evaluate on held-out dates"]
    F --> G["Publish forecasts, errors and observed range coverage"]
```

Both the observation and its target must fall inside the same split. Training uses January–October 2024, selection uses November 2024–February 2025, and range calibration uses March–June 2025. The following test results cover July 2025–20 April 2026. MAE and RMSE are in ₹ per quintal. Lower is better for both. A negative R² means higher squared error than predicting the test mean.

| Crop | Days | Test pairs | Selected method | MAE | Last-price MAE | RMSE | R² |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| Onion | 7 | 78 | Last price | 416.03 | 416.03 | 1855.195 | -1.723 |
| Onion | 30 | 54 | Gradient boosting | 1371.17 | 457.41 | 1490.18 | -168.966 |
| Potato | 7 | 66 | Last price | 552.27 | 552.27 | 2516.00 | -0.996 |
| Potato | 30 | 44 | Gradient boosting | 1008.06 | 465.91 | 1407.88 | -44.974 |
| Tomato | 7 | 88 | Linear regression | 485.73 | 426.705 | 606.34 | 0.040 |
| Tomato | 30 | 55 | Linear regression | 1038.39 | 794.545 | 1165.48 | -2.949 |

**What the results show.** The validation winners tied persistence twice and lost to it four times on test MAE. The 30-day onion interval covered just 16.7% of test outcomes. Price spikes, gaps in reporting and changing price levels limit reliability. Treat these estimates as an experiment.

- [Data sources and method](ml/PUNE.md) · [Daily observations](ml/pune.csv) · [Machine-readable results](frontend/src/components/pune.json)
- [Walk-forward experiment](https://github.com/kalyani08-pt/FarmersMarket-AI/pull/2) — monthly refits beat persistence in three retrospective comparisons, tied twice and lost once. This research remains separate from the deployed pipeline.

The [daily workflow](.github/workflows/pune.yml) is scheduled for 21:50 IST. It tries the government feed and checks Market Bhav for newer reports. The dashboard checks for newer JSON on opening and hourly, retaining its current report if a refresh fails. Data more than three days old is marked as archived. A scheduled check does not guarantee a new trading observation.

### Lasalgaon monthly onions

[Krishikosh Appendix XI](https://krishikosh.egranth.ac.in/server/api/core/bitstreams/59f0862d-2f01-469c-ad13-9465bed119b6/content#page=131) supplies 240 monthly prices from 2001–2020. The first year supplies lag history. Models train on 2002–2014, compete on 2015–2017 MAE and refit through 2017. Each of the 36 test months uses earlier observed prices.

| Method | MAE | RMSE | R² |
|---|---:|---:|---:|
| Last month | 595.69 | 949.69 | 0.498 |
| Linear regression | 631.73 | 1043.44 | 0.393 |
| Random forest | 559.01 | 995.35 | 0.448 |
| Gradient boosting | 547.75 | 1032.38 | 0.406 |

Linear regression won validation. Gradient boosting had the lowest test MAE, while persistence had the lowest RMSE. See the [method](ml/FORECAST.md) and [monthly backtest](ml/reports/backtest.csv).

## Run locally

Use Python 3.11, Node.js 22.20, a dedicated PostgreSQL development database and a Clerk development application. These PowerShell commands assume a fresh clone. If you already have a working environment, skip installation and keep your existing environment files.

```powershell
git clone https://github.com/kalyani08-pt/FarmersMarket-AI.git
Set-Location FarmersMarket-AI
py -3.11 -m venv ..\farmers-env
..\farmers-env\Scripts\Activate.ps1
python -m pip install -r backend/requirements.txt
npm ci --prefix frontend
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
if (!(Test-Path frontend/.env)) { Copy-Item frontend/.env.example frontend/.env }
```

Set these values locally. Keep both environment files and database credentials out of Git.

| File | Variable | Value |
| --- | --- | --- |
| `backend/.env` | `FM_APPROVED_CLERK_IDS` | Approved Clerk user IDs, separated by commas |
| `backend/.env` | `DATABASE_URL` | PostgreSQL connection string for the development database |
| `backend/.env` | `CLERK_SECRET_KEY` | Server key for the same Clerk instance |
| `backend/.env` | `CLERK_JWT_KEY` | PEM public key including both boundary lines |
| `backend/.env` | `CLERK_AUTHORIZED_PARTIES` | `http://localhost:5173` |
| `frontend/.env` | `VITE_CLERK_PUBLISHABLE_KEY` | Public browser key only |

Initialize an empty development database once with `python backend/init_db.py`. Run the servers from the repository root.

| Terminal | Command |
| --- | --- |
| 1 · Vite | `npm run dev --prefix frontend` |
| 2 · Health check after both servers start | `Invoke-RestMethod http://localhost:5173/api/health` |
| 3 · Flask with the virtual environment active | `python backend/app.py` |

Open [localhost:5173](http://localhost:5173). Vite proxies `/api` to Flask on port 5000. Use separate test accounts for the farmer and consumer flows.

### Reproduce the reports

The saved reports are sufficient to run the app. For an offline Pune rebuild, keep the checked-in CSV and leave `OGD_API_KEY` and `PUNE_REFRESH` unset. Run `python ml/pune.py` from the root. For the exact package versions, see the [workflow](.github/workflows/pune.yml).

The Lasalgaon training CSV is excluded from Git. To retrain, prepare `ml/data/lasalgaon.csv` with `month` (YYYY-MM) and `price` columns from the linked appendix, then run `python -m ml.train` and `python -m ml.predict`. Load only trusted local Joblib files.

## Tests and deployment

```powershell
python tests/marketplace.py
npm run build --prefix frontend
```

The local order suite uses SQLite and simulated authentication. [Marketplace CI](.github/workflows/market-v2.yml) runs seven [order tests](tests/marketplace.py) and six [account and checkout tests](tests/auth_flow.py) against temporary PostgreSQL 16 tables, then builds the frontend. The latter tests use real Clerk SDK verification with temporary signing keys and mock the remote profile lookup.

[Dockerfile.v2](Dockerfile.v2) builds React with the public publishable key as a build argument. Gunicorn runs [serve_v2.py](backend/serve_v2.py) on the configured port, defaulting to 8080. Configure the five backend variables at runtime, authorize the deployed HTTPS origin and verify [API health](https://farmersmarket-ai.onrender.com/api/health).

## Limits and next steps

- The demo uses Clerk development authentication. A production migration requires domain configuration and a mapping for existing account IDs.
- Sequential inventory tests leave concurrent last-unit purchases as a separate staging check. Verify with two buyers, then confirm stock and order history from both accounts.
- Collect predictions before new trading dates arrive and compare them with subsequent observations. Evaluate interval coverage again before making reliability claims.
- Check mobile forms, sign-in and checkout on physical devices alongside browser layout tests.
