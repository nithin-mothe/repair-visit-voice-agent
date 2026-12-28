"""Settings, read once from the .env file."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5433/repair")
MONGO_URL = os.getenv("MONGO_URL", "mongodb://localhost:27018")
CHAT_MODEL = os.getenv("CHAT_MODEL", "ollama:gemma3:4b")
EMBED_MODEL = os.getenv("EMBED_MODEL", "embeddinggemma")

MAX_CALL_ATTEMPTS = 2   # ring again once if nobody answers
MAX_WRONG_KEYS = 3      # then a human takes over
MAX_DETAIL_TURNS = 4    # questions we ask before a human takes over
NO_ANSWER = "<no answer>"

SLOTS = {
    "09-11": "9 to 11 AM",
    "11-13": "11 AM to 1 PM",
    "14-16": "2 to 4 PM",
    "16-18": "4 to 6 PM",
}
SLOTS_HI = {
    "09-11": "सुबह 9 से 11 बजे",
    "11-13": "सुबह 11 से दोपहर 1 बजे",
    "14-16": "दोपहर 2 से 4 बजे",
    "16-18": "शाम 4 से 6 बजे",
}
