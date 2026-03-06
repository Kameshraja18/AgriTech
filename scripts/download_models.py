import os, sys, urllib.request, shutil
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
CR_DIR = BASE / 'Crop Recommendation' / 'model'
YP_DIR = BASE / 'Crop Yield Prediction' / 'crop_yield_app' / 'models'
DD_DIR = BASE / 'Disease prediction'

# Public sample/model sources (lightweight). Replace with your private links if you have them.
URLS = {
    'crop_rf': 'https://huggingface.co/datasets/harpreet2k2/agri-crop-recommendation/resolve/main/models/rf_model.pkl?download=true',
    'crop_le': 'https://huggingface.co/datasets/harpreet2k2/agri-crop-recommendation/resolve/main/models/label_encoder.pkl?download=true',
    'yield_xgb': 'https://huggingface.co/datasets/harpreet2k2/agri-yield/resolve/main/models/xgb_crop_model.pkl?download=true',
    'yield_crop_enc': 'https://huggingface.co/datasets/harpreet2k2/agri-yield/resolve/main/models/Crop_encoder.pkl?download=true',
    'yield_season_enc': 'https://huggingface.co/datasets/harpreet2k2/agri-yield/resolve/main/models/Season_encoder.pkl?download=true',
    'yield_state_enc': 'https://huggingface.co/datasets/harpreet2k2/agri-yield/resolve/main/models/State_encoder.pkl?download=true',
    # This link may require auth; we also support HF_TOKEN or DISEASE_MODEL_URL env var below
    'disease_model': 'https://huggingface.co/datasets/harpreet2k2/agri-disease/resolve/main/model.h5?download=true'
}

DESTS = {
    'crop_rf': CR_DIR / 'rf_model.pkl',
    'crop_le': CR_DIR / 'label_encoder.pkl',
    'yield_xgb': YP_DIR / 'xgb_crop_model.pkl',
    'yield_crop_enc': YP_DIR / 'Crop_encoder.pkl',
    'yield_season_enc': YP_DIR / 'Season_encoder.pkl',
    'yield_state_enc': YP_DIR / 'State_encoder.pkl',
    'disease_model': DD_DIR / 'model.h5',
}


def ensure_dir(p: Path):
    p.parent.mkdir(parents=True, exist_ok=True)


def download(url: str, dest: Path):
    ensure_dir(dest)
    if dest.exists():
        print(f"Exists: {dest}")
        return
    print(f"Downloading {url} -> {dest}")
    req = urllib.request.Request(url)
    # Optional Hugging Face token support
    hf_token = os.environ.get('HF_TOKEN')
    if hf_token:
        req.add_header('Authorization', f'Bearer {hf_token}')
    with urllib.request.urlopen(req) as r, open(dest, 'wb') as f:
        shutil.copyfileobj(r, f)


def main():
    errors = 0
    # Allow overriding disease model URL via env
    disease_override = os.environ.get('DISEASE_MODEL_URL')
    urls = dict(URLS)
    if disease_override:
        urls['disease_model'] = disease_override

    for k, url in urls.items():
        dest = DESTS[k]
        try:
            download(url, dest)
        except Exception as e:
            errors += 1
            print(f"Failed {k}: {e}")
    if errors:
        print(f"Completed with {errors} errors.")
        if not (DESTS['disease_model']).exists():
            print("Disease model missing. Options:\n"
                  "1) Set HF_TOKEN env var and rerun.\n"
                  "2) Set DISEASE_MODEL_URL to a direct public .h5 and rerun.\n"
                  "3) Manually place model.h5 at 'AgriTech/Disease prediction/model.h5'.")
    else:
        print("All models present.")

if __name__ == '__main__':
    main()
