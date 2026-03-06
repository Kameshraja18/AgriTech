# Crop Price Tracker — Implementation Plan

Goal
- Build a reliable crop price tracker and short‑term price forecasting service that ingests market (mandi) feeds, external market APIs, and contextual signals (weather, supply indicators), provides timely alerts and explainable forecasts (point + intervals), and integrates into the Farm Assist UI.

High‑level approach
1. Data ingestion: collect market price feeds (local mandi APIs, Kaggle/state datasets), web‑scrape government/market pages where needed, and add optional crowdsourced prices from users.
2. Feature engineering: normalize prices (per kg/unit), align by market and commodity, add exogenous features — weather, nearby harvest dates, transport cost indices, holidays, and satellite-derived vegetation indices where relevant.
3. Forecast models:
   - Baselines: Prophet and XGBoost on engineered features.
   - Advanced: Temporal Fusion Transformer (TFT) or N‑BEATS for multivariate, multi‑horizon forecasting.
   - Ensemble: blend simpler and advanced models and produce quantile forecasts (e.g., 10/50/90).
4. Explainability & uncertainty: compute SHAP importance for tabular inputs; produce prediction intervals (quantile loss / conformal) and human‑readable rationale for alerts.
5. API & UI: create a REST endpoint returning current price, short‑term forecast (1/7/30 day horizons), confidence bands, and explanation; integrate into the existing `Crop_Prices_Tracker/` front end.
6. Alerts & thresholds: user subscriptions for price thresholds, profit/opportunity alerts, and exportable CSV for market comparisons.
7. Deployment & scaling: containerize (Docker), schedule ingestion + retrain jobs (Airflow/cron), cache latest forecasts (Redis) for low latency.

Repository integration
- `Crop_Prices_Tracker/` (existing): add
  - `data/ingest.py` — fetchers + scraper wrappers
  - `features/engineer.py` — normalization & exogenous joins
  - `models/` — prophet_xgb.py, tft_nbeats.py, ensemble.py
  - `api/forecast.py` — FastAPI endpoint returning JSON with `price`, `forecast`, `intervals`, `explanation`
  - `ui/` — update front end pages to show forecast charts and alert UI

Data sources
- Government mandi portals (state APIs), Agmarknet, FAO/market indices, local CSV datasets in repo, optional paid market APIs.
- Weather (Meteostat/NOAA), transport index (if available), Google Trends for demand signals (optional).

Implementation steps (concrete)
1. Ingestion + ETL (2–3 days)
   - Implement `ingest.py` connectors and a small sample dataset loader.
2. Baseline models + evaluation (3–4 days)
   - Train Prophet and XGBoost baselines; evaluate backtest (rolling windows) using MAE, RMSE, MAPE.
3. Advanced model prototype (4–6 days)
   - Implement TFT or N‑BEATS prototype for multi‑horizon forecasts, add quantile outputs.
4. Ensemble + explainability (2 days)
   - Blend models, compute SHAP for tabular inputs, wrap output JSON.
5. API + UI integration (2–3 days)
   - Add `api/forecast.py` and update `Crop_Prices_Tracker/app.py` to show charts (Plotly) and explanation.
6. Alerts, caching & deployment (2 days)
   - Redis cache, Dockerfile, and scheduled retrain + ingestion cron jobs.

Evaluation & metrics
- Forecast accuracy: MAE/RMSE per horizon; Pinball loss for quantiles.
- Business metrics: alert precision (useful alerts/total), timeliness (latency), and user feedback from pilot.

Dependencies
- Python 3.9+, pandas, numpy, prophet (or NeuralProphet), scikit‑learn, xgboost, pytorch (for TFT/N‑BEATS), darts or pytorch‑forecasting, fastapi, redis, joblib

Commands (examples)
- Ingest sample data:

```bash
python "Crop_Prices_Tracker/data/ingest.py" --sample --out data/sample_prices.csv
```

- Train baseline:

```bash
python "Crop_Prices_Tracker/models/train_baselines.py" --data data/sample_prices.csv --out models/
```

- Serve API locally:

```bash
uvicorn Crop_Prices_Tracker.api.forecast:app --reload --port 5020
```

Deliverables & timeline
- 2–3 weeks for ingest + baselines + API + UI prototype.
- Additional 1–2 weeks for advanced models (TFT), quantiles, ensemble, and field pilot.

Improvements vs. literature/prior projects
- Use multivariate, multi‑horizon models (TFT/N‑BEATS) with exogenous signals for better short‑term accuracy vs. simple univariate forecasting.
- Provide quantile forecasts + conformal calibration for trustworthy intervals (many prior trackers only provide point estimates).
- Include explainability and human‑readable rationale to increase farmer trust and reduce false alerts.
- Emphasize data‑quality (sensor/entry validation, deduplication) and per‑market normalization to improve cross‑market comparability.
