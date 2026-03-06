"""Plant disease class labels and descriptions.

This module exists to provide a stable, version-controlled source of truth for
label order and human-readable guidance.

Note:
- Model accuracy depends heavily on using the exact same label order during
  training and inference.
- If you train a new model, prefer generating a `classes.txt` next to the
  exported TorchScript model (see `Plant Disease Detection/export_torchscript.py`).
"""

# Canonical PlantVillage-style labels (38 classes).
# If your trained model uses a different subset or naming, provide `classes.txt`.
CLASS_NAMES = [
    'Apple___Apple_scab',
    'Apple___Black_rot',
    'Apple___Cedar_apple_rust',
    'Apple___healthy',
    'Blueberry___healthy',
    'Cherry___Powdery_mildew',
    'Cherry___healthy',
    'Corn___Cercospora_leaf_spot',
    'Corn___Common_rust',
    'Corn___Northern_Leaf_Blight',
    'Corn___healthy',
    'Grape___Black_rot',
    'Grape___Esca',
    'Grape___Leaf_blight',
    'Grape___healthy',
    'Orange___Haunglongbing',
    'Peach___Bacterial_spot',
    'Peach___healthy',
    'Pepper___Bacterial_spot',
    'Pepper___healthy',
    'Potato___Early_blight',
    'Potato___Late_blight',
    'Potato___healthy',
    'Raspberry___healthy',
    'Soybean___healthy',
    'Squash___Powdery_mildew',
    'Strawberry___Leaf_scorch',
    'Strawberry___healthy',
    'Tomato___Bacterial_spot',
    'Tomato___Early_blight',
    'Tomato___Late_blight',
    'Tomato___Leaf_Mold',
    'Tomato___Septoria_leaf_spot',
    'Tomato___Spider_mites',
    'Tomato___Target_Spot',
    'Tomato___Yellow_Leaf_Curl_Virus',
    'Tomato___Tomato_mosaic_virus',
    'Tomato___healthy',
]

CLASS_DESCRIPTIONS = {
    'Apple___Apple_scab': 'Fungal scab lesions on leaves/fruit. Remove infected debris, improve airflow, and use a labeled fungicide if needed.',
    'Apple___Black_rot': 'Dark rotten spots/cankers. Prune infected branches, remove mummified fruit, and use protective sprays as recommended locally.',
    'Apple___Cedar_apple_rust': 'Orange spots from rust. Remove nearby juniper hosts where feasible and apply fungicides during infection periods.',
    'Apple___healthy': 'No visible disease symptoms detected.',

    'Blueberry___healthy': 'No visible disease symptoms detected.',

    'Cherry___Powdery_mildew': 'White powdery growth on leaves. Reduce humidity, improve airflow, and apply sulfur or other labeled fungicide.',
    'Cherry___healthy': 'No visible disease symptoms detected.',

    'Corn___Cercospora_leaf_spot': 'Gray leaf spot. Rotate crops, use resistant hybrids, and apply fungicide if pressure is high.',
    'Corn___Common_rust': 'Rust pustules on leaves. Use resistant varieties and fungicide when recommended.',
    'Corn___Northern_Leaf_Blight': 'Elongated lesions. Use resistant hybrids, rotate, and apply fungicide if needed.',
    'Corn___healthy': 'No visible disease symptoms detected.',

    'Grape___Black_rot': 'Brown/black spots on leaves/fruit. Remove infected material and use a labeled fungicide program.',
    'Grape___Esca': 'Trunk disease symptoms. Prune out infected wood; manage vine stress. Consult local viticulture guidance.',
    'Grape___Leaf_blight': 'Leaf blight symptoms. Remove infected leaves and consider protective sprays based on local advice.',
    'Grape___healthy': 'No visible disease symptoms detected.',

    'Orange___Haunglongbing': 'Citrus greening. Manage insect vectors and follow local quarantine/extension guidance.',

    'Peach___Bacterial_spot': 'Bacterial leaf/fruit spots. Use resistant varieties, reduce leaf wetness, and follow local spray programs.',
    'Peach___healthy': 'No visible disease symptoms detected.',

    'Pepper___Bacterial_spot': 'Bacterial spotting. Use clean seed, avoid overhead irrigation, and consider copper-based sprays where appropriate.',
    'Pepper___healthy': 'No visible disease symptoms detected.',

    'Potato___Early_blight': 'Concentric ring lesions. Remove infected foliage and use fungicides as recommended.',
    'Potato___Late_blight': 'Rapidly spreading blight. Remove infected plants and use fungicides immediately per local guidance.',
    'Potato___healthy': 'No visible disease symptoms detected.',

    'Raspberry___healthy': 'No visible disease symptoms detected.',
    'Soybean___healthy': 'No visible disease symptoms detected.',

    'Squash___Powdery_mildew': 'Powdery mildew. Improve airflow and apply sulfur or other labeled fungicide.',

    'Strawberry___Leaf_scorch': 'Leaf scorch. Remove infected leaves and improve airflow; use fungicides if recommended.',
    'Strawberry___healthy': 'No visible disease symptoms detected.',

    'Tomato___Bacterial_spot': 'Bacterial leaf spots. Avoid overhead watering; consider copper sprays where appropriate.',
    'Tomato___Early_blight': 'Target-like lesions. Remove infected leaves and use fungicide if needed.',
    'Tomato___Late_blight': 'Water-soaked lesions. Remove plants and treat promptly per local guidance.',
    'Tomato___Leaf_Mold': 'Mold on underside in humid conditions. Reduce humidity and use labeled fungicide.',
    'Tomato___Septoria_leaf_spot': 'Small circular spots. Remove lower infected leaves and use fungicides regularly if needed.',
    'Tomato___Spider_mites': 'Mite damage with stippling/webbing. Wash leaves, use miticides/biocontrol as appropriate.',
    'Tomato___Target_Spot': 'Concentric rings. Improve airflow and use fungicide if needed.',
    'Tomato___Yellow_Leaf_Curl_Virus': 'Viral yellow curl. Control whiteflies and remove infected plants.',
    'Tomato___Tomato_mosaic_virus': 'Mosaic pattern. Use clean seed, sanitize tools, and remove infected plants.',
    'Tomato___healthy': 'No visible disease symptoms detected.',
}
