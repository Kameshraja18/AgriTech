# 🌾 Farm Assist Web Application

Farm Assist is an innovative web platform designed to empower farmers and agricultural communities with AI-powered tools, real-time insights, and interactive collaboration features.

---

## 🖼️ Preview

Dashboard and feature previews will be added here.

 ---
 
## 🌟 Features

- **Crop Recommendation**  
  Get suggestions for the best crops to cultivate based on soil and weather conditions.

- **Yield Prediction**  
  Predict expected yields using advanced AI models tailored to different crop types.

- **Disease Prediction**  
  Early detection of plant diseases along with treatment and preventive measures.

- **Farmer Connection**  
  Connect with fellow farmers to share experiences, resources, and advice.

- **Shopkeeper Listings**  
  Discover local agricultural product and service providers.

- **Community Chat**  
  Collaborate and discuss challenges, share solutions, and keep up with the latest in agriculture.

- **Plantation Guidance**  
  Access helpful plantation techniques and strategies for better crop growth.

- **Crop Planning**  
  Plan your season with confidence and unlock your farm's true potential for a more profitable and sustainable future.
  
---

## 🚀 Technologies Used

- Frontend: HTML, CSS, JavaScript  
- Backend: Flask (Python)
- AI/ML: scikit-learn, OpenCV, TensorFlow (module-specific)  
- Storage: Local files (database optional)  
- Hosting: Localhost (127.0.0.1); cloud-ready
  
---

## 👥 Team

- K kameshraja — Project Lead, Web Developer, ML Engineer, Backend Developer

---

## ▶️ Run locally (Windows)

1) Create a virtual environment and install dependencies.
2) Copy `.env.example` to `.env` and add keys (optional for AI chat/Firebase).
3) Start the server, then open http://127.0.0.1:5000/.

Notes:
- If you don’t set GEMINI_API_KEY, the chat uses a safe demo reply.
- All static pages are served directly by Flask for easy local testing.

---

## 🌐 Future Scope

- ☁️ Cloud deployment (e.g., Vercel, Heroku)
- 📱 Mobile app integration
- 🌦️ Real-time weather API
- 🤖 AI chatbot for agriculture support
- 🗣️ Support for regional languages

---

## 🔐 Authentication

This app includes two auth options:

- Demo auth in the browser (localStorage) for quick testing
- Production auth in `server/` (Node/Express/MongoDB) with bcrypt + JWT

Use the production auth:
1. Create `server/.env` from `server/.env.example` and set:
  - MONGO_URI, JWT_SECRET, JWT_REFRESH_SECRET, PORT=5050
2. From `AgriTech/server` run:
  - npm install
  - node index.js
3. Flask proxies `/api/auth/*` to the Node service. Override target by setting `AUTH_SERVER_URL` in `AgriTech/.env`.

Endpoints exposed via Flask proxy:
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- POST /api/auth/refresh
- GET  /api/auth/profile (Authorization: Bearer <accessToken>)

The refresh token is stored as an HTTP-only cookie by the Node server.

---

## 🌿 Plant Disease Detection Model

We load PyTorch/TorchScript models from `Plant Disease Detection/` (prefer a `.pth`/TorchScript file and a `classes.txt`).

For a strong baseline, see this public repo:

- leaf-diseases-detect: https://github.com/shukur-alom/leaf-diseases-detect.git

Recommended steps:
- Train a model following their instructions.
- Export a TorchScript `.pth` and `classes.txt` aligned to our loader.
- Place both under `Plant Disease Detection/` and restart Flask.
- Check `/api/tools/health` → `disease_detector_loaded: true`.

We do not embed external repository code here; instead, use exported artifacts to integrate cleanly.

