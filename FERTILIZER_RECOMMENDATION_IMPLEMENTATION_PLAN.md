# Fertilizer Recommendation — Implementation Plan (ML‑CSFR & IoT CNN+BiGRU)

Selected papers
- Bhola & Kumar, "ML‑CSFR: A Unified Crop Selection and Fertilizer Recommendation Framework" (Scalable Computing, 2024). Link: https://doi.org/10.12694/scpe.v25i5.2599
- Sreelatha et al., "Smart Agriculture: IoT‑Driven Soil Monitoring and Fertilizer Recommendation with CNN and Bidirectional GRU" (Conference 2024).

Goal
- Build a unified, data‑driven fertilizer recommendation service that combines lab‑grade soil interpretation, IoT sensor streams, crop selection, and dosage with safety margins and feedback‑driven updates.

High‑level approach
1. Unified pipeline: predict recommended crop (if needed) and compute fertilizer type + dosage using a two‑stage model: (a) crop selection/classifier (XGBoost/LightGBM), (b) fertilizer dosage regressor (XGBoost + small RNN for temporal sensor data).
2. Agronomic rules: embed critical soil test value (CSTV) heuristics and nutrient budget calculations (N‑P‑K balance) to validate ML outputs.
3. Real‑time IoT: stream sensor data into a lightweight aggregator; feed sequence model (CNN+BiGRU) for short‑term trends and anomaly detection.
4. Feedback loop: collect farmer application outcomes to correct dosages (online learning or periodic re‑training).

Repository integration
- Add `Fertiliser Recommendation/`:
  - `models/crop_selector.py` — crop classifier
  - `models/fertiliser_regressor.py` — dosage models (XGBoost + BiGRU wrapper)
  - `data/soil_utils.py` — CSTV rules, unit conversions
  - `iot/ingest.py` — ingestion and anomaly detection
  - `api/predict_fertiliser.py` — REST endpoint returning recommendations + confidence + agronomic rationale

Data
- Use existing project `Fertiliser Recommendation/` assets and saved_model if available; augment with:
  - Soil lab CSVs (pH, N, P, K, organic carbon)
  - Historic yield / application outcome records if available
  - Real‑time sensor streams (NPK probes, moisture, pH)

Implementation steps (concrete)
1. Baseline models (3 days)
   - Train crop selector (XGBoost) on existing features.
   - Train fertilizer regressor on historical lab → recommended dosage pairs or create heuristic target function if labels missing.
2. IoT sequence model & anomaly detection (2 days)
   - Build small CNN+BiGRU to encode short sensor sequences and predict near‑term soil trait shifts; add sensor fault detection.
3. Agronomic rule engine (1–2 days)
   - Implement CSTV checks and dosage safety margins; unit tests to ensure correct conversions.
4. Integration + API (2 days)
   - Implement `predict_fertiliser.py` to combine ML outputs, rules, explanations, and confidence.
5. Feedback & retraining loop (2 days)
   - Logging, simple pseudo‑online retraining script to apply corrections from farmer feedback.
6. Evaluation & field test (2–3 days)
   - Compare ML recommendations vs. rule‑only baseline; field pilot with a few farmers/networks.

Evaluation
- Metrics: MAE for dosage, safety violation rate (recs outside agronomic safe bounds), calibration/confidence, reduction in over/under‑application from pilot.

Dependencies
- Python 3.9+, xgboost, lightgbm, torch (for BiGRU), pandas, numpy, fastapi/flask, pydantic, joblib

Commands (examples)
- Train crop selector:

```bash
python "Fertiliser Recommendation/train_selector.py" --data "Fertiliser Recommendation/data/soil_lab.csv" --out models/crop_selector.joblib
```

- Serve:

```bash
python "Fertiliser Recommendation/api/predict_fertiliser.py" --port 5010
```

Deliverables & timeline
- Prototype API + rule engine + baseline models: 2 weeks.
- Field pilot & feedback loop: +1–2 weeks.

Improvements vs. papers
- Add agronomic rule validation and unit‑aware dosage outputs (papers focus on ML only).
- Use combined CNN+BiGRU for temporal sensor trends (paper uses CNN+BiGRU prototype; we formalize eval and anomaly handling).
- Provide explicit safety margins and explainability (why this dosage) for farmer trust.
