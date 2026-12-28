"""Make the two LangSmith traces: one good call and one failed call.

The failed call is a real failure: the model address is wrong, so the model cannot be reached.
The customer still goes to a human. The trace is red so that an engineer notices.
"""
import os

from langsmith import Client

from app import db, llm, logs
from app.call import CallFailed, run_call, scripted

if os.getenv("LANGSMITH_TRACING") != "true" or not os.getenv("LANGSMITH_API_KEY"):
    raise SystemExit("Set LANGSMITH_TRACING=true and LANGSMITH_API_KEY in .env first.")

db.reset(), logs.reset()
good = run_call(1, scripted(["1", "It does not spin, near City Library"]))
print("Good call:  ", good["decision"]["action"], "-", good["decision"]["reason"])

os.environ["OLLAMA_HOST"] = "http://localhost:9"    # nothing listens here
llm.chat_model.cache_clear()
try:
    run_call(3, scripted(["1", "It is not cooling, near Rose Garden"]))
except CallFailed as error:
    print("Failed call:", error)
    print("Sent to a human:", logs.sent_to_human()[0]["reason"])

Client().flush()
print("Done. Open LangSmith, then Tracing, then the project", os.getenv("LANGSMITH_PROJECT", "default"))
