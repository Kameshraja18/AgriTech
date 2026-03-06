# 🌾 Farm Assist - Project Overview & Source Analysis

**Farm Assist** is an advanced, AI-powered agricultural platform designed to empower farmers with data-driven insights. It combines traditional Machine Learning (ML) for predictive analysis with Generative AI (LLMs) for advisory services, wrapped in a modern web application.

---

## 🚀 What It Gives (Key Services)

The project offers a suite of tools categorized into three main pillars:

### 1. 🧠 Predictive Intelligence (Machine Learning)
These tools use historical data and trained models to provide scientific estimates.
- **Crop Recommendation**:
  - *Input*: N-P-K values, Temperature, Humidity, pH, Rainfall.
  - *Output*: The most suitable crop to grow.
  - *Tech*: Random Forest Classifier.
- **Yield Prediction**:
  - *Input*: Crop, Season, State, Area, Rainfall.
  - *Output*: Estimated production tonnage.
  - *Tech*: XGBoost Regressor.
- **Plant Disease Detection**:
  - *Input*: Photo of a plant leaf.
  - *Output*: Diagnosis of the disease (or "Healthy") + Confidence score.
  - *Tech*: Deep Learning (PyTorch/Keras CNNs) or Computer Vision analysis.

### 2. 🤖 Generative AI Advisory
These features leverage Large Language Models (LLMs) to understand context and generate human-like advice.
- **Smart Crop Planner**: Generates a complete seasonal farming guide (timeline, fertilizer schedule, care tips) based on soil and climate.
- **AI Assistant (Chat)**: A 24/7 chatbot for general agricultural queries.
- **Loan Eligibility Advisor**: Analyzes farmer profiles to suggest applicable Indian government loans and subsidies.
- **Fertilizer Advisor**: Calculates specific fertilizer dosages based on soil test results and crop needs.

### 3. 🌐 Platform Features
- **Secure Authentication**: User registration and login functionality.
- **Community & Market**: Interfaces for farmers to connect and shopkeepers to list products.
- **Dashboard**: A central hub to access all tools.

---

## 🛠️ What We Use (Technology Stack)

The project leverages a **Hybrid Architecture** combining Python for Data Science and Node.js for scalability.

### **Frontend** (User Interface)
- **Languages**: HTML5, CSS3, JavaScript (Vanilla).
- **Styling**: Custom flexible CSS (responsive mobile-first design) with a Dark/Light content theme.
- **Libraries**: FontAwesome (Icons), Google Fonts.

### **Backend** (Core Application)
- **Framework**: **Flask (Python)**.
- **Role**:
  - Serves the frontend static files.
  - Hosts the ML Inference APIs (`/api/tools/...`).
  - Acts as a **Reverse Proxy** to the Node.js Auth server.
  - Manages Generative AI client connections (Google Gemini).

### **Backend** (Authentication Microservice)
- **Location**: `/server` directory.
- **Framework**: **Node.js + Express**.
- **Database**: **MongoDB** (via Mongoose).
- **Security**:
  - `bcrypt`: For password hashing.
  - `jsonwebtoken` (JWT): For secure session management.
  - `cookie-parser`: Secure HTTP-only cookies.

### **Artificial Intelligence & Machine Learning**
- **Libraries**:
  - `scikit-learn`: Random Forest models.
  - `xgboost`: Gradient boosting for yield prediction.
  - `torch` & `tensorflow/keras`: Deep learning for disease detection.
  - `opencv-python` (cv2): Image processing.
  - `google-generativeai`: Client for accessing Gemini LLM.

---

## 📂 Project Structure Analysis

Here is the "Source" map of the project files:

| Directory / File | Purpose |
| :--- | :--- |
| **`app.py`** | **The Brain.** Main Flask server that runs the app, loads models, and handles API requests. |
| `index.html` | The landing page of the website. |
| `tools.html` | The main dashboard hosting the interactive tools. |
| **`server/`** | Contains the independent Node.js authentication server. |
| `Crop Recommendation/` | Contains the `rf_model.pkl` and training notebooks. |
| `Crop Yield Prediction/` | Contains the `xgb_crop_model.pkl` and encoders. |
| `Disease prediction/` | Hosting for the image classification models. |
| `requirements.txt` | Python dependency list. |
| `style.css` / `theme.css` | Global styles for the application. |

---

## 🔄 How It Works (Data Flow)

1.  **User Access**: User opens `localhost:5000` (Flask).
2.  **Login**: Request is proxied from Flask → Node Server → MongoDB.
3.  **Tool Usage (e.g., Yield Pred)**:
    - User submits form data.
    - Flask receives JSON.
    - Flask loads `xgb_crop_model.pkl`.
    - Returns prediction to Frontend.
4.  **AI Usage (e.g., Chat)**:
    - Flask receives text.
    - Sends prompt to **Google Gemini API**.
    - Returns AI response.

---
**Summary**: This is a robust "Agri-Tech" solution designed to be scalable (Cloud-ready) while currently running effectively as a local hybrid application.
