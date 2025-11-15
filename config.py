import os
from pathlib import Path

# Base configuration
BASE_DIR = Path(__file__).parent

# Upload settings
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
UPLOAD_FOLDER = BASE_DIR / 'uploads'
DATA_FOLDER = BASE_DIR / 'data'

# Default expiry times (in hours)
DEFAULT_EXPIRY_HOURS = 24
EXPIRY_OPTIONS = [
    {'value': 1, 'label': '1 hour'},
    {'value': 24, 'label': '24 hours'},
    {'value': 168, 'label': '7 days'},
    {'value': 720, 'label': '30 days'},
    {'value': 0, 'label': 'Never'}
]

# Code generation
CODE_LENGTH = 8

# Security
SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

