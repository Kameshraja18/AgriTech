# Yield Prediction — Implementation Plan (based on ConvLSTM–ViT and surveys)

Selected paper
- Nejad‑Abbasi et al., "ConvLSTM–ViT: A Deep Neural Network for Crop Yield Prediction Using Earth Observations and Remotely Sensed Data" (IEEE JSTARS 2024). Link: https://doi.org/10.1109/jstars.2024.3464411

Goal
- Build an accurate, efficient multi-source yield prediction model that fuses satellite time-series, weather, and in-situ sensors, and provides calibrated uncertainty for planning.

High-level approach
1. Architecture: adopt ConvLSTM for spatio-temporal encoding of satellite image sequences, followed by an efficient transformer (Performer/linformer) to capture long-range dependencies with lower cost. Merge tabular features (weather, soil sensors) via cross-attention before final regression head.
2. Preprocessing: produce consistent tile-level NDVI/EVI time-series, normalize by crop calendar (growing season alignment), and generate temporal aggregates (early-season, mid-season, late-season) as features.
3. Transfer & domain adaptation: pretrain Conv encoder on large public remote-sensing datasets (EuroSAT, BigEarthNet) then fine-tune on local fields; use domain-adaptive batchnorm or CORAL-style alignment.
4. Uncertainty: implement deep ensembles + quantile regression or conformal prediction to output prediction intervals.
5. Efficiency: use patch-based inputs, mixed precision training, and replace full ViT with Performer to reduce memory and inference time.

Repository integration
- Add under `Crop Yield Prediction/`:
  - `models/conv_lstm_vit.py` — model definition
  - `data/prepare_tiles.py` — satellite tiling & NDVI pipeline
  - `train_yield.py` — training loop, eval, checkpoints
  - `predict_yield.py` — inference API with uncertainty

Data sources
- Start from local `Crop Yield Prediction/data/` (existing repo folders).
- Satellite: Sentinel-2 time-series (Google Earth Engine export or AWS Public Datasets).
- Weather: Meteostat / ERA5 reanalysis for historical features.
- In-situ: optional local sensor CSVs from project directories.

Implementation steps (concrete)
1. Data pipeline (3–4 days)
   - Implement `prepare_tiles.py` to read CSV of field polygons, fetch/ingest Sentinel-2 bands, compute NDVI/EVI per date, and output time-series per field.
   - Add caching and small test dataset.
2. Model prototype (4–6 days)
   - Implement ConvLSTM encoder + efficient transformer head in `models/conv_lstm_vit.py`.
   - Train on subset, validate and log metrics (RMSE, MAE, R2).
3. Transfer & adaptation (2–3 days)
   - Pretrain Conv encoder on patch classification or self-supervised task, then fine-tune.
4. Uncertainty & ensembles (2 days)
   - Train an ensemble of 3–5 models or implement MC-Dropout; add conformal calibration step.
5. Optimization & deployment (2–3 days)
   - Mixed precision, ONNX export, latency tests; add `predict_yield.py` with JSON output including intervals.

Evaluation
- Metrics: RMSE, MAE, R2, calibration (PI coverage), runtime/latency.
- Baselines: RandomForest/XGBoost on aggregated features and simpler CNN-LSTM architecture.

Dependencies (starter)
- Python 3.9+
- PyTorch, torchvision, timm, numpy, pandas, rasterio, geopandas, earthengine-api (or sentinelhub), onnx, onnxruntime

Commands (examples)
- Prepare data:

```bash
python Crop\ Yield\ Prediction/data/prepare_tiles.py --fields data/fields.geojson --out data/tiles/
```

- Train:

```bash
python Crop\ Yield\ Prediction/train_yield.py --config configs/conv_lstm_vit.yaml
```

Deliverables & timeline (approx)
- 2 weeks for working prototype with data pipeline, baseline model, and uncertainty estimates.
- Additional week for optimization and deployment artifacts.
