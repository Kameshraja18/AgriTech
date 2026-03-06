# Plant Disease Detection — Implementation Plan (ViT‑SmartAgri & Mobile‑Friendly KD)

Selected papers
- Barman et al., "ViT‑SmartAgri: Vision Transformer and Smartphone‑Based Plant Disease Detection" (Agronomy, 2024). Link: https://doi.org/10.3390/agronomy14020327
- Chelliah et al., "Mobile‑Friendly Plant Disease Detection and Classification using Metadata and Asymmetric Knowledge Distillation" (ICAICCIT 2024). IEEE DOI: 10.1109/ICAICCIT64383.2024.10912090

Goal
- Produce a mobile‑capable, accurate plant disease detection pipeline with a lightweight student model for on‑device inference, robust to phone-camera variation, and with explainability and few‑shot onboarding for new crops.

High‑level approach
1. Teacher model: start from a high‑accuracy ViT (pretrained on ImageNet + PlantVillage fine‑tune) as the teacher.
2. Student model: MobileNetV3 / MobileViT as mobile student; apply asymmetric knowledge distillation (teacher provides soft labels + intermediate feature guidance) and metadata fusion (GPS, timestamp, device info).
3. Robustness: use self‑supervised pretraining (MoCo/SimCLR) on unlabeled field images, aggressive photometric augmentation, and synthetic domain mixing to bridge lab→field gap.
4. Explainability: integrate Grad‑CAM and simple saliency overlays in the app; export top‑k features and metadata that influenced the decision.
5. Few‑shot adaptation: add a small on‑device fine‑tuner (linear head or adapter) to adapt to a new farm/crop with 10–50 labeled examples.
6. Compression & deploy: mixed‑precision + pruning + TFLite quantization; provide an ONNX fallback for server inference.

Repository integration
- Add `Plant Disease Detection/` module:
  - `models/teacher/` — ViT training and weights
  - `models/student/` — Mobile student + distillation scripts
  - `data/` — preprocessing, augmentation, few‑shot utils
  - `deploy/mobile/` — TFLite conversion, Android integration notes
  - `explain/gradcam.py` — Grad‑CAM wrappers for visual explanations

Data
- Use `Plant Village` (available in repo references) as base training set; collect local field images (project `Plant Disease Detection/` contains some assets).
- Augment with synthetic lighting/camera transforms and domain mixed examples.

Implementation steps (concrete)
1. Teacher baseline (2–3 days)
   - Fine‑tune ViT on PlantVillage tomato subset and report baseline metrics.
2. Distillation pipeline (3–4 days)
   - Implement asymmetric KD: soft targets (temperature‑scaled logits), and feature‑map matching at selected layers.
   - Train MobileNetV3 student and measure accuracy/latency tradeoffs.
3. Robust pretraining & augmentation (2 days)
   - Run self‑supervised pretraining on unlabeled field images (or use pretrained checkpoints), add domain mixing augmentation scripts.
4. Explainability & few‑shot (2 days)
   - Add Grad‑CAM implementation; add few‑shot adapter training script to quickly adapt student on small sample.
5. Compression & mobile deployment (2 days)
   - Convert to TFLite (int8 if feasible), test inference on Android emulator or small ARM device; measure latency and accuracy drop.

Evaluation
- Metrics: accuracy, precision/recall per disease class, inference latency, model size, on‑device memory, explanation usefulness (qualitative).
- Baselines: ViT teacher (accuracy), MobileNet student without KD (latency/accuracy gap), and published numbers from the two papers.

Dependencies
- Python 3.9+, PyTorch (training), TensorFlow/TFLite for mobile export, timm, torchvision, numpy, pandas, albumentations, onnx, onnxruntime, grad‑cam implementation.



```bash
python Plant\ Disease\ Detection/models/teacher/train_vit.py --data data/plantvillage --out models/teacher/vit.pt
```

- Distill student (example):

```bash
python Plant\ Disease\ Detection/models/student/distill.py --teacher models/teacher/vit.pt --data data/plantvillage --out models/student/mobilenet_distilled.pt
```

Deliverables & timeline
- Prototype student model + Grad‑CAM + TFLite: 2–3 weeks (prototype usable on emulator).
- Optional: few‑shot onboarding UI + field test logs: additional 1 week.

Improvements vs. the papers
- Combine ViT accuracy with asymmetric KD + self‑supervised pretraining for better domain transfer than ViT alone.
- Add metadata fusion (GPS, time) to reduce false positives and contextual errors.
- Provide few‑shot adapter for on‑farm adaptation (faster than full retraining).
- Prioritize compression and real‑device latency testing; publish size/latency vs. accuracy tradeoffs.
