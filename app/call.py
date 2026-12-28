"""Run one simulated phone call. "get_reply" stands in for the phone line."""
import uuid
from typing import Callable

from langgraph.types import Command
from langsmith import traceable

from app import db, logs
from app.config import NO_ANSWER
from app.graph import graph


class CallFailed(Exception):
    """Something broke. The customer is already with a human, this makes the trace red."""


@traceable(name="customer_call", process_inputs=lambda i: {"visit_id": i["visit_id"]})
def run_call(visit_id: int, get_reply: Callable[[str], str]) -> dict:
    visit = db.get_visit(visit_id)
    if visit["do_not_call"]:
        return {"visit": visit, "blocked": "This customer asked for no calls, so we did not dial."}

    call_id = uuid.uuid4().hex[:8]
    config = {"configurable": {"thread_id": call_id}}
    state = graph.invoke({"call_id": call_id, "visit": visit}, config)
    while "__interrupt__" in state:                      # the graph is waiting for the customer
        reply = get_reply(state["__interrupt__"][0].value) or NO_ANSWER
        state = graph.invoke(Command(resume=reply), config)

    logs.save("call_transcripts", call_id, visit_id, customer=visit["name"], phone=visit["phone"],
              turns=[{"speaker": who, "text": text} for who, text in state["transcript"]])
    if state.get("error"):
        raise CallFailed(state["error"])
    return state


def scripted(replies: list[str]) -> Callable[[str], str]:
    """A customer who says these lines in order, then stays silent."""
    lines = iter(replies)
    return lambda prompt: next(lines, NO_ANSWER)
