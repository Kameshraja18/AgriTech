from flask import Flask, request, jsonify, send_from_directory, render_template
import traceback
import os
import re
import sys
import uuid
import base64
import functools
import joblib
import numpy as np
import importlib.util
from flask_cors import CORS
import shutil
import shutil
from dotenv import load_dotenv
import requests

# Heavy/optional dependencies are best-effort so Vercel deploys with a slim set
try:
    import tensorflow as tf  # noqa: F401
except Exception:
    tf = None

try:
    import keras  # noqa: F401
except Exception:
    keras = None

try:
    import cv2  # noqa: F401
except Exception:
    cv2 = None

try:
    import matplotlib.pyplot as plt  # noqa: F401
except Exception:
    plt = None

try:
    import seaborn as sns  # noqa: F401
except Exception:
    sns = None

try:
    import torch  # noqa: F401
    import torchvision  # noqa: F401
except Exception:
    torch = None
    torchvision = None

# Prefer modern Google GenAI client; fallback to deprecated package if present
try:
    import google.genai as genai
    GENAI_READY = True
except Exception:
    try:
        import google.generativeai as genai  # Deprecated
        GENAI_READY = hasattr(genai, 'Client')
    except Exception:
        genai = None
        GENAI_READY = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# Load environment variables from project root (more reliable than CWD)
load_dotenv(dotenv_path=os.path.join(BASE_DIR, '.env'))

app = Flask(__name__, template_folder='templates', static_folder='static')
# Allow local development from file://, Live Server (127.0.0.1:5500), and same-origin
CORS(app, resources={r"/*": {"origins": "*"}})

# Upstream Node Auth Server (for production-grade account management)
AUTH_SERVER_URL = os.environ.get('AUTH_SERVER_URL', 'http://127.0.0.1:5050')

# Best-effort: use a local Windows logo file if provided, without overwriting existing project logo
try:
    logo_candidates = [
        os.environ.get('FARMASSIST_LOGO'),
        r'C:\\Users\\Kameshraja K\\Downloads\\original.png'
    ]
    target_dir = os.path.join(BASE_DIR, 'images')
    os.makedirs(target_dir, exist_ok=True)
    target_logo = os.path.join(target_dir, 'logo_new.png')
    if not os.path.exists(target_logo):
        for lp in logo_candidates:
            if lp and os.path.exists(lp):
                shutil.copyfile(lp, target_logo)
                break
except Exception:
    pass

# Attempt to adopt a user-provided logo if present on Windows path
try:
    candidate = r"c:\\Users\\Kameshraja K\\Downloads\\original.png"
    target_dir = os.path.join(BASE_DIR, 'images')
    target = os.path.join(target_dir, 'logo_new.png')
    if os.path.exists(candidate):
        os.makedirs(target_dir, exist_ok=True)
        # Copy if target missing or source is newer
        if (not os.path.exists(target)) or (os.path.getmtime(candidate) > os.path.getmtime(target)):
            shutil.copyfile(candidate, target)
except Exception:
    pass

# Input validation and sanitization functions
def sanitize_input(text):
    """Sanitize user input to prevent XSS and injection attacks"""
    if not text or not isinstance(text, str):
        return ""
    
    # Remove HTML tags
    text = re.sub(r'<[^>]+>', '', text)
    
    # Escape special characters
    text = text.replace('&', '&amp;')
    text = text.replace('<', '&lt;')
    text = text.replace('>', '&gt;')
    text = text.replace('"', '&quot;')
    text = text.replace("'", '&#x27;')
    
    # Limit length
    if len(text) > 1000:
        text = text[:1000]
    
    return text.strip()

def validate_input(data):
    """Validate input data structure and content"""
    if not data:
        return False, "No data provided"
    
    # Check for required fields if needed
    # Add specific validation rules here
    
    return True, "Valid input"

"""
LLM configuration: Prefer Google Gemini if GEMINI_API_KEY is set; otherwise use OpenRouter if OPENROUTER_API_KEY is provided.
Both are optional; offline fallbacks will be used if neither exists.
"""
# Gemini
API_KEY = os.environ.get('GEMINI_API_KEY')
MODEL_ID = os.environ.get('GEMINI_MODEL', 'gemini-2.5-flash')
client = genai.Client(api_key=API_KEY) if (genai and GENAI_READY and API_KEY) else None

# OpenRouter
OR_KEY = os.environ.get('OPENROUTER_API_KEY')
OR_MODEL = os.environ.get('OPENROUTER_MODEL', 'meta-llama/llama-3.1-8b-instruct')
OR_URL = 'https://openrouter.ai/api/v1/chat/completions'

_OR_DEFAULT_MODEL = 'meta-llama/llama-3.1-8b-instruct'

def use_openrouter():
    return bool(OR_KEY)

def or_chat(system: str, user: str) -> str:
    try:
        model_id = (OR_MODEL or _OR_DEFAULT_MODEL).strip()
        payload = {
            "model": model_id,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.7,
        }
        headers = {
            'Authorization': f'Bearer {OR_KEY}',
            'Content-Type': 'application/json'
        }
        r = requests.post(OR_URL, json=payload, timeout=60, headers=headers)
        if not r.ok:
            body_preview = ''
            try:
                body_preview = (r.text or '')[:500]
            except Exception:
                body_preview = ''

            # Common misconfig: OPENROUTER_MODEL set to a UI label instead of a model id
            if r.status_code == 400 and 'not a valid model ID' in (r.text or '') and payload.get('model') != _OR_DEFAULT_MODEL:
                print(f"OpenRouter model id invalid ({payload.get('model')}). Retrying with default model.")
                payload['model'] = _OR_DEFAULT_MODEL
                r = requests.post(OR_URL, json=payload, timeout=60, headers=headers)
            if not r.ok:
                print(f"OpenRouter HTTP error: {getattr(r, 'status_code', 'n/a')} body={body_preview}")
                r.raise_for_status()

        data = r.json()
        return data.get('choices', [{}])[0].get('message', {}).get('content') or ''
    except Exception:
        traceback.print_exc()
        return ''



# MongoDB & Auth Setup
from flask_bcrypt import Bcrypt
from pymongo import MongoClient
import jwt
import datetime

bcrypt = Bcrypt(app)
# Use local MongoDB by default or env variable
MONGO_URI = os.environ.get('MONGO_URI', 'mongodb://localhost:27017/farm_sage_db').strip()
try:
    mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
    # Check connection
    mongo_client.server_info()
    mongo_db = mongo_client.get_database()
    users_collection = mongo_db.users
    print(f"Connected to MongoDB at {MONGO_URI}")
except Exception as e:
    print(f"MongoDB connection failed: {e}")
    users_collection = None
    mongo_db = None

SECRET_KEY = os.environ.get('SECRET_KEY', 'your_secret_key_here_change_in_prod')


# =====================
# Role-based access control (validated via Node /api/auth/profile)
# =====================

def _get_user_from_node():
    """Return (user_dict, error_message). Uses cookies/Authorization from incoming request."""
    try:
        url = f"{AUTH_SERVER_URL}/api/auth/profile"
        headers = {}
        if 'Authorization' in request.headers:
            headers['Authorization'] = request.headers['Authorization']
        # Forward cookies so Node can read accessToken/refreshToken
        resp = requests.get(url, headers=headers, cookies=request.cookies, timeout=10)
        if resp.status_code != 200:
            try:
                body = resp.json()
                msg = body.get('message') or 'Unauthorized'
            except Exception:
                msg = 'Unauthorized'
            return None, msg
        try:
            user = resp.json()
        except Exception:
            user = None
        return user, None
    except Exception as e:
        return None, str(e)


def require_roles(*roles):
    """Decorator to require login.

    Account types have been removed from the site, so role restrictions are
    intentionally not enforced.
    """
    # Keep for back-compat with existing decorators, but allow all access.
    # This makes routes previously protected by roles available to any user
    # (including anonymous) as requested.
    def _decorator(fn):
        @functools.wraps(fn)
        def _wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        return _wrapper

    return _decorator

@app.route('/api/signup', methods=['POST'])
def signup():
    try:
        if users_collection is None:
            return jsonify({"message": "Database not available (Connection failed init)"}), 503
            
        data = request.get_json()
        if not data:
             return jsonify({"message": "No JSON data received"}), 400
             
        name = data.get('name')
        email = data.get('email')
        password = data.get('password')

        if not all([name, email, password]):
            return jsonify({"message": "Missing fields"}), 400

        # Check for existing user
        if users_collection.find_one({"email": email}):
            return jsonify({"message": "User already exists"}), 409

        hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
        
        new_user = {
            "name": name,
            "email": email,
            "password": hashed_password,
            "created_at": datetime.datetime.utcnow()
        }
        
        users_collection.insert_one(new_user)
        return jsonify({"message": "User created successfully"}), 201
    except Exception as e:
        print(f"Signup Error: {e}")
        import traceback
        traceback.print_exc()
        return jsonify({"message": f"Internal Error: {str(e)}"}), 500

@app.route('/api/signin', methods=['POST'])
def signin():
    try:
        if users_collection is None:
            return jsonify({"message": "Database not available"}), 503
            
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')

        user = users_collection.find_one({"email": email})
        
        if user and bcrypt.check_password_hash(user['password'], password):
            token = jwt.encode({
                'user_id': str(user['_id']),
                'exp': datetime.datetime.utcnow() + datetime.timedelta(hours=24)
            }, SECRET_KEY, algorithm="HS256")
            
            return jsonify({
                "token": token,
                "user": {"name": user['name'], "email": user['email']}
            }), 200
            
        return jsonify({"message": "Invalid credentials"}), 401
    except Exception as e:
        print(f"Signin Error: {e}")
        return jsonify({"message": f"Internal Error: {str(e)}"}), 500

@app.route('/auth.html')
@app.route('/auth.html')
def auth_page():
    return render_template('auth.html')

@app.route('/api/firebase-config')
def get_firebase_config():
    """Secure endpoint to provide Firebase configuration to client"""
    return jsonify({
        'apiKey': os.environ.get('FIREBASE_API_KEY'),
        'authDomain': os.environ.get('FIREBASE_AUTH_DOMAIN'),
        'projectId': os.environ.get('FIREBASE_PROJECT_ID'),
        'storageBucket': os.environ.get('FIREBASE_STORAGE_BUCKET'),
        'messagingSenderId': os.environ.get('FIREBASE_MESSAGING_SENDER_ID'),
        'appId': os.environ.get('FIREBASE_APP_ID'),
        'measurementId': os.environ.get('FIREBASE_MEASUREMENT_ID')
    })


