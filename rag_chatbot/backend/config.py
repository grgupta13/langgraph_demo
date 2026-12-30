"""All settings in one place. Values come from .env or the environment."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
DB_PATH = str(DATA_DIR / "rag_chat.db")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MODEL_NAME = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

MCP_SERVERS = {
    "rag": {
        "transport": "streamable_http",
        "url": os.getenv("RAG_MCP_URL", "http://127.0.0.1:8000/mcp"),
    },
    "arithmetic": {
        "transport": "streamable_http",
        "url": os.getenv("MATHS_MCP_URL", "http://127.0.0.1:8001/mcp"),
    },
}
