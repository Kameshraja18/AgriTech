import os
import pandas as pd
from pathlib import Path
import joblib
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import OrdinalEncoder, LabelEncoder

BASE = Path(__file__).resolve().parent
DATA = BASE.parent / 'data' / 'fertilizer_dataset.csv'
OUTDIR = BASE.parent / 'saved_model'
OUTDIR.mkdir(exist_ok=True)

print('Loading dataset from', DATA)
df = pd.read_csv(DATA)
# Clean column names
df.columns = [c.strip() for c in df.columns]
# Features and target
features = ['Temparature','Humidity','Moisture','Soil Type','Crop Type','Nitrogen','Potassium','Phosphorous']
target = 'Fertilizer Name'

# Keep rows without missing
df = df.dropna(subset=features + [target])

# Encoders for categorical cols
soil_enc = OrdinalEncoder()
crop_enc = OrdinalEncoder()
label_enc = LabelEncoder()

X_cat = df[['Soil Type','Crop Type']].astype(str)
soil_enc.fit(X_cat[['Soil Type']])
crop_enc.fit(X_cat[['Crop Type']])

# Numeric features
X_num = df[['Temparature','Humidity','Moisture','Nitrogen','Potassium','Phosphorous']].astype(float)
# Transform categorical
soil_t = soil_enc.transform(X_cat[['Soil Type']])
crop_t = crop_enc.transform(X_cat[['Crop Type']])

import numpy as np
X = np.hstack([X_num.values, soil_t, crop_t])

y = label_enc.fit_transform(df[target].astype(str))

print('Training model on', X.shape[0], 'rows,', X.shape[1], 'features')
clf = RandomForestClassifier(n_estimators=100, random_state=42)
clf.fit(X, y)

# Save artifacts
joblib.dump(clf, OUTDIR / 'fertilizer_model.pkl')
joblib.dump(soil_enc, OUTDIR / 'soil_encoder.pkl')
joblib.dump(crop_enc, OUTDIR / 'crop_encoder.pkl')
joblib.dump(label_enc, OUTDIR / 'fertilizer_encoder.pkl')

print('Saved model and encoders to', OUTDIR)

# Write a tiny README for saved_model
with open(OUTDIR / 'README.txt', 'w', encoding='utf-8') as fh:
    fh.write('Saved model artifacts for Fertiliser Recommendation System\n')
    fh.write('Files:\n')
    fh.write(' - fertilizer_model.pkl\n')
    fh.write(' - soil_encoder.pkl\n')
    fh.write(' - crop_encoder.pkl\n')
    fh.write(' - fertilizer_encoder.pkl\n')

print('Done')
