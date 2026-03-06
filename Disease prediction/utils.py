# utils.py - PyTorch Plant Disease Detection
import numpy as np
import torch
import torch.nn as nn
from torchvision import transforms
from PIL import Image
import os
import sys

# Class labels - 38 plant disease classes
class_names = [
    'Apple___Apple_scab', 'Apple___Black_rot', 'Apple___Cedar_apple_rust', 'Apple___healthy',
    'Blueberry___healthy',
    'Cherry___Powdery_mildew', 'Cherry___healthy',
    'Corn___Cercospora_leaf_spot', 'Corn___Common_rust', 'Corn___Northern_Leaf_Blight', 'Corn___healthy',
    'Grape___Black_rot', 'Grape___Esca', 'Grape___Leaf_blight', 'Grape___healthy',
    'Orange___Haunglongbing', 'Orange___healthy',
    'Peach___Bacterial_shot_hole', 'Peach___healthy',
    'Pepper___Bacterial_spot', 'Pepper___healthy',
    'Potato___Early_blight', 'Potato___Late_blight', 'Potato___healthy',
    'Raspberry___healthy',
    'Soybean___healthy',
    'Squash___Powdery_mildew', 'Squash___healthy',
    'Strawberry___Leaf_scorch', 'Strawberry___healthy',
    'Tomato___Bacterial_spot', 'Tomato___Early_blight', 'Tomato___Late_blight',
    'Tomato___Leaf_Mold', 'Tomato___Septoria_leaf_spot', 'Tomato___Spider_mites',
    'Tomato___Target_Spot', 'Tomato___Yellow_Leaf_Curl_Virus', 'Tomato___Tomato_mosaic_virus',
    'Tomato___healthy'
]

class_descriptions = {
    'Apple___Apple_scab': 'Apple scab is a fungal infection. Treatment: Use resistant varieties, apply fungicides, improve air circulation.',
    'Apple___Black_rot': 'Black rot causes dark cankers. Treatment: Remove infected fruit/branches, apply copper fungicides.',
    'Apple___Cedar_apple_rust': 'Orange-red spots on leaves. Treatment: Remove infected leaves, apply fungicides, eliminate cedar trees nearby.',
    'Apple___healthy': 'Your apple plant is healthy! Continue regular monitoring.',
    'Blueberry___healthy': 'Your blueberry plant is healthy! Maintain consistent watering.',
    'Cherry___Powdery_mildew': 'White powder on leaves. Treatment: Apply sulfur fungicides, improve air circulation.',
    'Cherry___healthy': 'Your cherry plant is healthy!',
    'Corn___Cercospora_leaf_spot': 'Gray leaf spot on corn. Treatment: Use resistant hybrids, rotate crops, apply fungicides.',
    'Corn___Common_rust': 'Rust pustules on leaves. Treatment: Use resistant varieties, improve spacing, apply fungicides.',
    'Corn___Northern_Leaf_Blight': 'Long elliptical lesions. Treatment: Plant resistant varieties, rotate crops, apply fungicides.',
    'Corn___healthy': 'Your corn is healthy!',
    'Grape___Black_rot': 'Brown spots on fruit. Treatment: Remove infected berries, improve air circulation, apply sulfur.',
    'Grape___Esca': 'Wood decay and wilting. Treatment: Prune infected canes, apply wound sealant, improve drainage.',
    'Grape___Leaf_blight': 'Brown spots with halos. Treatment: Remove infected leaves, apply fungicides.',
    'Grape___healthy': 'Your grapevine is healthy!',
    'Orange___Haunglongbing': 'Citrus greening disease. Treatment: Control insect vectors, remove infected trees, quarantine.',
    'Orange___healthy': 'Your orange tree is healthy!',
    'Peach___Bacterial_shot_hole': 'Angular brown spots. Treatment: Apply copper fungicides, improve drainage.',
    'Peach___healthy': 'Your peach tree is healthy!',
    'Pepper___Bacterial_spot': 'Small brown spots with halos. Treatment: Use copper fungicides, improve air circulation.',
    'Pepper___healthy': 'Your pepper plant is healthy!',
    'Potato___Early_blight': 'Brown spots on lower leaves. Treatment: Remove infected leaves, apply fungicides, use resistant varieties.',
    'Potato___Late_blight': 'Water-soaked spots. Treatment: Apply fungicides immediately, remove infected foliage.',
    'Potato___healthy': 'Your potato plant is healthy!',
    'Raspberry___healthy': 'Your raspberry plant is healthy!',
    'Soybean___healthy': 'Your soybean plant is healthy!',
    'Squash___Powdery_mildew': 'White powder. Treatment: Apply sulfur fungicides, improve air circulation.',
    'Squash___healthy': 'Your squash plant is healthy!',
    'Strawberry___Leaf_scorch': 'Brown patches on leaves. Treatment: Remove infected leaves, improve air circulation.',
    'Strawberry___healthy': 'Your strawberry plant is healthy!',
    'Tomato___Bacterial_spot': 'Greasy brown spots. Treatment: Use copper sprays, improve air circulation.',
    'Tomato___Early_blight': 'Target-like rings on leaves. Treatment: Remove infected leaves, apply fungicides.',
    'Tomato___Late_blight': 'Water-soaked spots. Treatment: Apply fungicides immediately, remove plants.',
    'Tomato___Leaf_Mold': 'Yellow spots with mold underneath. Treatment: Reduce humidity, apply fungicides.',
    'Tomato___Septoria_leaf_spot': 'Small circular spots. Treatment: Remove infected leaves, apply fungicides regularly.',
    'Tomato___Spider_mites': 'Fine webbing and stippling. Treatment: Spray with water, use neem oil.',
    'Tomato___Target_Spot': 'Concentric rings on leaves. Treatment: Remove foliage, apply fungicides, rotate crops.',
    'Tomato___Yellow_Leaf_Curl_Virus': 'Curled yellow leaves. Treatment: Control whiteflies, remove infected plants immediately.',
    'Tomato___Tomato_mosaic_virus': 'Mosaic pattern. Treatment: Use virus-free seeds, remove infected plants.',
    'Tomato___healthy': 'Your tomato plant is healthy! Continue monitoring.'
}

def load_pytorch_model(model_path):
    """Load PyTorch plant disease model"""
    try:
        device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        model = torch.load(model_path, map_location=device)
        model.eval()
        return model, device
    except Exception as e:
        print(f"Error loading PyTorch model: {e}")
        raise

def predict_image_pytorch(model, device, img_path):
    """Predict disease from image using PyTorch model"""
    transform = transforms.Compose([
        transforms.Resize((256, 256)),
        transforms.CenterCrop(224),
        transforms.ToTensor(),
        transforms.Normalize(
            mean=[0.485, 0.456, 0.406],
            std=[0.229, 0.224, 0.225]
        )
    ])
    
    try:
        image = Image.open(img_path).convert('RGB')
        image_tensor = transform(image).unsqueeze(0).to(device)
        
        with torch.no_grad():
            outputs = model(image_tensor)
            probabilities = torch.nn.functional.softmax(outputs, dim=1)
            confidence, predicted_index = torch.max(probabilities, 1)
        
        predicted_class = class_names[predicted_index.item()]
        confidence_score = confidence.item() * 100
        description = class_descriptions.get(predicted_class, "No description available.")
        
        return predicted_class, description, confidence_score
    except Exception as e:
        print(f"Error during prediction: {e}")
        raise