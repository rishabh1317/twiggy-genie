import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

GEMINI_API_KEY = os.environ["GEMINI_API_KEY"]

GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://127.0.0.1:8000/mcp"
)

MAX_AGENT_STEPS = 15
MAX_TOOL_CALLS = 12
MAX_HISTORY_MESSAGES = 40

client = genai.Client(
    api_key=GEMINI_API_KEY
)