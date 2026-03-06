# Literature survey (2024–2025) — Farm Sage
Summary of recent (2024–2025) papers relevant to the project modules: Crop Recommendation, Yield Prediction, Plant Disease Detection, Fertilizer Recommendation, Forum (NLP). For each paper: link, methods used, what we'll adopt, and concrete improvements we will make.

---

**Crop Recommendation**

- **Enhancing crop recommendation systems with explainable artificial intelligence: a study on agricultural decision-making**
  - Link: https://doi.org/10.1007/s00521-023-09391-2
  - Methods: XAI-CROP approach; integrates explainable-AI (SHAP/LIME-style explanations) with ML recommendations from sensor/soil features.
  - What we'll use: Explainability module (SHAP-style feature attributions) and structured feature selection.
  - How we improve: add counterfactual explanations and calibrated uncertainty, fuse satellite + local sensor + market signals, and deploy quantized explainers for edge UIs so farmers get real-time transparent guidance.

- **AgroXAI: Explainable AI-Driven Crop Recommendation System for Agriculture 4.0** (BigData Congress 2024)
  - Link: IEEE/semantic listing (search result: AgroXAI)
  - Methods: Edge deployment + counterfactual explainability for regional crop suggestions.
  - What we'll use: Edge-first architecture and counterfactual explanation patterns.
  - How we improve: implement lightweight model quantization + federated updates to personalize recommendations while preserving privacy; add verifiable causal checks to avoid spurious correlations.

- **Enhancing Crop Management: Ensemble Machine Learning for Real-Time Crop Recommendation from Sensor Data** (2024 conference)
  - Link: Semantic Scholar listing
  - Methods: Ensemble ML over multi-sensor streaming data.
  - What we'll use: Ensemble pattern and sensor fusion pipeline.
  - How we improve: add online drift detection, predictive uncertainty, and selective model updates to reduce false recommendations under sensor noise.

---

**Crop Yield Prediction**

- **ConvLSTM–ViT: A Deep Neural Network for Crop Yield Prediction Using Earth Observations and Remotely Sensed Data** (IEEE JSTARS 2024)
  - Link: https://doi.org/10.1109/jstars.2024.3464411
  - Methods: Multi-source fusion using ConvLSTM (spatio-temporal) + Vision Transformer for remote-sensing time-series.
  - What we'll use: Multi-source fusion architecture (satellite time-series + weather + in-situ sensors).
  - How we improve: replace full ViT attention with efficient attention (Performer/linformer) for speed, add domain-adaptive pretraining on local fields, and provide calibrated predictive intervals for planning and risk estimation.

- **Applied Deep Learning-Based Crop Yield Prediction: A Systematic Analysis** (Technologies 2024 — review)
  - Link: Semantic Scholar listing / review PDF
  - Methods: Survey of CNN, LSTM, attention, hybrid models and best practices.
  - What we'll use: consolidated best-practice checklist (data sources, pretraining, evaluation metrics).
  - How we improve: implement lightweight regional transfer learning and model ensembling that is optimized for our dataset and compute constraints.

---

**Plant Disease Detection**

- **ViT‑SmartAgri: Vision Transformer and Smartphone‑Based Plant Disease Detection** (Agronomy / MDPI 2024)
  - Link: https://doi.org/10.3390/agronomy14020327
  - Methods: Vision Transformer fine-tuned on smartphone images for on-field disease classification.
  - What we'll use: ViT-based fine-tuning strategy and smartphone pipeline.
  - How we improve: swap to efficient ViT variants (MobileViT), apply asymmetric knowledge distillation to produce a mobile student model, and add image metadata (GPS, time) to reduce false positives.

- **Mobile‑Friendly Plant Disease Detection and Classification using Metadata and Asymmetric Knowledge Distillation** (2024)
  - Link: Semantic Scholar listing / IEEE conference
  - Methods: Knowledge distillation from a heavy teacher to a small student combined with metadata features.
  - What we'll use: Distillation pipeline to get MobileNet-like student models for on-device inference.
  - How we improve: integrate self-supervised pretraining, augment with synthetic domain-mixing (lighting/phone-lens) and deploy mixed-precision quantization.

- **Cardamom Plant Disease Detection Using EfficientNetV2** (IEEE Access 2024)
  - Link: Semantic Scholar listing / IEEE Access
  - Methods: EfficientNetV2 backbone with transfer learning for high-accuracy detection on crop-specific dataset.
  - What we'll use: EfficientNetV2 baseline and transfer-learning recipes.
  - How we improve: incorporate class-balanced augmentation, few-shot adaptation scripts to onboard new crop/disease classes quickly, and provide Grad-CAM visual explanations in UI.

---

**Fertilizer Recommendation**