@app.route('/process-loan', methods=['POST'])
def process_loan():
    try:
        json_data = request.get_json(force=True)
        
        # Validate and sanitize input
        is_valid, validation_message = validate_input(json_data)
        if not is_valid:
            return jsonify({"status": "error", "message": validation_message}), 400
        
        # Sanitize any text fields in the JSON data
        if isinstance(json_data, dict):
            for key, value in json_data.items():
                if isinstance(value, str):
                    json_data[key] = sanitize_input(value)
        
        print(f"Received JSON: {json_data}")

        prompt = f"""
You are a financial loan eligibility advisor specializing in agricultural loans for farmers in India.

You will be given a JSON object that contains information about a farmer's loan application. The fields in this JSON will vary depending on the loan type (e.g., Crop Cultivation, Farm Equipment, Water Resources, Land Purchase).
You will focus only on loan schemes and eligibility criteria followed by:
1. Indian nationalized banks (e.g., SBI, Bank of Baroda)
2. Private sector Indian banks (e.g., ICICI, HDFC)
3. Regional Rural Banks (RRBs)
4. Cooperative Banks
5. NABARD & government schemes
Do not suggest generic or international financing options.

JSON Data = {json_data}

Your task is to:
1. Identify the loan type and understand which fields are important for assessing that particular loan.
2. Analyze the farmer's provided details and assess their loan eligibility.
3. Highlight areas of strength and areas where the farmer may face challenges.
4. If any critical data is missing from the JSON, point it out clearly.
5. Provide simple and actionable suggestions the farmer can follow to improve eligibility.
6. Suggest the government schemes or subsidies applicable to their loan type.
7. Ensure the tone is clear, supportive, and easy to understand for farmers.
8. Respond in a structured format with labeled sections: Loan Type, Eligibility Status, Loan Range, Improvements, Schemes.
9. **IMPORTANT: Return your response in **Markdown format** with:
Headings for each section (Loan Type, Eligibility Status, Loan Range, Improvements, Schemes)
Bullet points ( - ) for lists.
Do not use "\\n" for newlines. Instead, structure properly.

Do not add assumptions that are not supported by the data provided.
"""

        if not (client or use_openrouter()):
            # Fallback stub when API is not configured
            stub = (
                "## Loan Analysis (Demo)\n\n"
                "- Status: Please configure GEMINI_API_KEY to enable AI analysis.\n"
                "- Tip: Provide accurate income, land size, and purpose to improve eligibility.\n"
                "- Schemes: Kisan Credit Card, NABARD-backed schemes may apply.\n"
            )
            return jsonify({"status": "success", "message": stub}), 200

        reply = ''
        if client:
            response = client.models.generate_content(
                model=MODEL_ID,
                contents=[{"parts": [{"text": prompt}]}]
            )
            reply = response.candidates[0].content.parts[0].text
        else:
            reply = or_chat(
                "You are a financial loan eligibility advisor specializing in agricultural loans for farmers in India.",
                prompt
            )
        if not reply:
            reply = "We couldn't generate an analysis at this time."
        return jsonify({"status": "success", "message": reply}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({"status": "error", "message": str(e)}), 500


# ------------------------
# Shopkeeper listings API
# ------------------------
@app.route('/api/shopkeepers', methods=['GET'])
def api_get_shopkeepers():
    try:
        coll = getattr(mongo_db, 'shopkeepers', None)
        if coll is None:
            return jsonify({'shopkeepers': []}), 200
        docs_cursor = coll.find({})
        docs = []
        for d in docs_cursor:
            d_copy = {k: v for k, v in d.items() if k != '_id'}
            d_copy['_id'] = str(d.get('_id'))
            docs.append(d_copy)
        return jsonify({'shopkeepers': docs}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


@app.route('/api/shopkeepers', methods=['POST'])
@require_roles()
def api_create_shopkeeper():
    try:
        data = request.get_json(force=True)
        ok, msg = validate_input(data)
        if not ok:
            return jsonify({'error': 'bad_request', 'message': msg}), 400

        # Attach owner info (if available from Node auth)
        user, err = _get_user_from_node()
        owner = None
        if user:
            owner = { 'id': user.get('id') or user.get('user_id') or user.get('email'), 'email': user.get('email') }

        doc = {
            'name': sanitize_input(data.get('name') or ''),
            'category': sanitize_input(data.get('category') or 'equipment'),
            'state': sanitize_input(data.get('state') or ''),
            'address': sanitize_input(data.get('address') or ''),
            'phone': sanitize_input(data.get('phone') or ''),
            'services': data.get('services') if isinstance(data.get('services'), list) else [],
            'owner': owner,
            'created_at': datetime.datetime.utcnow()
        }

        coll = getattr(mongo_db, 'shopkeepers', None)
        if coll is None:
            return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

        coll.insert_one(doc)
        return jsonify({'status': 'created', 'shopkeeper': doc}), 201
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


@app.route('/api/shopkeepers/<string:name>', methods=['PUT'])
@require_roles()
def api_update_shopkeeper(name):
    try:
        data = request.get_json(force=True)
        coll = getattr(mongo_db, 'shopkeepers', None)
        if coll is None:
            return jsonify({'error': 'db_unavailable'}), 503

        # Only owner or any logged-in user may update (business rule: open edit for now)
        update = {}
        for k in ('category', 'state', 'address', 'phone', 'services'):
            if k in data:
                update[k] = sanitize_input(data[k]) if isinstance(data[k], str) else data[k]

        if not update:
            return jsonify({'error': 'no_changes'}), 400

        res = coll.update_one({'name': name}, {'$set': update})
        if res.matched_count == 0:
            return jsonify({'error': 'not_found'}), 404
        return jsonify({'status': 'updated'}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


# ------------------------
# Labour marketplace API
# ------------------------
@app.route('/api/labour', methods=['GET'])
def api_get_labour():
    try:
        coll = getattr(mongo_db, 'labour', None)
        if coll is None:
            return jsonify({'labour': []}), 200
        docs_cursor = coll.find({})
        docs = []
        for d in docs_cursor:
            d_copy = {k: v for k, v in d.items() if k != '_id'}
            d_copy['_id'] = str(d.get('_id'))
            docs.append(d_copy)
        return jsonify({'labour': docs}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


@app.route('/api/labour/jobs', methods=['GET'])
def api_get_labour_jobs():
    try:
        coll = getattr(mongo_db, 'labour', None)
        if coll is None:
            return jsonify({'items': []}), 200
        docs = []
        for d in coll.find({}):
            d_copy = {k: v for k, v in d.items() if k != '_id'}
            d_copy['_id'] = str(d.get('_id'))
            docs.append(d_copy)
        return jsonify({'items': docs}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'message': str(e)}), 500


@app.route('/api/labour/jobs', methods=['POST'])
@require_roles()
def api_create_labour_job():
    # Reuse create logic but return item under 'item' for frontend
    try:
        data = request.get_json(force=True)
        ok, msg = validate_input(data)
        if not ok:
            return jsonify({'message': msg}), 400

        user, err = _get_user_from_node()
        owner = None
        if user:
            owner = { 'id': user.get('id') or user.get('user_id') or user.get('email'), 'email': user.get('email') }

        doc = {
            'workType': sanitize_input(data.get('workType') or ''),
            'peopleCount': data.get('peopleCount') or 0,
            'date': sanitize_input(data.get('date') or ''),
            'duration': data.get('duration') or 1,
            'village': sanitize_input(data.get('village') or ''),
            'location': sanitize_input(data.get('location') or ''),
            'address': sanitize_input(data.get('address') or ''),
            'wage': data.get('wage') or 0,
            'contact': sanitize_input(data.get('contact') or ''),
            'additionalInfo': sanitize_input(data.get('additionalInfo') or ''),
            'owner': owner,
            'created_at': datetime.datetime.utcnow()
        }

        coll = getattr(mongo_db, 'labour', None)
        if coll is None:
            return jsonify({'message': 'Database not available'}), 503
        res = coll.insert_one(doc)
        doc['_id'] = str(res.inserted_id)
        return jsonify({'item': doc}), 201
    except Exception as e:
        traceback.print_exc()
        return jsonify({'message': str(e)}), 500


@app.route('/api/labour/jobs/<string:jobid>', methods=['DELETE'])
@require_roles()
def api_delete_labour_job(jobid):
    try:
        coll = getattr(mongo_db, 'labour', None)
        if coll is None:
            return jsonify({'message': 'Database not available'}), 503
        try:
            from bson.objectid import ObjectId
            oid = ObjectId(jobid)
        except Exception:
            # allow string match fallback
            oid = jobid
        res = coll.delete_one({'_id': oid} if isinstance(oid, ObjectId) else {'_id': jobid})
        if res.deleted_count == 0:
            return jsonify({'message': 'not_found'}), 404
        return jsonify({'message': 'deleted'}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'message': str(e)}), 500


@app.route('/api/labour', methods=['POST'])
@require_roles()
def api_create_labour():
    try:
        data = request.get_json(force=True)
        ok, msg = validate_input(data)
        if not ok:
            return jsonify({'error': 'bad_request', 'message': msg}), 400

        user, err = _get_user_from_node()
        owner = None
        if user:
            owner = { 'id': user.get('id') or user.get('user_id') or user.get('email'), 'email': user.get('email') }

        doc = {
            'title': sanitize_input(data.get('title') or ''),
            'description': sanitize_input(data.get('description') or ''),
            'location': sanitize_input(data.get('location') or ''),
            'contact': sanitize_input(data.get('contact') or ''),
            'owner': owner,
            'created_at': datetime.datetime.utcnow()
        }

        coll = getattr(mongo_db, 'labour', None)
        if coll is None:
            return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

        coll.insert_one(doc)
        return jsonify({'status': 'created', 'labour': doc}), 201
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


@app.route('/api/chat', methods=['POST'])
def chat_proxy():
    """Secure chat endpoint for Farm Sage UI using server-side API key."""
    try:
        if not (client or use_openrouter()):
            demo = (
                "Hello! This is a demo reply. Configure GEMINI_API_KEY or OPENROUTER_API_KEY in the server to enable AI responses."
            )
            return jsonify({"status": "success", "reply": demo}), 200

        data = request.get_json(force=True) or {}
        message = sanitize_input(data.get('message', ''))
        if not message:
            return jsonify({"status": "error", "message": "Empty message."}), 400

        # Optional user context from UI (non-sensitive)
        ctx = data.get('context') or {}
        ctx_location = sanitize_input((ctx.get('location') or ''))
        ctx_season = sanitize_input((ctx.get('season') or ''))
        ctx_language = sanitize_input((ctx.get('language') or ''))
        ctx_style = sanitize_input((ctx.get('style') or ''))

        # Optional: include brief system guidance
        system_preamble = (
            "You are Farm Sage, a friendly expert agricultural assistant. "
            "Provide concise, accurate help about farming, crops, soil, pests, weather, sustainable practices, and farm business planning (budgeting, costs, profitability, and basic risk management). "
            "Use simple language, bullet points when helpful, and Markdown formatting."
        )

        if ctx_location or ctx_season or ctx_language or ctx_style:
            bits = []
            if ctx_location:
                bits.append(f"Location: {ctx_location}")
            if ctx_season:
                bits.append(f"Season: {ctx_season}")
            if ctx_language:
                bits.append(f"Language: {ctx_language}")
            if ctx_style:
                bits.append(f"Response style: {ctx_style}")
            system_preamble += " User context: " + "; ".join(bits) + "."

        contents = [
            {"parts": [{"text": system_preamble}]},
            {"parts": [{"text": message}]}
        ]

        provider = (os.environ.get('LLM_PROVIDER') or 'auto').strip().lower()

        def _try_gemini() -> str:
            if not client:
                return ''
            try:
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=contents
                )
                return response.candidates[0].content.parts[0].text if response.candidates else ''
            except Exception as e:
                # Common causes: quota/rate limit, billing, invalid key, transient outage
                print(f"Gemini chat error: {e}")
                return ''

        def _try_openrouter() -> str:
            if not use_openrouter():
                return ''
            try:
                return or_chat(system_preamble, message)
            except Exception as e:
                print(f"OpenRouter chat error: {e}")
                return ''

        reply = ''
        # Respect explicit provider selection but gracefully fall back
        if provider in ('openrouter', 'or'):
            reply = _try_openrouter() or _try_gemini()
        elif provider in ('gemini', 'google', 'genai'):
            reply = _try_gemini() or _try_openrouter()
        else:
            # auto: prefer Gemini when configured, else OpenRouter
            reply = _try_gemini() or _try_openrouter()

        if not reply:
            reply = (
                "I'm temporarily unable to reach the AI service. "
                "If this keeps happening, set `LLM_PROVIDER=openrouter` and configure `OPENROUTER_API_KEY` "
                "(or check your Gemini quota/billing)."
            )
        return jsonify({"status": "success", "reply": reply}), 200

    except Exception as e:
        traceback.print_exc()
        # Keep the UI stable: return a safe reply even if the upstream call failed.
        return jsonify({
            "status": "success",
            "reply": "I'm temporarily unable to reach the AI service. Please try again in a moment."
        }), 200

@app.route('/')
def root():
    return render_template('index.html')

@app.route('/tools')
def tools_page():
    return render_template('tools.html')

# =====================
# Reverse proxy: /api/auth/* -> Node server
# =====================

from flask import Response

def _proxy_request_to_node(path_suffix: str = ""):
    try:
        url = f"{AUTH_SERVER_URL}/api/auth{('/' + path_suffix) if path_suffix else ''}"
        # Forward headers selectively
        headers = {}
        if 'Content-Type' in request.headers:
            headers['Content-Type'] = request.headers['Content-Type']
        if 'Authorization' in request.headers:
            headers['Authorization'] = request.headers['Authorization']
        # Forward original cookies (e.g., refreshToken) to Node
        cookies = request.cookies
        # Use raw body to support JSON
        resp = requests.request(
            method=request.method,
            url=url,
            params=request.args,
            data=request.get_data(),
            headers=headers,
            cookies=cookies,
            timeout=30,
        )
        # Build Flask response
        excluded = {'content-encoding', 'transfer-encoding', 'connection'}
        response_headers = []
        for k, v in resp.headers.items():
            if k.lower() not in excluded and k.lower() in ('content-type', 'set-cookie'):
                response_headers.append((k, v))
        return Response(resp.content, status=resp.status_code, headers=response_headers)
    except Exception as e:
        return jsonify({"message": "Auth proxy error", "error": str(e)}), 502

@app.route('/api/auth', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
def proxy_auth_root():
    return _proxy_request_to_node("")

@app.route('/api/auth/<path:subpath>', methods=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'OPTIONS'])
def proxy_auth(subpath):
    return _proxy_request_to_node(subpath)

# =====================
# Reverse proxy: /api/feedback/* -> Node server
# =====================

def _proxy_feedback_to_node(path_suffix: str = ""):
    try:
        url = f"{AUTH_SERVER_URL}/api/feedback{('/' + path_suffix) if path_suffix else ''}"
        headers = {}
        if 'Content-Type' in request.headers:
            headers['Content-Type'] = request.headers['Content-Type']
        if 'Authorization' in request.headers:
            headers['Authorization'] = request.headers['Authorization']
        cookies = request.cookies
        resp = requests.request(
            method=request.method,
            url=url,
            params=request.args,
            data=request.get_data(),
            headers=headers,
            cookies=cookies,
            timeout=30,
        )
        excluded = {'content-encoding', 'transfer-encoding', 'connection'}
        response_headers = []
        for k, v in resp.headers.items():
            if k.lower() not in excluded and k.lower() in ('content-type', 'set-cookie'):
                response_headers.append((k, v))
        return Response(resp.content, status=resp.status_code, headers=response_headers)
    except Exception as e:
        return jsonify({"message": "Feedback proxy error", "error": str(e)}), 502

@app.route('/api/feedback', methods=['GET', 'POST', 'OPTIONS'])
@app.route('/api/feedback/<path:subpath>', methods=['GET', 'POST', 'OPTIONS'])

def proxy_feedback(subpath=None):
    return _proxy_feedback_to_node(subpath or "")

# =====================
# ML Models: Preload
# =====================

# Crop Recommendation
CR_MODEL = None
CR_LABEL_ENCODER = None
try:
    cr_model_path = os.path.join(BASE_DIR, 'Crop Recommendation', 'model', 'rf_model.pkl')
    cr_le_path = os.path.join(BASE_DIR, 'Crop Recommendation', 'model', 'label_encoder.pkl')
    if os.path.exists(cr_model_path) and os.path.exists(cr_le_path):
        CR_MODEL = joblib.load(cr_model_path)
        CR_LABEL_ENCODER = joblib.load(cr_le_path)
except Exception:
    traceback.print_exc()

@app.route('/api/tools/health')
def tools_health():
    llm_provider_setting = (os.environ.get('LLM_PROVIDER') or 'auto').strip().lower()
    has_gemini_key = bool((os.environ.get('GEMINI_API_KEY') or '').strip())
    has_openrouter_key = bool((os.environ.get('OPENROUTER_API_KEY') or '').strip())

    if llm_provider_setting in ('openrouter', 'or'):
        effective_llm = 'openrouter' if has_openrouter_key else ('gemini' if has_gemini_key else None)
    elif llm_provider_setting in ('gemini', 'google', 'genai'):
        effective_llm = 'gemini' if has_gemini_key else ('openrouter' if has_openrouter_key else None)
    else:
        effective_llm = 'gemini' if has_gemini_key else ('openrouter' if has_openrouter_key else None)

    return jsonify({
        'crop_recommendation_loaded': bool(CR_MODEL and CR_LABEL_ENCODER),
    'yield_prediction_loaded': bool(YP_MODEL and YP_CROP_ENC and YP_SEASON_ENC and YP_STATE_ENC),
    'disease_detector_loaded': bool(DD_MODEL) or bool('PT_MODEL' in globals() and PT_MODEL is not None),
    'crop_prediction_service': True,
    'fertilizer_service': True,
    'rainfall_service': True,
    'ai_client': bool(client) or use_openrouter(),
    'llm_provider_setting': llm_provider_setting,
    'has_gemini_key': has_gemini_key,
    'has_openrouter_key': has_openrouter_key,
    'effective_llm': effective_llm,
    })


# Serve fertilizer UI
@app.route('/fertilizer')
@app.route('/fertilizer.html')
def fertilizer_page():
    return render_template('fertilizer.html')


# Serve Plant Seedlings Classification page and images from project folder
@app.route('/seedlings')
@app.route('/seedlings.html')
def seedlings_page():
    return render_template('seedlings.html')


@app.route('/seedlings/image/<path:filename>')
def seedlings_image(filename):
    img_dir = os.path.join(BASE_DIR, 'Plant Seedlings Classification', 'Images')
    return send_from_directory(img_dir, filename)


# ---------------------------------
# Forum static page + lightweight API
# ---------------------------------
@app.route('/forum')
def forum_page_static():
    # Serve the forum HTML from the Forum folder
    forum_dir = os.path.join(BASE_DIR, 'Forum')
    return send_from_directory(forum_dir, 'forum.html')
# In-memory fallback storage when MongoDB is unavailable
_forum_posts = []
def _sanitize_forum_post(data):
    return {
        'title': sanitize_input(data.get('title', '')),
        'content': sanitize_input(data.get('content', '')),
        'author': sanitize_input(data.get('author', '')),
        'timestamp': sanitize_input(data.get('timestamp', ''))
    }


def _forum_collection():
    if mongo_db is None:
        return None
    return mongo_db.forum_posts


@app.route('/api/forum/posts', methods=['GET', 'POST'])
def api_forum_posts():
    try:
        col = _forum_collection()
        if request.method == 'POST':
            if not request.is_json:
                return jsonify({'error': 'Content-Type must be application/json'}), 400
            data = request.get_json(force=True) or {}
            post = _sanitize_forum_post(data)
            # Basic validation
            if not post['title'] or not post['content'] or not post['author']:
                return jsonify({'error': 'Missing title/content/author'}), 400
            post['created_at'] = datetime.datetime.utcnow()
            if col is None:
                # fallback to in-memory list if DB unavailable
                try:
                    _forum_posts.append(post)
                except Exception:
                    pass
                return jsonify({'status': 'created', 'post': post}), 201
            res = col.insert_one(post)
            post['_id'] = str(res.inserted_id)
            # return created post
            return jsonify({'status': 'created', 'post': post}), 201
        else:
            if col is None:
                # fallback to empty list if DB unavailable
                try:
                    return jsonify({'posts': _forum_posts}), 200
                except Exception:
                    return jsonify({'posts': []}), 200
            docs = []
            for d in col.find({}, {'content': 1, 'title': 1, 'author': 1, 'created_at': 1}):
                item = {k: v for k, v in d.items() if k != '_id'}
                item['_id'] = str(d.get('_id'))
                if 'created_at' in item and hasattr(item['created_at'], 'isoformat'):
                    item['created_at'] = item['created_at'].isoformat()
                docs.append(item)
            # sort newest first
            docs.sort(key=lambda x: x.get('created_at') or '', reverse=True)
            return jsonify({'posts': docs}), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': 'internal_error', 'message': str(e)}), 500


@app.route('/api/seedlings/info')
def api_seedlings_info():
    try:
        base = os.path.join(BASE_DIR, 'Plant Seedlings Classification')
        images_dir = os.path.join(base, 'Images')
        model_dir = os.path.join(base, 'Model')
        info = {
            'has_images_dir': os.path.exists(images_dir),
            'images_count': 0,
            'has_model_dir': os.path.exists(model_dir),
            'model_files': []
        }
        if os.path.exists(images_dir):
            # Count files (non-recursive)
            try:
                info['images_count'] = len([n for n in os.listdir(images_dir) if os.path.isfile(os.path.join(images_dir, n))])
            except Exception:
                info['images_count'] = 0
        if os.path.exists(model_dir):
            try:
                info['model_files'] = [n for n in os.listdir(model_dir) if os.path.isfile(os.path.join(model_dir, n))]
            except Exception:
                info['model_files'] = []
        return jsonify(info), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# Yield Prediction
YP_MODEL = None
YP_CROP_ENC = None
YP_SEASON_ENC = None
YP_STATE_ENC = None
try:
    yp_base = os.path.join(BASE_DIR, 'Crop Yield Prediction', 'crop_yield_app', 'models')
    yp_model_path = os.path.join(yp_base, 'xgb_crop_model.pkl')
    crop_enc = os.path.join(yp_base, 'Crop_encoder.pkl')
    season_enc = os.path.join(yp_base, 'Season_encoder.pkl')
    state_enc = os.path.join(yp_base, 'State_encoder.pkl')
    if all(os.path.exists(p) for p in [yp_model_path, crop_enc, season_enc, state_enc]):
        YP_MODEL = joblib.load(yp_model_path)
        YP_CROP_ENC = joblib.load(crop_enc)
        YP_SEASON_ENC = joblib.load(season_enc)
        YP_STATE_ENC = joblib.load(state_enc)
except Exception:
    traceback.print_exc()

# Disease Detection (Keras) - lazy import to avoid blocking startup
DD_MODEL = None
DD_UPLOADS = os.path.join(BASE_DIR, 'Disease prediction', 'static', 'uploads')
try:
    os.makedirs(DD_UPLOADS, exist_ok=True)
except Exception:
    pass

_DD_IMPORT_DONE = False
_DD_IMPORT_ERR = None
_DD_PREDICT_FN = None

def _ensure_dd_loaded():
    """Lazy-load Keras disease model and prediction function once."""
    global _DD_IMPORT_DONE, _DD_IMPORT_ERR, DD_MODEL, _DD_PREDICT_FN
    if _DD_IMPORT_DONE:
        return
    try:
        sys.path.insert(0, os.path.join(BASE_DIR, 'Disease prediction'))
        from utils import load_keras_model, predict_image_keras  # type: ignore
        # Probe possible model locations
        dd_candidates = [
            os.path.join(BASE_DIR, 'Disease prediction', 'disease', 'model.h5'),
            os.path.join(BASE_DIR, 'Disease prediction', 'model.h5'),
        ]
        for p in dd_candidates:
            if os.path.exists(p):
                DD_MODEL = load_keras_model(p)
                break
        _DD_PREDICT_FN = predict_image_keras
        _DD_IMPORT_DONE = True
    except Exception as e:
        _DD_IMPORT_ERR = str(e)
        _DD_IMPORT_DONE = True
        DD_MODEL = None
        _DD_PREDICT_FN = None

# Optional: Plant Disease Detection via PyTorch (.pth) models
PT_MODEL = None
PT_CLASSES = None  # Optional list of class names
PT_CLASS_DESCRIPTIONS = None  # Optional dict mapping label -> treatment/description
PT_INPUT_SIZE = None  # Optional inferred model input size
_PT_IMPORT_DONE = False
_PT_IMPORT_ERR = None

# Some bundled checkpoints were saved as pickled models referencing __main__.ResNet9.
# To load them safely in modern PyTorch (2.6+ defaults weights_only=True), we provide a
# compatible ResNet9 architecture and register it on the __main__ module.
ResNet9 = None


def _ensure_resnet9_registered():
    """Best-effort: define/register ResNet9 for legacy pickled checkpoints.

    We intentionally avoid importing torch at module import time to keep Flask startup
    robust even if torch import is slow/problematic on Windows.
    """
    global ResNet9
    if ResNet9 is not None:
        return ResNet9
    try:
        import torch.nn as _nn  # type: ignore

        def _pt_conv_block(in_channels: int, out_channels: int, pool: bool = False):
            layers = [
                _nn.Conv2d(in_channels, out_channels, kernel_size=3, padding=1),
                _nn.BatchNorm2d(out_channels),
                _nn.ReLU(inplace=True),
            ]
            if pool:
                layers.append(_nn.MaxPool2d(2))
            return _nn.Sequential(*layers)

        class _ResNet9(_nn.Module):
            def __init__(self, in_channels: int = 3, num_classes: int = 38):
                super().__init__()
                self.conv1 = _pt_conv_block(in_channels, 64)
                self.conv2 = _pt_conv_block(64, 128, pool=True)
                self.res1 = _nn.Sequential(_pt_conv_block(128, 128), _pt_conv_block(128, 128))
                self.conv3 = _pt_conv_block(128, 256, pool=True)
                self.conv4 = _pt_conv_block(256, 512, pool=True)
                self.res2 = _nn.Sequential(_pt_conv_block(512, 512), _pt_conv_block(512, 512))
                self.classifier = _nn.Sequential(
                    _nn.MaxPool2d(4),
                    _nn.Flatten(),
                    _nn.Linear(512, num_classes)
                )

            def forward(self, xb):
                out = self.conv1(xb)
                out = self.conv2(out)
                out = self.res1(out) + out
                out = self.conv3(out)
                out = self.conv4(out)
                out = self.res2(out) + out
                out = self.classifier(out)
                return out

        ResNet9 = _ResNet9
        try:
            import __main__ as _main
            setattr(_main, 'ResNet9', ResNet9)
        except Exception:
            pass
    except Exception:
        ResNet9 = None
    return ResNet9

def _ensure_pt_loaded():
    """Lazy-load a PyTorch plant disease model if available in 'Plant Disease Detection'."""
    global _PT_IMPORT_DONE, _PT_IMPORT_ERR, PT_MODEL, PT_CLASSES, PT_CLASS_DESCRIPTIONS, PT_INPUT_SIZE
    if _PT_IMPORT_DONE:
        return
    try:
        import torch  # type: ignore
        import inspect
        # Try to make Disease prediction/ available for importing architectures
        try:
            sys.path.insert(0, os.path.join(BASE_DIR, 'Disease prediction'))
        except Exception:
            pass
        # Try the more complete model first (TorchScript preferred)
        cand_base = os.path.join(BASE_DIR, 'Plant Disease Detection')
        pt_candidates = [
            # TorchScript saved by notebook
            os.path.join(cand_base, 'plant-disease-model-complete.pth'),
            os.path.join(cand_base, 'plant-disease-model.pth'),
        ]
        model_path = next((p for p in pt_candidates if os.path.exists(p)), None)
        if model_path:
            try:
                # Try TorchScript first
                PT_MODEL = torch.jit.load(model_path, map_location=torch.device('cpu'))
                PT_MODEL.eval()
            except Exception:
                # Fallback: torch.load (eager) for full module
                obj = None
                # For trusted local checkpoints, prefer full loading when supported.
                # Newer PyTorch (2.6+) defaults weights_only=True and may require allowlisting.
                load_kwargs = {}
                try:
                    if 'weights_only' in inspect.signature(torch.load).parameters:
                        load_kwargs['weights_only'] = False
                except Exception:
                    pass

                load_err = None
                try:
                    safe_globals = None
                    try:
                        from torch.serialization import safe_globals as _safe_globals  # type: ignore
                        safe_globals = _safe_globals
                    except Exception:
                        safe_globals = None

                    allow = []
                    rn9 = _ensure_resnet9_registered()
                    if rn9 is not None:
                        allow.append(rn9)

                    if safe_globals is not None and allow:
                        with safe_globals(allow):
                            obj = torch.load(model_path, map_location=torch.device('cpu'), **load_kwargs)
                    else:
                        obj = torch.load(model_path, map_location=torch.device('cpu'), **load_kwargs)
                except Exception:
                    load_err = traceback.format_exc()
                    # Last resort: try loading weights only (state_dict-like) when supported
                    try:
                        if 'weights_only' in inspect.signature(torch.load).parameters:
                            obj = torch.load(model_path, map_location=torch.device('cpu'), weights_only=True)
                    except Exception:
                        obj = None

                if hasattr(obj, 'eval'):
                    PT_MODEL = obj
                    PT_MODEL.eval()
                else:
                    # Likely a state_dict or checkpoint
                    sd = None
                    if isinstance(obj, dict) and 'state_dict' in obj and isinstance(obj['state_dict'], dict):
                        sd = obj['state_dict']
                    elif isinstance(obj, dict):
                        sd = obj
                    # Try to infer num_classes from final linear weight
                    inferred_classes = 38
                    if sd:
                        try:
                            for k, v in sd.items():
                                if isinstance(v, torch.Tensor) and k.endswith('.weight') and v.dim() == 2:
                                    inferred_classes = int(v.shape[0])
                            try:
                                from utils.model import PlantDiseaseNet  # type: ignore
                                PT_MODEL = PlantDiseaseNet(num_classes=inferred_classes)
                            except Exception:
                                PT_MODEL = None
                            if PT_MODEL is not None:
                                PT_MODEL.load_state_dict(sd, strict=False)
                                PT_MODEL.eval()
                        except Exception:
                            PT_MODEL = None

                if PT_MODEL is None and load_err:
                    _PT_IMPORT_ERR = load_err
            # Optional classes.txt
            cls_file = os.path.join(cand_base, 'classes.txt')
            if os.path.exists(cls_file):
                try:
                    with open(cls_file, 'r', encoding='utf-8') as fh:
                        PT_CLASSES = [ln.strip() for ln in fh if ln.strip()]
                except Exception:
                    PT_CLASSES = None

            # Fallback: canonical PlantVillage-style labels + descriptions
            if not PT_CLASSES or len(PT_CLASSES) == 0:
                try:
                    from utils.plant_disease_labels import CLASS_NAMES as _pv_names, CLASS_DESCRIPTIONS as _pv_desc  # type: ignore
                    names = list(_pv_names) if _pv_names else []
                    # De-duplicate while preserving order (some lists contain duplicates)
                    seen = set()
                    uniq = []
                    for n in names:
                        if n not in seen:
                            uniq.append(n)
                            seen.add(n)
                    PT_CLASSES = uniq if uniq else None
                    PT_CLASS_DESCRIPTIONS = dict(_pv_desc) if _pv_desc else None
                except Exception:
                    PT_CLASS_DESCRIPTIONS = None

            # Best-effort: align class list to model output dimension
            try:
                if PT_MODEL is not None and PT_CLASSES:
                    num_out = None
                    # common: classifier[-1] is Linear
                    try:
                        import torch.nn as _nn  # type: ignore
                        if hasattr(PT_MODEL, 'classifier'):
                            clf = getattr(PT_MODEL, 'classifier')
                            if hasattr(clf, '__len__') and len(clf) > 0 and isinstance(clf[-1], _nn.Linear):
                                num_out = int(clf[-1].out_features)
                    except Exception:
                        num_out = None
                    if num_out and len(PT_CLASSES) != num_out:
                        PT_CLASSES = list(PT_CLASSES)[:num_out]
            except Exception:
                pass

            # Infer expected input size for this model once. Some checkpoints use MaxPool2d(4)
            # blocks and effectively require 256x256 inputs (256→64→16→4→1).
            try:
                if PT_MODEL is not None and PT_INPUT_SIZE is None:
                    PT_MODEL.eval()
                    with torch.no_grad():
                        for size in (256, 224, 128, 64):
                            try:
                                _x = torch.zeros(1, 3, size, size)
                                _y = PT_MODEL(_x)
                                # Validate output looks like logits
                                if hasattr(_y, 'logits'):
                                    _y = _y.logits
                                _ = _y.shape
                                PT_INPUT_SIZE = size
                                break
                            except Exception:
                                continue
                    if PT_INPUT_SIZE is None:
                        PT_INPUT_SIZE = 256
            except Exception:
                PT_INPUT_SIZE = 256
        _PT_IMPORT_DONE = True
    except Exception as e:
        _PT_IMPORT_ERR = str(e)
        _PT_IMPORT_DONE = True


@app.route('/labour.html')
@app.route('/Labour_Alerts/templates/labour.html')
def labour_page():
    return render_template('labour.html')

api_cache = {}
cache_duration = 300

@app.route('/news')
def get_news():
    import time
    try:
        current_time = time.time()
        if 'news_data' in api_cache and (current_time - api_cache['timestamp']) < cache_duration:
            return jsonify(api_cache['news_data'])
        
        api_key = 'pub_9a1996b402894fa081be406a87c64f36' 
        api_url = f'https://newsdata.io/api/1/latest?apikey={api_key}&qInMeta=farming&language=hi&country=in'
        
        response = requests.get(api_url, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        api_cache['news_data'] = data
        api_cache['timestamp'] = current_time
        return jsonify(data)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/cropplan.html')
@app.route('/Crop_Planning/templates/cropplan.html')
def crop_planner_page():
    return render_template('cropplan.html')

@app.route('/crop-recommendation')
@require_roles('general')
def crop_recommendation_page():
    return render_template('crop_recommendation.html')

@app.route('/yield-prediction')
@require_roles('general')
def yield_prediction_page():
    return render_template('yield_prediction.html')

@app.route('/api/tools/crop-recommendation', methods=['POST'])
@require_roles('general')
def api_crop_recommendation():
    try:
        data = request.get_json(force=True)
        required = ['N', 'P', 'K', 'temperature', 'humidity', 'ph', 'rainfall']
        for f in required:
            if f not in data:
                return jsonify({"error": f"Missing field: {f}"}), 400
        vals = [
            float(re.sub(r'[^0-9.-]', '', str(data['N']))),
            float(re.sub(r'[^0-9.-]', '', str(data['P']))),
            float(re.sub(r'[^0-9.-]', '', str(data['K']))),
            float(re.sub(r'[^0-9.-]', '', str(data['temperature']))),
            float(re.sub(r'[^0-9.-]', '', str(data['humidity']))),
            float(re.sub(r'[^0-9.-]', '', str(data['ph']))),
            float(re.sub(r'[^0-9.-]', '', str(data['rainfall'])))
        ]
        if not (CR_MODEL and CR_LABEL_ENCODER):
            return jsonify({"error": "Model not loaded"}), 503
        pred_num = CR_MODEL.predict([vals])[0]
        crop = CR_LABEL_ENCODER.inverse_transform([pred_num])[0]
        return jsonify({"crop": crop})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route('/api/tools/yield-prediction', methods=['POST'])
@require_roles('general')
def api_yield_prediction():
    try:
        data = request.get_json(force=True)
        required = ['crop', 'year', 'season', 'state', 'area', 'rainfall', 'production']
        for f in required:
            if f not in data:
                return jsonify({"success": False, "error": f"Missing field: {f}"}), 400

        if not all([YP_MODEL, YP_CROP_ENC, YP_SEASON_ENC, YP_STATE_ENC]):
            return jsonify({"success": False, "error": "Model not loaded"}), 503

        crop = str(data['crop']).strip()
        season = str(data['season']).strip()
        state = str(data['state']).strip()
        year = int(re.sub(r'[^0-9]', '', str(data['year'])) or 0)
        area = float(re.sub(r'[^0-9.-]', '', str(data['area'])))
        rainfall = float(re.sub(r'[^0-9.-]', '', str(data['rainfall'])))
        production = float(re.sub(r'[^0-9.-]', '', str(data['production'])))

        if crop not in YP_CROP_ENC.classes_:
            return jsonify({"success": False, "error": f"Unknown crop: {crop}"}), 400
        if season not in YP_SEASON_ENC.classes_:
            return jsonify({"success": False, "error": f"Unknown season: {season}"}), 400
        if state not in YP_STATE_ENC.classes_:
            return jsonify({"success": False, "error": f"Unknown state: {state}"}), 400

        crop_enc = YP_CROP_ENC.transform([crop])[0]
        season_enc = YP_SEASON_ENC.transform([season])[0]
        state_enc = YP_STATE_ENC.transform([state])[0]
        X = np.array([[crop_enc, year, season_enc, state_enc, area, rainfall, production]])
        y = float(round(YP_MODEL.predict(X)[0], 2))
        return jsonify({"success": True, "prediction": y})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"success": False, "error": str(e)}), 500

