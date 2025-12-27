import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

# ======================================================
# 🗄️ DATABASE CONFIGURATION
# ======================================================
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "enset_chatbot"

# ======================================================
# 🌐 API CONFIGURATION
# ======================================================
API_HOST = "0.0.0.0"
API_PORT = 8000

# ======================================================
# 🤖 OLLAMA CONFIGURATION
# ======================================================
OLLAMA_URL = "http://localhost:11434/api/generate"
LLM_MODEL = "llama3"

# ======================================================
# ⚙️ APPLICATION SETTINGS
# ======================================================
DEBUG = False
ENVIRONMENT = "development"
LOG_LEVEL = "INFO"

# Print configuration
print("=" * 60)
print("🔧 Configuration Loaded:")
print(f"  MongoDB URI: {MONGO_URI}")
print(f"  Database: {DB_NAME}")
print(f"  API Host: {API_HOST}")
print(f"  API Port: {API_PORT}")
print(f"  Ollama URL: {OLLAMA_URL}")
print(f"  LLM Model: {LLM_MODEL}")
print("=" * 60)