- **ML‑CSFR: A Unified Crop Selection and Fertilizer Recommendation Framework on Machine Learning** (Scalable Computing 2024)
  - Link: https://doi.org/10.12694/scpe.v25i5.2599 (Semantic listing)
  - Methods: Unified ML pipeline predicting crop selection and fertilizer choice from soil and environmental features.
  - What we'll use: unified pipeline design and candidate feature set.
  - How we improve: integrate agronomic nutrient models (C:N balance, CSTV rules), present dosage recommendations with units and safety margins, and add feedback-driven correction loop from farmer outcomes.

- **Smart Agriculture: IoT‑Driven Soil Monitoring and Fertilizer Recommendation with CNN and Bidirectional GRU Models** (2024)
  - Link: Semantic Scholar listing / IEEE conference
  - Methods: Real-time IoT sensor ingestion; CNN + BiGRU for sequence prediction and fertilizer suggestion.
  - What we'll use: real-time ingestion pipeline and model topology for sensor sequences.
  - How we improve: add calibration against lab soil tests, anomaly detection for sensor faults, and closed-loop evaluation to update recommendations after applying fertilizer.

---

**Forum (NLP / moderation / info extraction)**

- **Overview of the 9th Social Media Mining for Health Applications (#SMM4H) Shared Tasks at ACL 2024**
  - Link: https://www.aclanthology.org/2024.smm4h-1.40.pdf
  - Methods: Benchmarks and methods for noisy social media content classification, labeling, and extraction.
  - What we'll use: evaluation approaches, robust preprocessing for noisy user text, and model types that handle short user posts.
  - How we improve: adapt shared-task methods to agricultural domain, build domain-specific NER and toxicity classifiers, and implement lightweight moderation + RAG pipelines for automated answers.

- **Syntax Savants‑UA at IberLEF 2024: Leveraging FLAN‑T5‑XXL for Automatic 5W1H Identification in Text** (IberLEF / CEUR 2024)
  - Link: https://ceur-ws.org/Vol-3756/FLARES2024_paper3.pdf
  - Methods: Instruction‑tuned LLM (FLAN‑T5‑XXL) for structured information extraction (5W1H) from text.
  - What we'll use: approach pattern for extracting structured problem descriptions (who/when/where/what/why/how) from forum posts.
  - How we improve: use smaller instruction‑tuned models with retrieval‑augmentation (RAG) and run-the-loop user corrections to keep latency and cost acceptable.

---

**Crop Price Tracker (Forecasting & Alerts)**

- **Temporal Fusion Transformer (TFT) — multi‑horizon forecasting (reference method)**
  - Link: Lim, B. & Arik, S. (2020). "Temporal Fusion Transformers for Interpretable Multi‑horizon Time Series Forecasting." (foundational reference for TFT models)
  - Methods: interpretable, multivariate, multi‑horizon time‑series forecasting with attention, gating, and variable selection networks.
  - What we'll use: TFT model pattern for multivariate, multi‑horizon price forecasting across markets and commodities.
  - How we improve: adapt TFT with local market normalization, exogenous inputs (weather, transport, holidays), and quantile outputs for intervals.

- **N‑BEATS — neural basis expansion for forecasting (reference method)**
  - Link: Oreshkin et al., "N‑BEATS: Neural Basis Expansion Analysis for Time Series Forecasting" (2019) — included as a performant multi‑horizon architecture to compare against TFT.
  - Methods: deep, interpretable block‑based forecasting producing point and quantile forecasts.
  - What we'll use: N‑BEATS as an alternative backbone for ensembling and for fast multi‑horizon inference on tabular price series.
  - How we improve: ensemble N‑BEATS with simpler baselines to stabilize short‑horizon forecasts and reduce overfitting on sparse markets.

- **Prophet & XGBoost — strong baselines for seasonality + tabular features**
  - Link: Taylor & Letham, "Forecasting at Scale" (Prophet); Chen & Guestrin, "XGBoost".
  - Methods: Prophet for robust univariate seasonality/trend decomposition; XGBoost for engineered feature regression/classification.
  - What we'll use: baselines and feature‑based blending (holiday effects, lag features, price differentials between markets).
  - How we improve: use these as interpretable baselines in an ensemble that also provides quantiles and conformal calibration.

- **Quantile Forecasting & Calibration (uncertainty)**
  - Methods: quantile regression (pinball loss) and conformal prediction for calibrated intervals.
  - What we'll use: quantile outputs from TFT/N‑BEATS and conformal calibration to guarantee empirical coverage.
  - How we improve: report actionable intervals (10/50/90) and use them for alerts to reduce false alarms.

- **Explainability (SHAP) for tabular inputs and Rationale for Alerts**
  - Link: Lundberg & Lee, "A Unified Approach to Interpreting Model Predictions" (SHAP)
  - Methods: SHAP feature attributions for tree/ensemble models and approximations for neural forecasters.
  - What we'll use: include SHAP explanations for top drivers of forecast changes (e.g., weather, recent price spikes) shown in the UI.
  - How we improve: couple SHAP with simple textual rationale ("expected supply increase due to harvest + transport slowdown") to increase farmer trust.

