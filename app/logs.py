"""MongoDB: transcripts, extracted JSON and decision logs. One call can look very different from the next."""
from datetime import datetime, timezone

from pymongo import MongoClient

from app.config import MONGO_URL

mongo = MongoClient(MONGO_URL, serverSelectionTimeoutMS=5000)["repair"]


def reset():
    for name in ("call_transcripts", "extracted_details", "agent_decisions"):
        mongo[name].drop()


def save(collection: str, call_id: str, visit_id: int, **fields):
    mongo[collection].insert_one(
        {"call_id": call_id, "visit_id": visit_id, "created_at": datetime.now(timezone.utc), **fields})


def open_ticket(call_id: str, priority: str):
    """Mark this call's decision as waiting for a human."""
    mongo["agent_decisions"].update_one(
        {"call_id": call_id, "sent_to_human": True},
        {"$set": {"ticket": {"priority": priority, "status": "open"}}})


def sent_to_human() -> list[dict]:
    """The demo query: every case that a human must look at, urgent ones first."""
    return list(mongo["agent_decisions"].find({"sent_to_human": True}).sort([("ticket.priority", -1), ("created_at", 1)]))
