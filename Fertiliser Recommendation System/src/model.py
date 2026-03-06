# src/model.py

import joblib
import pandas as pd

# src/model.py

import os
import joblib
import pandas as pd

# Resolve saved_model folder relative to this file so imports work regardless of cwd
THIS_DIR = os.path.dirname(os.path.abspath(__file__))
SAVED_DIR = os.path.normpath(os.path.join(THIS_DIR, '..', 'saved_model'))

# Load model and encoders (use absolute paths to avoid cwd-relative issues)
model = joblib.load(os.path.join(SAVED_DIR, 'fertilizer_model.pkl'))
soil_encoder = joblib.load(os.path.join(SAVED_DIR, 'soil_encoder.pkl'))
crop_encoder = joblib.load(os.path.join(SAVED_DIR, 'crop_encoder.pkl'))
fertilizer_encoder = joblib.load(os.path.join(SAVED_DIR, 'fertilizer_encoder.pkl'))

def decode_fertilizer(encoded_label):
    return fertilizer_encoder.inverse_transform([encoded_label])[0]


def predict_fertilizer(temparature, humidity, moisture, soil_type, crop_type, nitrogen, potassium, phosphorous):
    # Encode categorical inputs (encoders expect 2D arrays)
    soil_type_encoded = soil_encoder.transform([[soil_type]])[0]
    crop_type_encoded = crop_encoder.transform([[crop_type]])[0]

    # Create input data matching the training feature order used by the trainer:
    # [Temparature, Humidity, Moisture, Nitrogen, Potassium, Phosphorous, Soil_enc, Crop_enc]
    import numpy as _np
    input_vec = _np.array([[
        float(temparature), float(humidity), float(moisture),
        float(nitrogen), float(potassium), float(phosphorous),
        soil_type_encoded[0] if hasattr(soil_type_encoded, '__len__') else float(soil_type_encoded),
        crop_type_encoded[0] if hasattr(crop_type_encoded, '__len__') else float(crop_type_encoded)
    ]])

    # Predict and decode fertilizer name
    pred = model.predict(input_vec)[0]
    return decode_fertilizer(pred)


def predict_top_n(temparature, humidity, moisture, soil_type, crop_type, nitrogen, potassium, phosphorous, n=3):
    """Return top-n fertilizer names with probabilities as list of dicts: [{'label':str,'prob':float}, ...]"""
    import numpy as _np
    # reuse vector building from predict_fertilizer
    soil_type_encoded = soil_encoder.transform([[soil_type]])[0]
    crop_type_encoded = crop_encoder.transform([[crop_type]])[0]
    input_vec = _np.array([[
        float(temparature), float(humidity), float(moisture),
        float(nitrogen), float(potassium), float(phosphorous),
        soil_type_encoded[0] if hasattr(soil_type_encoded, '__len__') else float(soil_type_encoded),
        crop_type_encoded[0] if hasattr(crop_type_encoded, '__len__') else float(crop_type_encoded)
    ]])

    if not hasattr(model, 'predict_proba'):
        # fallback: single prediction
        lab = decode_fertilizer(model.predict(input_vec)[0])
        return [{'label': lab, 'prob': 1.0}]

    probs = model.predict_proba(input_vec)[0]
    # get top-n indices (highest probability first)
    idxs = list(_np.argsort(probs)[::-1][:n])
    result = []
    for i in idxs:
        try:
            lab = fertilizer_encoder.inverse_transform([i])[0]
        except Exception:
            lab = str(i)
        result.append({'label': lab, 'prob': float(probs[i])})
    return result