@app.route('/api/tools/disease-detect', methods=['POST'])
@require_roles('general')
def api_disease_detect():
    try:
        # Accept multipart file or base64 JSON
        img_path = None
        if 'file' in request.files:
            f = request.files['file']
            if not f.filename:
                return jsonify({"error": "No file"}), 400
            name = re.sub(r'[^A-Za-z0-9_.-]', '', f.filename)
            unique = f"{uuid.uuid4().hex}_{name}"
            img_path = os.path.join(DD_UPLOADS, unique)
            f.save(img_path)
        else:
            data = request.get_json(silent=True) or {}
            b64 = data.get('image_base64')
            if not b64:
                return jsonify({"error": "No image provided"}), 400
            if ',' in b64:
                b64 = b64.split(',', 1)[1]
            raw = base64.b64decode(b64)
            unique = f"{uuid.uuid4().hex}.png"
            img_path = os.path.join(DD_UPLOADS, unique)
            with open(img_path, 'wb') as fh:
                fh.write(raw)

        # Ensure models are imported only when needed
        _ensure_pt_loaded()
        _ensure_dd_loaded()

        # Preferred: use PyTorch model if available
        used_pt = False
        pred_class = None
        description = None
        top_k = None
        if 'PT_MODEL' in globals() and PT_MODEL is not None:
            try:
                import torch  # type: ignore
                from PIL import Image  # type: ignore
                # Minimal preprocessing similar to ImageNet
                img = Image.open(img_path).convert('RGB')
                target = int(PT_INPUT_SIZE or 256)
                img = img.resize((target, target))
                import numpy as _np
                # IMPORTANT: The bundled model in this repo expects inputs scaled to [0, 1]
                # without ImageNet mean/std normalization. Applying ImageNet normalization
                # can cause near-constant predictions.
                arr = _np.asarray(img).astype('float32') / 255.0
                if str(os.getenv('DISEASE_PREPROCESS', '')).strip().lower() in ('imagenet', 'imagenet_norm'):
                    mean = _np.array([0.485, 0.456, 0.406], dtype='float32')
                    std = _np.array([0.229, 0.224, 0.225], dtype='float32')
                    arr = (arr - mean) / std
                arr = _np.transpose(arr, (2, 0, 1))  # HWC -> CHW
                tens = torch.from_numpy(arr).unsqueeze(0)
                with torch.no_grad():
                    out = PT_MODEL(tens)
                    if hasattr(out, 'logits'):
                        out = out.logits
                    probs = torch.softmax(out, dim=1)
                    idx = int(torch.argmax(probs, dim=1).item())
                    top1 = float(probs[0, idx].item())
                    # build top-3
                    values, indices = torch.topk(probs[0], k=min(3, probs.shape[1]))
                    top_k = [
                        {
                            'label': (PT_CLASSES[i] if PT_CLASSES and i < len(PT_CLASSES) else f'class_{int(i)}'),
                            'score': float(values[j].item())
                        }
                        for j, i in enumerate(indices.tolist())
                    ]
                if PT_CLASSES and 0 <= idx < len(PT_CLASSES):
                    pred_class = PT_CLASSES[idx]
                else:
                    pred_class = f"class_{idx}"
                if PT_CLASS_DESCRIPTIONS and pred_class in PT_CLASS_DESCRIPTIONS:
                    description = PT_CLASS_DESCRIPTIONS[pred_class]
                else:
                    description = 'Prediction by PyTorch model.'
                payload_conf = round(top1 * 100.0, 2)
                used_pt = True
            except Exception:
                traceback.print_exc()
                used_pt = False

        if not used_pt and (DD_MODEL is None or _DD_PREDICT_FN is None):
            # Graceful demo fallback using simple color features
            try:
                import cv2
                import numpy as _np
                img = cv2.imread(img_path)
                if img is None:
                    raise RuntimeError('Failed to read image')
                hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
                mean = hsv.reshape(-1, 3).mean(axis=0)
                h, s, v = float(mean[0]), float(mean[1]), float(mean[2])
                # naive rules
                if s > 90 and v < 120:
                    pred_class = 'Leaf spot (demo)'
                    description = 'Dark spots detected by color intensity; please verify with the full model.'
                elif v > 180 and s < 40:
                    pred_class = 'Nutrient deficiency (demo)'
                    description = 'Paler leaves indicate possible deficiency; confirm with soil test.'
                else:
                    pred_class = 'Unknown (demo)'
                    description = 'Model not loaded. Provide model.h5 for accurate detection.'
            except Exception:
                pred_class = 'Unknown (demo)'
                description = 'Model not loaded. Provide model.h5 or .pth for accurate detection.'
        elif not used_pt:
            pred_class, description = _DD_PREDICT_FN(DD_MODEL, img_path)

        try:
            os.remove(img_path)
        except Exception:
            pass

        payload = {"prediction": pred_class, "description": description}
        if used_pt and top_k:
            payload["top_k"] = top_k
            payload["model_type"] = "pytorch"
            try:
                if 'payload_conf' in locals():
                    payload["confidence"] = payload_conf
            except Exception:
                pass
        elif not used_pt and (DD_MODEL is not None and _DD_PREDICT_FN is not None):
            payload["model_type"] = "keras"
        else:
            payload["model_type"] = "demo"
        return jsonify(payload)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# =====================
