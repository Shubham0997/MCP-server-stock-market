"""
Configuration settings for the MCP Stock Market Server
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# API Configuration
PERPLEXITY_API_URL = "https://api.perplexity.ai/chat/completions"
PERPLEXITY_API_KEY = os.getenv("PERPLEXITY_API_KEY")

# Zerodha Configuration
ZERODHA_API_KEY = os.getenv("ZERODHA_API_KEY")
ZERODHA_API_SECRET = os.getenv("ZERODHA_API_SECRET")
ZERODHA_REDIRECT_URL = os.getenv("ZERODHA_REDIRECT_URL", "https://localhost:8000/zerodha/callback")

# Server Configuration
MCP_SERVER_URL = "http://localhost:8000"
FASTAPI_HOST = "0.0.0.0"
FASTAPI_PORT = 8000

# Fail-safe mechanism constants
MAX_RETRY_ATTEMPTS = 3
RETRY_DELAYS = [2, 4, 8]  # seconds
REQUEST_TIMEOUT = 30  # seconds

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

# File paths
TOOLS_FILE_PATH = "tools.json"

# Validation settings
ERROR_KEYS = ['error', 'errors', 'status']
