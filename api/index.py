import os
import sys
from werkzeug.middleware.proxy_fix import ProxyFix

# Ensure project root is importable
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

# Import the main Flask app
from app import app as flask_app

# Make sure scheme/host headers from Vercel are honored for URL generation
flask_app.wsgi_app = ProxyFix(flask_app.wsgi_app, x_for=1, x_proto=1)

# Vercel expects a module-level variable named "app"
app = flask_app
