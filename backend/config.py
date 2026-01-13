import os

from dotenv import load_dotenv

# Load .env file
load_dotenv()

# ======================================================
# 🗄️ DATABASE CONFIGURATION
# ======================================================
MYSQL_HOST = "localhost"
MYSQL_USER = "root"
MYSQL_PASSWORD = ""
MYSQL_DB = "enset_chatbot"

# ======================================================
# 🌐 API CONFIGURATION
# ======================================================
API_HOST = "0.0.0.0"
API_PORT = 8000

# ======================================================
# 🤖 OLLAMA CONFIGURATION
# ======================================================
OLLAMA_URL = "http://localhost:11434"
LLM_MODEL = "qwen3:4b"

# ======================================================
# ⚙️ APPLICATION SETTINGS
# ======================================================
DEBUG = False
ENVIRONMENT = "development"
LOG_LEVEL = "INFO"

# Print configuration
print("=" * 60)
print("🔧 Configuration Loaded:")
print(f"  MySQL Host: {MYSQL_HOST}")
print(f"  MySQL User: {MYSQL_USER}")
print(f"  MySQL DB: {MYSQL_DB}")
print(f"  API Host: {API_HOST}")
print(f"  API Port: {API_PORT}")
print(f"  Ollama URL: {OLLAMA_URL}")
print(f"  LLM Model: {LLM_MODEL}")
print("=" * 60)
