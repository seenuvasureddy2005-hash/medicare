"""PythonAnywhere Free Tier WSGI configuration for MediCare.

No credit card required and NO idle sleep mode (Flask stays loaded in memory).
Note: On PythonAnywhere Free accounts, click "Run until 1 month from today"
once per month in the Web tab. New free accounts (since Jan 2026) use SQLite
rather than MySQL.

Setup steps in PythonAnywhere:
1. Open a Bash console and run:
       git clone https://github.com/seenuvasureddy2005-hash/medicare.git
       cd medicare
       python3.13 -m venv .venv
       source .venv/bin/activate
       pip install -r requirements.txt
       mkdir -p instance
2. In the Web tab:
   - Add a new web app -> Manual configuration -> Python 3.13.
   - Set Virtualenv to: /home/<YOUR_USERNAME>/medicare/.venv
   - Set Source code to: /home/<YOUR_USERNAME>/medicare
   - Add Static files mapping: URL=/static/  Directory=/home/<YOUR_USERNAME>/medicare/static
   - Replace the WSGI configuration file contents with this file (update USERNAME).
   - Enable "Force HTTPS".
   - Click "Reload".
"""

import os
import sys

USERNAME = os.environ.get("PA_USERNAME", "YOUR_USERNAME")
PROJECT_HOME = f"/home/{USERNAME}/medicare"

if PROJECT_HOME not in sys.path:
    sys.path.insert(0, PROJECT_HOME)

os.environ.setdefault("FLASK_ENV", "production")
# Generate your own random key once and paste it below (never commit real secrets):
# python3 -c "import secrets; print(secrets.token_hex(32))"
os.environ.setdefault("SECRET_KEY", "REPLACE_WITH_A_RANDOM_64_CHAR_HEX_SECRET")
os.environ.setdefault("DATABASE_URL", f"sqlite:///{PROJECT_HOME}/instance/medicare.db")
os.environ.setdefault("SESSION_COOKIE_SECURE", "true")
os.environ.setdefault("AUTO_SEED_DEMO", "true")

from wsgi import app as application  # noqa: E402, F401