# Marketplace: Product Listings
# - communication: can create/delete listings
# - general: can view updates
# =====================

def _market_collection():
    if mongo_db is None:
        return None
    return mongo_db.market_products


@app.route('/api/market/products', methods=['GET'])
@require_roles('general', 'communication')
def api_market_products_list():
    col = _market_collection()
    if col is None:
        return jsonify({'items': [], 'warning': 'Database not available'}), 200
    items = list(col.find({}, {'owner_user_id': 0}))
    for it in items:
        it['_id'] = str(it.get('_id'))
        if 'created_at' in it and hasattr(it['created_at'], 'isoformat'):
            it['created_at'] = it['created_at'].isoformat()
    items.sort(key=lambda x: x.get('created_at') or '', reverse=True)
    return jsonify({'items': items}), 200


@app.route('/api/market/products', methods=['POST'])
@require_roles('communication')
def api_market_products_create():
    col = _market_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    data = request.get_json(force=True) or {}
    name = sanitize_input(str(data.get('name', '')))
    quantity = sanitize_input(str(data.get('quantity', '')))
    price = sanitize_input(str(data.get('price', '')))
    contact = sanitize_input(str(data.get('contact', '')))
    seller_name = sanitize_input(str(data.get('sellerName', '')))

    if not name or not quantity or not price or not contact:
        return jsonify({'error': 'invalid', 'message': 'Missing required fields'}), 400

    user, _ = _get_user_from_node()
    doc = {
        'name': name,
        'quantity': quantity,
        'price': price,
        'contact': contact,
        'sellerName': seller_name or (user.get('username') if user else ''),
        'sellerEmail': (user.get('email') if user else ''),
        'created_at': datetime.datetime.utcnow(),
        'owner_user_id': str(user.get('_id') or user.get('id')) if user else None,
    }
    res = col.insert_one(doc)
    doc['_id'] = str(res.inserted_id)
    doc['created_at'] = doc['created_at'].isoformat()
    doc.pop('owner_user_id', None)
    return jsonify({'item': doc}), 201


