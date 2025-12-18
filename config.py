import os
from datetime import timedelta

# Get the base directory
basedir = os.path.abspath(os.path.dirname(__file__))

# Create database folder if it doesn't exist
db_folder = os.path.join(basedir, 'database')
if not os.path.exists(db_folder):
    os.makedirs(db_folder)
    print(f"✅ Created database folder at: {db_folder}")

# Flask Secret Key
SECRET_KEY = os.getenv('SECRET_KEY', 'career-cosmos-secret-key-change-in-production')

# Database Configuration - Use absolute path
DATABASE_URI = os.getenv('DATABASE_URI', f'sqlite:///{os.path.join(db_folder, "career_cosmos.db")}')

# Session Configuration
PERMANENT_SESSION_LIFETIME = timedelta(days=7)

# AI API Keys
GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '')  # Google Gemini API Key
ANTHROPIC_API_KEY = os.getenv('ANTHROPIC_API_KEY', '')
OPENAI_API_KEY = os.getenv('OPENAI_API_KEY', '')

# File Upload Configuration
UPLOAD_FOLDER = 'uploads'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB
ALLOWED_EXTENSIONS = {'pdf', 'doc', 'docx', 'txt'}

# CORS Configuration
CORS_HEADERS = 'Content-Type'

print(f"📁 Database will be created at: {DATABASE_URI}")