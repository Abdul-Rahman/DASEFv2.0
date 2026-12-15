import os

APP_NAME = "DASEF v2.0"
LLM_MODE = os.getenv("LLM_MODE", "mock").lower()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
# GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.6-flash")
OPA_URL = os.getenv("OPA_URL", "http://opa:8181")
AUTH_URL = os.getenv("AUTH_URL", "http://auth:8001")
SERVICE_TOKEN = os.getenv("DASEF_SERVICE_TOKEN", "change-this-demo-service-token")
REQUEST_TIMEOUT = float(os.getenv("REQUEST_TIMEOUT", "3"))