@app.route('/api/market/products/<product_id>', methods=['DELETE'])
@require_roles('communication')
def api_market_products_delete(product_id):
    col = _market_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    from bson import ObjectId  # type: ignore

    user, _ = _get_user_from_node()
    owner_id = str(user.get('_id') or user.get('id')) if user else None

    try:
        oid = ObjectId(product_id)
    except Exception:
        return jsonify({'error': 'invalid', 'message': 'Invalid product id'}), 400

    doc = col.find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'not_found'}), 404
    if owner_id and str(doc.get('owner_user_id')) != owner_id:
        return jsonify({'error': 'forbidden', 'message': 'Can only delete your own listings'}), 403

    col.delete_one({'_id': oid})
    return jsonify({'success': True}), 200


# =====================
# Equipment rentals
# - communication: can create/delete listings
# - general: can view
# =====================

def _equipment_collection():
    if mongo_db is None:
        return None
    return mongo_db.equipment_listings


@app.route('/api/equipment/listings', methods=['GET'])
@require_roles('general', 'communication')
def api_equipment_listings_list():
    col = _equipment_collection()
    if col is None:
        return jsonify({'items': [], 'warning': 'Database not available'}), 200
    items = list(col.find({}, {'owner_user_id': 0}))
    for it in items:
        it['_id'] = str(it.get('_id'))
        if 'created_at' in it and hasattr(it['created_at'], 'isoformat'):
            it['created_at'] = it['created_at'].isoformat()
    items.sort(key=lambda x: x.get('created_at') or '', reverse=True)
    return jsonify({'items': items}), 200


