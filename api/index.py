from werkzeug.middleware.proxy_fix import ProxyFix
import os
import sys

# Ensure project root is on path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.append(BASE_DIR)

# Import the main Flask app
from app import app  # noqa: E402

# Make sure reverse proxy headers are honored (Vercel passes X-Forwarded-*)
app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)

# Vercel expects a WSGI-compatible 'app' object at module scope
__all__ = ["app"]
