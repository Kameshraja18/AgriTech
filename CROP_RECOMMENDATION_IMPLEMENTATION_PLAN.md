# Crop Recommendation — Implementation Plan (based on XAI-CROP & AgroXAI)

Selected papers
- Shams et al., "Enhancing crop recommendation systems with explainable artificial intelligence" (XAI-CROP) — Springer. Link: https://doi.org/10.1007/s00521-023-09391-2
- Turgut et al., "AgroXAI: Explainable AI-Driven Crop Recommendation System for Agriculture 4.0" — BigData Congress 2024 (IEEE listing)

Goal
- Implement a production-ready crop recommendation pipeline that is explainable, edge-capable, privacy-preserving, and more robust than the papers' baselines.

High-level approach
1. Core model: ensemble of tree-based models (RandomForest / XGBoost) + a lightweight neural net for sensor/time-series. Use ensembling to improve robustness.
2. Explainability: integrate SHAP feature attributions for global/local explanations, and implement counterfactual explanation generator for actionable suggestions.
3. Uncertainty & calibration: use conformal prediction or quantile regression for calibrated recommendation confidence.
4. Edge & privacy: quantize models (ONNX + dynamic quantization or TFLite), and implement optional federated fine-tuning for personalization.
5. Data fusion: combine local sensor data (IoT), satellite indices (NDVI/EVI via public APIs), and market/price signals to produce balanced recommendations.

Repository integration
- Code location: add modules under `Crop Recommendation/`:
  - `crop_recommendation/model/` — training and model artifacts
  - `crop_recommendation/predict.py` — inference API (REST) to serve recommendations
  - `crop_recommendation/explain/` — SHAP wrappers, counterfactual generator
  - `Crop Recommendation/app.py` — integrate inference into existing web UI

Data
- Use existing `Crop_recommendation.csv` as starter dataset (located in `Crop Recommendation/`).
- Augment with:
  - Sentinel-2 / Landsat-derived NDVI time-series (download via Google Earth Engine or AWS Public Datasets)
  - Local weather history (NOAA or Meteostat API)
  - Market price feed (optional)

Implementation steps (concrete)
1. Reproducible training pipeline (2–3 days)
   - Write `train.py` to load CSV + optional satellite/weather features, train XGBoost and RandomForest, persist using joblib + ONNX export.
   - Unit tests: small sample dataset and deterministic seed.
2. Explainability module (2 days)
   - Add `explain/shap_explainer.py` to compute SHAP values for any model; produce JSON-ready local explanations.
   - Implement counterfactual generator: constrained search over top-k features (simple gradient-free search or DiCE-like approach) returning minimal actionable changes.
3. Uncertainty calibration (1–2 days)
   - Implement conformal prediction wrapper or quantile regression to return confidence intervals.
4. Edge & model compression (2 days)
   - Export to ONNX, test dynamic quantization and TFLite conversion; measure latency on small CPU instance.
5. Federated update sketch (optional, exploratory — 3 days)
   - Prototype server-side aggregation using Flower or simple parameter-averaging for per-farm personalization.
6. Integration + UI (2–3 days)
   - Hook `predict.py` into `Crop Recommendation/app.py` and present explanation + confidence in UI. Add visual counterfactual suggestions.

Evaluation
- Metrics: accuracy (for classification of recommended crop), F1, precision/recall, calibration error, SHAP-based feature importance stability.
- A/B test: compare baseline single-model vs ensemble + XAI on historical holdout.

Dependencies (starter)
- Python 3.9+
- xgboost, scikit-learn, shap, onnx, onnxruntime, pandas, numpy, flask or FastAPI, joblib
- Optional: tflite-runtime, peft/flower for federated

Commands (local dev)
- Train (example):

```bash
python Crop\ Recommendation/train.py --data "Crop Recommendation/Crop_recommendation.csv" --out models/xgb.joblib
```

- Serve locally (example):

```bash
python Crop\ Recommendation/predict.py --model models/xgb.joblib --port 5001
```

Deliverables & timeline (approx)
- Week 1: training pipeline + baseline model + unit tests
- Week 2: explainability module + calibration + example UI integration
- Week 3: model compression + edge inference tests + draft federated prototype

Notes and improvements vs. the papers
- Add counterfactual explanations (paper uses SHAP/LIME only).
- Provide calibrated confidence and conformal intervals (not present in reviewed works).
- Fuse satellite + market signals to reduce spurious correlations and increase utility.
- Quantize explainers for edge UI to match AgroXAI's edge concept but with lighter compute.
- Add online drift detection to trigger retraining and reduce deployment risk.