@app.route('/api/equipment/listings', methods=['POST'])
@require_roles('communication')
def api_equipment_listings_create():
    col = _equipment_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    data = request.get_json(force=True) or {}
    owner_name = sanitize_input(str(data.get('ownerName', '')))
    contact = sanitize_input(str(data.get('contact', '')))
    name = sanitize_input(str(data.get('name', '')))
    location = sanitize_input(str(data.get('location', '')))
    price = sanitize_input(str(data.get('price', '')))

    if not owner_name or not contact or not name or not location or not price:
        return jsonify({'error': 'invalid', 'message': 'Missing required fields'}), 400

    user, _ = _get_user_from_node()
    doc = {
        'ownerName': owner_name,
        'contact': contact,
        'name': name,
        'location': location,
        'price': price,
        'created_at': datetime.datetime.utcnow(),
        'owner_user_id': str(user.get('_id') or user.get('id')) if user else None,
    }
    res = col.insert_one(doc)
    doc['_id'] = str(res.inserted_id)
    doc['created_at'] = doc['created_at'].isoformat()
    doc.pop('owner_user_id', None)
    return jsonify({'item': doc}), 201


@app.route('/api/equipment/listings/<listing_id>', methods=['DELETE'])
@require_roles('communication')
def api_equipment_listings_delete(listing_id):
    col = _equipment_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    from bson import ObjectId  # type: ignore

    user, _ = _get_user_from_node()
    owner_id = str(user.get('_id') or user.get('id')) if user else None

    try:
        oid = ObjectId(listing_id)
    except Exception:
        return jsonify({'error': 'invalid', 'message': 'Invalid listing id'}), 400

    doc = col.find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'not_found'}), 404
    if owner_id and str(doc.get('owner_user_id')) != owner_id:
        return jsonify({'error': 'forbidden', 'message': 'Can only delete your own listings'}), 403

    col.delete_one({'_id': oid})
    return jsonify({'success': True}), 200


# =====================
# Labour services
# - communication: access (view/create/delete)
# =====================

def _labour_collection():
    if mongo_db is None:
        return None
    return mongo_db.labour_jobs


@app.route('/api/labour/jobs', methods=['GET'])
@require_roles('communication')
def api_labour_jobs_list():
    col = _labour_collection()
    if col is None:
        return jsonify({'items': [], 'warning': 'Database not available'}), 200
    items = list(col.find({}, {'owner_user_id': 0}))
    for it in items:
        it['_id'] = str(it.get('_id'))
        if 'created_at' in it and hasattr(it['created_at'], 'isoformat'):
            it['created_at'] = it['created_at'].isoformat()
    items.sort(key=lambda x: x.get('created_at') or '', reverse=True)
    return jsonify({'items': items}), 200


@app.route('/api/labour/jobs', methods=['POST'])
@require_roles('communication')
def api_labour_jobs_create():
    col = _labour_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    data = request.get_json(force=True) or {}

    work_type = sanitize_input(str(data.get('workType', '')))
    people_count = sanitize_input(str(data.get('peopleCount', '')))
    date_needed = sanitize_input(str(data.get('date', '')))
    duration = sanitize_input(str(data.get('duration', '')))
    village = sanitize_input(str(data.get('village', '')))
    location = sanitize_input(str(data.get('location', '')))
    address = sanitize_input(str(data.get('address', '')))
    wage = sanitize_input(str(data.get('wage', '')))
    contact = sanitize_input(str(data.get('contact', '')))
    additional = sanitize_input(str(data.get('additionalInfo', '')))

    if not work_type or not people_count or not date_needed or not village or not location or not wage or not contact:
        return jsonify({'error': 'invalid', 'message': 'Missing required fields'}), 400

    user, _ = _get_user_from_node()
    doc = {
        'workType': work_type,
        'peopleCount': people_count,
        'date': date_needed,
        'duration': duration or '1',
        'village': village,
        'location': location,
        'address': address,
        'wage': wage,
        'contact': contact,
        'additionalInfo': additional,
        'created_at': datetime.datetime.utcnow(),
        'owner_user_id': str(user.get('_id') or user.get('id')) if user else None,
    }

    res = col.insert_one(doc)
    doc['_id'] = str(res.inserted_id)
    doc['created_at'] = doc['created_at'].isoformat()
    doc.pop('owner_user_id', None)
    return jsonify({'item': doc}), 201


@app.route('/api/labour/jobs/<job_id>', methods=['DELETE'])
@require_roles('communication')
def api_labour_jobs_delete(job_id):
    col = _labour_collection()
    if col is None:
        return jsonify({'error': 'db_unavailable', 'message': 'Database not available'}), 503

    from bson import ObjectId  # type: ignore

    user, _ = _get_user_from_node()
    owner_id = str(user.get('_id') or user.get('id')) if user else None

    try:
        oid = ObjectId(job_id)
    except Exception:
        return jsonify({'error': 'invalid', 'message': 'Invalid job id'}), 400

    doc = col.find_one({'_id': oid})
    if not doc:
        return jsonify({'error': 'not_found'}), 404
    if owner_id and str(doc.get('owner_user_id')) != owner_id:
        return jsonify({'error': 'forbidden', 'message': 'Can only delete your own jobs'}), 403

    col.delete_one({'_id': oid})
    return jsonify({'success': True}), 200

@app.route('/api/tools/crop-plan', methods=['POST'])
def api_crop_plan():
    try:
        data = request.get_json(force=True)
        user = data.get('data') or data
        required = ['season', 'soil_type', 'climate', 'water_availability']
        for f in required:
            if not str(user.get(f, '')).strip():
                return jsonify({"error": f"Missing field: {f}"}), 400

        sanitized = {k: sanitize_input(str(v)) for k, v in user.items()}

        def offline_plan(extra_note: str | None = None):
            season = sanitized.get('season', '').lower()
            soil = sanitized.get('soil_type', '').lower()
            climate = sanitized.get('climate', '').lower()
            water = sanitized.get('water_availability', '').lower()

            def pick_crop() -> str:
                if 'rabi' in season or 'winter' in season:
                    if 'loam' in soil or 'clay' in soil:
                        return 'Wheat'
                    return 'Chickpea'
                if 'kharif' in season or 'monsoon' in season or 'rainy' in season:
                    if 'alluvial' in soil or 'loam' in soil:
                        return 'Rice'
                    if 'black' in soil:
                        return 'Cotton'
                    return 'Maize'
                if 'zaid' in season or 'summer' in season:
                    if 'sandy' in soil:
                        return 'Groundnut'
                    return 'Vegetables'
                # Climate/water based
                if 'arid' in climate or 'low' in water:
                    return 'Millet'
                if 'humid' in climate or 'high' in water:
                    return 'Rice'
                return 'Maize'

            crop = pick_crop()
            plan = {
                "predicted_crop": crop,
                "title": f"Practical {crop} Plan",
                "how_to_plant": (
                    "Test soil pH; prepare fine tilth;\n"
                    "Use certified seeds; treat seeds before sowing;\n"
                    "Maintain row spacing 20–30cm; ensure uniform depth."
                ),
                "fertilizer": (
                    "Base: NPK as per soil test (typ. 60:40:40 kg/ha);\n"
                    "Top dress nitrogen in 2 splits; add micronutrients if deficient."
                ),
                "timeline": (
                    "Land prep: 1–2 weeks before sowing;\n"
                    "Germination: 7–12 days; Vegetative: 30–45 days;\n"
                    "Maturity: 90–130 days (variety/season dependent)."
                ),
                "ideal_rainfall": "Adequate, evenly distributed (adjust irrigation per stage)",
                "post_harvest": (
                    "Harvest at physiological maturity;\n"
                    "Dry to safe moisture; store in clean, aerated bins."
                )
            }
            if extra_note:
                plan["note"] = extra_note
            return jsonify(plan)

        if not (client or use_openrouter()):
            return offline_plan()

        prompt = (
            "You are a JSON API that returns a single valid JSON object only. "
            "Analyze: season, soil_type, climate, water_availability. "
            "Return keys: predicted_crop, title, how_to_plant, fertilizer, timeline, ideal_rainfall, post_harvest. "
            "Use \\n for list line breaks.\n\n"
            f"Data: {sanitized}"
        )
        text = ''
        try:
            if client:
                response = client.models.generate_content(
                    model=MODEL_ID,
                    contents=[{"parts": [{"text": prompt}]}]
                )
                text = response.candidates[0].content.parts[0].text
            else:
                text = or_chat("You are a JSON API that returns a single valid JSON object only.", prompt)
        except Exception as e:
            # If the AI provider is rate-limited / quota-exhausted / unreachable, fall back.
            return offline_plan(extra_note=f"AI unavailable, using offline plan. ({type(e).__name__})")
        # Try parse to structured JSON
        import json as _json
        try:
            start = text.find('{'); end = text.rfind('}')
            jtxt = text[start:end+1] if start != -1 and end != -1 else text
            data = _json.loads(jtxt)
            return jsonify({
                "predicted_crop": data.get("predicted_crop"),
                "title": data.get("title"),
                "how_to_plant": data.get("how_to_plant"),
                "fertilizer": data.get("fertilizer"),
                "timeline": data.get("timeline"),
                "ideal_rainfall": data.get("ideal_rainfall"),
                "post_harvest": data.get("post_harvest"),
            })
        except Exception:
            return jsonify({"raw": text})
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/tools/yield-meta')
def api_yield_meta():
    try:
        if not all([YP_CROP_ENC, YP_SEASON_ENC, YP_STATE_ENC]):
            return jsonify({"loaded": False})
        return jsonify({
            "loaded": True,
            "crops": list(map(str, YP_CROP_ENC.classes_)),
            "seasons": list(map(str, YP_SEASON_ENC.classes_)),
            "states": list(map(str, YP_STATE_ENC.classes_)),
        })
    except Exception as e:
        return jsonify({"loaded": False, "error": str(e)})

