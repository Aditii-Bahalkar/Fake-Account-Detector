import os

# Base directory of the backend project
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Database
DATABASE_PATH = os.path.join(BASE_DIR, "data", "accounts.db")

# ML Model
MODEL_PATH = os.path.join(BASE_DIR, "app", "ml", "model.pkl")

# Flagging threshold: if confidence of being fake >= this, auto-flag the account
FLAG_THRESHOLD = 0.7

# Blocking threshold: if confidence of being fake >= this, auto-block the account
# (blocking is one step further than flagging - it's the "take action" step)
BLOCK_THRESHOLD = 0.85

# CORS - allow frontend (served separately, e.g. Live Server on VS Code) to call the API
CORS_ORIGINS = "*"