# =====================
# New: Crop Prediction (state + season)
# =====================

@app.route('/api/tools/crop-prediction', methods=['POST'])
def api_crop_prediction():
    try:
        data = request.get_json(force=True) or {}
        state = sanitize_input(str(data.get('state', '')))
        season = sanitize_input(str(data.get('season', ''))).lower()
        month = sanitize_input(str(data.get('month', '')))
        if not state or not season:
            return jsonify({"error": "Missing field: state or season"}), 400

        # Simple geo-soil clusters (India-centric)
        st = state.lower()
        clusters = {
            'black': {'states': ['maharashtra','madhya pradesh','gujarat','telangana','andhra pradesh','karnataka']},
            'alluvial': {'states': ['punjab','haryana','uttar pradesh','bihar','west bengal','assam']},
            'red': {'states': ['tamil nadu','karnataka','andhra pradesh','telangana','odisha','chhattisgarh']},
            'laterite': {'states': ['kerala','karnataka','goa','maharashtra']},
            'arid': {'states': ['rajasthan']},
        }
        soil = 'red'
        for k,v in clusters.items():
            if any(s in st for s in v['states']):
                soil = k; break

        # Seasonal crop sets
        picks = []
        if 'kharif' in season or 'monsoon' in season or 'rainy' in season:
            if soil == 'alluvial': picks = ['Rice','Maize','Jute']
            elif soil == 'black': picks = ['Cotton','Soybean','Maize']
            elif soil == 'arid': picks = ['Bajra','Moong','Guar']
            elif soil == 'laterite': picks = ['Rice','Banana','Cassava']
            else: picks = ['Rice','Maize','Pulses']
        elif 'rabi' in season or 'winter' in season:
            if soil == 'alluvial': picks = ['Wheat','Mustard','Potato']
            elif soil == 'black': picks = ['Chickpea','Wheat','Mustard']
            elif soil == 'arid': picks = ['Mustard','Chickpea','Cumin']
            elif soil == 'laterite': picks = ['Vegetables','Groundnut','Sesame']
            else: picks = ['Wheat','Chickpea','Mustard']
        elif 'zaid' in season or 'summer' in season:
            picks = ['Vegetables','Watermelon','Mung Bean']
        else:
            picks = ['Maize','Pulses','Vegetables']

        # Lightweight scoring using expected seasonal rainfall
        rf = _predict_rainfall_mm(state, season, year=None)
        scores = []
        for c in picks:
            base = 0.7
            if c in ('Rice','Jute','Banana') and rf >= 800: base = 0.9
            if c in ('Cotton','Soybean') and 500 <= rf <= 900: base = 0.85
            if c in ('Wheat','Chickpea','Mustard') and rf <= 500: base = 0.85
            scores.append(round(base, 2))

        return jsonify({
            'state': state,
            'season': season,
            'predicted': picks,
            'scores': scores,
            'rainfall_mm_est': rf,
            'reason': f'Season-soil heuristic for {state} with climatology rainfall.'
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

# =====================
# New: Fertilizer Recommendation
# =====================

IDEAL_NPK = {
    'Rice': {'N':100,'P':50,'K':50},
    'Wheat': {'N':90,'P':40,'K':40},
    'Maize': {'N':120,'P':60,'K':40},
    'Cotton': {'N':120,'P':60,'K':60},
    'Soybean': {'N':20,'P':60,'K':40},
    'Chickpea': {'N':20,'P':40,'K':20},
    'Mustard': {'N':80,'P':40,'K':40},
    'Potato': {'N':150,'P':75,'K':75},
    'Groundnut': {'N':25,'P':50,'K':25},
    'Vegetables': {'N':80,'P':50,'K':50},
}

def _ph_tip(ph: float) -> str:
    if ph < 5.5:
        return 'Soil is acidic. Consider liming (e.g., agricultural lime) and add organic matter.'
    if ph > 8.0:
        return 'Soil is alkaline. Add elemental sulfur/gypsum and organic matter; avoid over-irrigation.'
    return 'Soil pH is acceptable for most crops.'

@app.route('/api/tools/fertilizer-recommendation', methods=['POST'])
def api_fertilizer_reco():
    try:
        data = request.get_json(force=True) or {}
        # Try to use the more advanced Fertiliser Recommendation System model if available.
        model_module_path = os.path.join(BASE_DIR, 'Fertiliser Recommendation System', 'src', 'model.py')
        try:
            if os.path.exists(model_module_path):
                spec = importlib.util.spec_from_file_location('fert_model', model_module_path)
                fert_mod = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(fert_mod)
                # Map inputs expected by the model
                temparature = float(re.sub(r'[^0-9.-]', '', str(data.get('temparature', data.get('temperature', 25)) or 25)))
                humidity = float(re.sub(r'[^0-9.-]', '', str(data.get('humidity', 60) or 60)))
                moisture = float(re.sub(r'[^0-9.-]', '', str(data.get('moisture', 50) or 50)))
                soil_type = sanitize_input(str(data.get('soil_type', data.get('soil', 'Loamy')) or 'Loamy'))
                crop_type = sanitize_input(str(data.get('crop', data.get('crop_type', 'Vegetables')) or 'Vegetables'))
                nitrogen = float(re.sub(r'[^0-9.-]', '', str(data.get('N', data.get('nitrogen', 0)) or 0)))
                potassium = float(re.sub(r'[^0-9.-]', '', str(data.get('K', data.get('potassium', 0)) or 0)))
                phosphorous = float(re.sub(r'[^0-9.-]', '', str(data.get('P', data.get('phosphorous', 0)) or 0)))
                # Prefer a top-n/probability API if available
                if hasattr(fert_mod, 'predict_top_n'):
                    try:
                        top = fert_mod.predict_top_n(
                            temparature=temparature,
                            humidity=humidity,
                            moisture=moisture,
                            soil_type=soil_type,
                            crop_type=crop_type,
                            nitrogen=nitrogen,
                            potassium=potassium,
                            phosphorous=phosphorous,
                            n=3
                        )
                        # top is list of {'label':..., 'prob':...}
                        explanation = None
                        # Try to generate an AI-style explanation when LLM is configured
                        try:
                            # Build suggestions string safely to avoid nested f-string quoting issues
                            try:
                                suggestions_str = ", ".join([f"{t['label']} ({t['prob']:.2f})" for t in top])
                            except Exception:
                                suggestions_str = ', '.join([str(t) for t in (top or [])])

                            prompt = (
                                f"You are an agronomy assistant. Given the following inputs:\n"
                                f"Crop: {crop_type}\nSoil type: {soil_type}\nTemperature: {temparature}\nHumidity: {humidity}\nSoil moisture: {moisture}\n"
                                f"Soil test N:{nitrogen}, P:{phosphorous}, K:{potassium}\n"
                                f"Model top suggestions: {suggestions_str}\n"
                                "Provide a concise recommendation (which fertilizer to use), why it is recommended, and practical next steps (application rate, timing, and quick mitigation if pH is off)."
                            )
                            if client:
                                resp = client.models.generate_content(model=MODEL_ID, contents=[{"parts":[{"text":prompt}]}])
                                explanation = resp.candidates[0].content.parts[0].text
                            elif use_openrouter():
                                explanation = or_chat("You are an agronomy assistant.", prompt)
                        except Exception:
                            explanation = None

                        # deterministic fallback explanation if LLM not available or failed
                        if not explanation:
                            ideal = IDEAL_NPK.get(crop_type, IDEAL_NPK.get('Vegetables'))
                            diffs = {k: ideal[k] - v for k, v in zip(['N','P','K'], [nitrogen, phosphorous, potassium])}
                            parts = [f"Target NPK for {crop_type}: N={ideal['N']}, P={ideal['P']}, K={ideal['K']}." ]
                            parts.append(f"Current soil test shows N={nitrogen}, P={phosphorous}, K={potassium}. Suggested additions: N:+{max(0,diffs['N'])} P:+{max(0,diffs['P'])} K:+{max(0,diffs['K'])} (kg/ha).")
                            parts.append(_ph_tip(float(re.sub(r'[^0-9.-]', '', str(data.get('ph', 7) or 7)))) )
                            parts.append("Apply split doses where applicable; incorporate organic matter and follow local extension guidance.")
                            explanation = "\n".join(parts)

                        return jsonify({'method': 'model', 'top_n': top, 'top': top[0] if top else None, 'explanation': explanation}), 200
                    except Exception:
                        traceback.print_exc()
                elif hasattr(fert_mod, 'predict_fertilizer'):
                    try:
                        pred = fert_mod.predict_fertilizer(
                            temparature=temparature,
                            humidity=humidity,
                            moisture=moisture,
                            soil_type=soil_type,
                            crop_type=crop_type,
                            nitrogen=nitrogen,
                            potassium=potassium,
                            phosphorous=phosphorous
                        )
                        # attempt to produce a short explanation
                        explanation = None
                        try:
                            prompt = (
                                f"You are an agronomy assistant. The model predicts fertilizer '{pred}' for crop {crop_type} on {soil_type} soil."
                                f"Soil test: N={nitrogen}, P={phosphorous}, K={potassium}. Temperature={temparature}, Humidity={humidity}, Moisture={moisture}."
                                "Provide a short rationale and practical next steps (application rate and timing)."
                            )
                            if client:
                                resp = client.models.generate_content(model=MODEL_ID, contents=[{"parts":[{"text":prompt}]}])
                                explanation = resp.candidates[0].content.parts[0].text
                            elif use_openrouter():
                                explanation = or_chat("You are an agronomy assistant.", prompt)
                        except Exception:
                            explanation = None

                        if not explanation:
                            ideal = IDEAL_NPK.get(crop_type, IDEAL_NPK.get('Vegetables'))
                            diffs = {k: ideal[k] - v for k, v in zip(['N','P','K'], [nitrogen, phosphorous, potassium])}
                            explanation = (
                                f"Model recommended fertilizer '{pred}'. Target NPK for {crop_type}: N={ideal['N']}, P={ideal['P']}, K={ideal['K']}. "
                                f"Current soil test N={nitrogen}, P={phosphorous}, K={potassium}. Suggested additions: N:+{max(0,diffs['N'])} P:+{max(0,diffs['P'])} K:+{max(0,diffs['K'])}."
                            )
                        return jsonify({'method': 'model', 'recommendation': pred, 'explanation': explanation}), 200
                    except Exception:
                        traceback.print_exc()
        except Exception:
            # best-effort: ignore model import failures and use heuristic
            traceback.print_exc()

        # Heuristic fallback (legacy behavior)
        crop = sanitize_input(str(data.get('crop', '')))
        N = float(re.sub(r'[^0-9.-]', '', str(data.get('N', 0) or 0)))
        P = float(re.sub(r'[^0-9.-]', '', str(data.get('P', 0) or 0)))
        K = float(re.sub(r'[^0-9.-]', '', str(data.get('K', 0) or 0)))
        ph = float(re.sub(r'[^0-9.-]', '', str(data.get('ph', 7) or 7)))
        if not crop:
            return jsonify({"error": "Missing field: crop"}), 400
        ideal = IDEAL_NPK.get(crop, IDEAL_NPK['Vegetables'])
        rec = {k: max(0.0, ideal[k] - v) for k, v in zip(['N', 'P', 'K'], [N, P, K])}
        # Simple advice wording
        advice = [
            f"Apply N:{rec['N']:.0f} kg/ha, P2O5:{rec['P']:.0f} kg/ha, K2O:{rec['K']:.0f} kg/ha (adjust to soil test).",
            _ph_tip(ph)
        ]
        return jsonify({
            'method': 'heuristic',
            'crop': crop,
            'current': {'N': N, 'P': P, 'K': K, 'ph': ph},
            'target': ideal,
            'recommendation': rec,
            'advice': advice
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/tools/fertilizer-recommendation/info', methods=['GET'])
def api_fertilizer_reco_info():
    """Return metadata about the fertilizer model artifacts and module health."""
    try:
        model_module_path = os.path.join(BASE_DIR, 'Fertiliser Recommendation System', 'src', 'model.py')
        model_dir = os.path.join(BASE_DIR, 'Fertiliser Recommendation System', 'saved_model')
        info = {
            'model_module_exists': os.path.exists(model_module_path),
            'model_dir_exists': os.path.exists(model_dir),
            'artifacts': {},
            'has_predict_top_n': False,
            'has_predict_fertilizer': False,
        }

        # List saved_model artifacts (size + mtime)
        if os.path.exists(model_dir):
            try:
                for fn in sorted(os.listdir(model_dir)):
                    fp = os.path.join(model_dir, fn)
                    if os.path.isfile(fp):
                        st = os.stat(fp)
                        info['artifacts'][fn] = {
                            'size_bytes': st.st_size,
                            'mtime': st.st_mtime
                        }
            except Exception:
                info['artifacts_error'] = 'failed_to_list_dir'

        # Try a safe import of the model module to detect available functions
        try:
            if os.path.exists(model_module_path):
                spec = importlib.util.spec_from_file_location('fert_model_check', model_module_path)
                fert_check = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(fert_check)
                info['has_predict_top_n'] = hasattr(fert_check, 'predict_top_n')
                info['has_predict_fertilizer'] = hasattr(fert_check, 'predict_fertilizer')
        except Exception as e:
            info['module_import_error'] = str(e)

        # Enrich health hints
        info['service_available'] = info['model_module_exists'] and (info['has_predict_top_n'] or info['has_predict_fertilizer'])
        return jsonify(info), 200
    except Exception as e:
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

# =====================
# New: Rainfall Prediction (climatology baseline by state + seasonal split)

# =====================
# Crop Price Tracker Integration
# =====================

# Global API config
CPT_API_URL = "https://api.data.gov.in/resource/9ef84268-d588-465a-a308-a864a43d0070"
CPT_API_PARAMS = {
    "api-key": "579b464db66ec23bdd000001c43ef34767ce496343897dfb1893102b",
    "format": "json",
    "limit": 10000 
}

# Load data once (cached in memory)
CPT_DATA = []

def load_crop_prices_data():
    global CPT_DATA
    if CPT_DATA:
        return CPT_DATA
    try:
        response = requests.get(CPT_API_URL, params=CPT_API_PARAMS, timeout=10)
        response.raise_for_status()
        CPT_DATA = response.json().get("records", [])
        return CPT_DATA
    except requests.RequestException as e:
        print(f"Crop Price API request failed: {str(e)}")
        return []

# Initialize data on startup (disabled to avoid blocking during local runs)
# load_crop_prices_data()

@app.route('/crop_price_tracker', methods=['GET', 'POST'])
@app.route('/Crop_Prices_Tracker/templates/crop_price_tracker.html', methods=['GET', 'POST']) # Handle legacy link
def crop_price_tracker():
    try:
        data = load_crop_prices_data()
        crops = sorted({record['commodity'] for record in data if record.get('commodity')})
        result = []
        error = None

        if request.method == 'POST':
            # Sanitize inputs
            crop = sanitize_input(request.form.get('crop', ''))
            state = sanitize_input(request.form.get('state', ''))
            market = sanitize_input(request.form.get('market', ''))

            # Validate inputs
            if not crop or not state or not market:
                error = "All fields (crop, state, market) are required."
            else:
                result = [
                    r for r in data
                    if r.get('commodity', '').lower() == crop.lower()
                    and r.get('state', '').lower() == state.lower()
                    and r.get('market', '').lower() == market.lower()
                ]

                if not result:
                    error = "No data found for the given crop, state, and market."

        return render_template('crop_price_tracker.html', crops=crops, result=result, error=error)
        
    except Exception as e:
        print(f"Crop price tracker error: {str(e)}")
        import traceback
        traceback.print_exc()
        return render_template('crop_price_tracker.html', crops=[], result=[], error="An error occurred while processing your request.")

@app.route('/get_states')
def get_states():
    try:
        crop = sanitize_input(request.args.get('crop', '')).lower()
        if not crop:
            return jsonify([])
        
        data = load_crop_prices_data()
        states = sorted({r['state'] for r in data if r.get('commodity', '').lower() == crop})
        return jsonify(states)
        
    except Exception as e:
        print(f"Get states error: {str(e)}")
        return jsonify([])

@app.route('/get_markets')
def get_markets():
    try:
        crop = sanitize_input(request.args.get('crop', '')).lower()
        state = sanitize_input(request.args.get('state', '')).lower()
        
        if not crop or not state:
            return jsonify([])
        
        data = load_crop_prices_data()
        markets = sorted({
            r['market'] for r in data
            if r.get('commodity', '').lower() == crop and r.get('state', '').lower() == state
        })
        return jsonify(markets)
        
    except Exception as e:
        print(f"Get markets error: {str(e)}")
        return jsonify([])

# =====================

STATE_RAINFALL_MM = {
    'kerala': 3000, 'karnataka': 1240, 'maharashtra': 1130, 'tamil nadu': 950, 'andhra pradesh': 1000,
    'telangana': 900, 'gujarat': 800, 'rajasthan': 500, 'punjab': 650, 'haryana': 550, 'uttar pradesh': 900,
    'bihar': 1200, 'west bengal': 1750, 'assam': 2200, 'odisha': 1450, 'chhattisgarh': 1300, 'madhya pradesh': 1000,
    'jharkhand': 1200, 'uttarakhand': 1550, 'himachal pradesh': 1250, 'jammu and kashmir': 1000,
}

def _predict_rainfall_mm(state: str, season: str, year: int|None) -> float:
    base = STATE_RAINFALL_MM.get(state.lower(), 1000)
    s = (season or '').lower()
    if 'kharif' in s or 'monsoon' in s or 'rainy' in s:
        frac = 0.7
    elif 'rabi' in s or 'winter' in s:
        frac = 0.1
    elif 'zaid' in s or 'summer' in s:
        frac = 0.2
    else:
        frac = 1.0
    return round(base * frac, 1)

@app.route('/api/tools/rainfall-prediction', methods=['POST'])
def api_rainfall_prediction():
    try:
        data = request.get_json(force=True) or {}
        state = sanitize_input(str(data.get('state','')))
        season = sanitize_input(str(data.get('season','')))
        year = None
        if not state:
            return jsonify({"error": "Missing field: state"}), 400
        mm = _predict_rainfall_mm(state, season, year)
        return jsonify({
            'state': state,
            'season': season or 'annual',
            'prediction_mm': mm,
            'basis': 'climatology-baseline'
        })
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/<path:filename>')
def serve_static(filename):
    # Security check to prevent directory traversal
    if '..' in filename or filename.startswith('/'):
        return jsonify({"error": "Invalid filename"}), 400

    # Role-based protection for selected HTML pages served by this catch-all.
    # (Most templates are served through this function.)
    try:
        protected = {
            'labour.html': {'communication'},
            'Labour_Alerts/templates/labour.html': {'communication'},
            # Farmer connection page is the marketplace updates view.
            # Communication users can post; General users can view.
            'farmer.html': {'general', 'communication'},
            'disease.html': {'general'},
            'equipment.html': {'general', 'communication'},
        }
        if filename in protected:
            user, _ = _get_user_from_node()
            # If not logged in, still serve the page and let client-side auth
            # handle redirect (prevents confusing auth-page "bounces").
            if user:
                role = str(user.get('role') or '').strip().lower()
                if role == 'farmer':
                    role = 'general'
                if role not in protected[filename]:
                    return render_template('forbidden.html'), 403
    except Exception:
        pass
        
    # Define search order
    search_paths = [
        BASE_DIR,
        os.path.join(BASE_DIR, 'templates'),
        os.path.join(BASE_DIR, 'static'),
        os.path.join(BASE_DIR, 'static', 'css'),
        os.path.join(BASE_DIR, 'static', 'js'),
        os.path.join(BASE_DIR, 'static', 'images'),
    ]
    
    for path in search_paths:
        full_path = os.path.join(path, filename)
        if os.path.exists(full_path):
            return send_from_directory(path, filename)
            
    return jsonify({"error": "File not found"}), 404


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_DEBUG', '').strip() in ('1', 'true', 'True', 'yes', 'on')
    # Disable reloader on Windows to avoid WinError 10038 socket issues
    app.run(debug=debug, use_reloader=False, host='0.0.0.0', port=port)
 
