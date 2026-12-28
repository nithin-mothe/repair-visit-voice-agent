"""The three agents, plus the FAQ answer and the human handoff. Each function is one graph node.

The language model only reads what the customer said. Plain code makes every decision,
and PostgreSQL has the last word on who gets which place.
"""
import operator
from typing import Annotated, TypedDict

from langgraph.types import interrupt

from app import db, logs
from app.config import MAX_CALL_ATTEMPTS, MAX_DETAIL_TURNS, MAX_WRONG_KEYS, NO_ANSWER, SLOTS
from app.llm import understand
from app.messages import say
from app.models import CustomerReply
from app.rag import answer_question
from app.safety import is_urgent, names_a_time, wants_no_calls


class CallState(TypedDict, total=False):
    call_id: str
    visit: dict             # the booking, read from PostgreSQL
    say: str                # what the agent says next
    transcript: Annotated[list, operator.add]
    attempts: int           # rings without an answer
    wrong_keys: int
    choice: str             # confirm, cancel, reschedule, no_answer, wrong_key, spoke
    heard: str              # speech already received, not yet understood
    turns: int              # detail questions asked
    details: dict           # appliance, problem, landmark, preferred_slot
    flags: list             # urgent, stop_calling, not_home, other_day, vague_time, hung_up, model_error
    question: str           # waiting for the FAQ node
    unanswered: str         # a question the FAQ could not answer
    error: str
    decision: dict


def listen(prompt: str) -> str:
    """Say something and pause the graph until the customer replies."""
    return interrupt(prompt)


# ---------------------------------------------------------------- 1. calling agent
KEYS = {"1": "confirm", "2": "cancel", "3": "reschedule"}


def calling_agent(state: CallState) -> dict:
    visit = state["visit"]
    prompt = state.get("say") or say("menu", visit)
    reply = listen(prompt).strip()

    attempts, wrong_keys = state.get("attempts", 0), state.get("wrong_keys", 0)
    update = {"heard": "", "say": say("menu", visit)}
    if reply == NO_ANSWER:
        choice, attempts = "no_answer", attempts + 1
    elif reply in KEYS:
        choice = KEYS[reply]
        update["say"] = say("ask_reschedule" if choice == "reschedule" else "ask_confirm",
                            visit, free=db.free_slots())
    elif reply.isdigit() or reply in "*#":
        choice, wrong_keys = "wrong_key", wrong_keys + 1
        update["say"] = say("wrong_key", visit, pressed=reply)
    else:
        choice, update["heard"], update["say"] = "spoke", reply, prompt

    attempt = len(state.get("transcript", [])) // 2 + 1
    db.save_response(visit["id"], attempt, reply, choice)
    return update | {"choice": choice, "attempts": attempts, "wrong_keys": wrong_keys,
                     "transcript": [("agent", prompt), ("customer", reply)]}


def after_calling(state: CallState) -> str:
    choice = state["choice"]
    if choice == "no_answer" and state["attempts"] < MAX_CALL_ATTEMPTS:
        return "calling_agent"
    if choice == "wrong_key" and state["wrong_keys"] < MAX_WRONG_KEYS:
        return "calling_agent"
    if choice in ("confirm", "reschedule", "spoke"):
        return "detail_agent"
    return "decision_agent"


# ---------------------------------------------------------------- 2. detail agent
def detail_agent(state: CallState) -> dict:
    visit, prompt = state["visit"], state["say"]
    already_heard = state.get("heard")
    text = already_heard or listen(prompt).strip()
    update = {"heard": "", "question": "", "turns": state.get("turns", 0) + 1,
              "transcript": [] if already_heard else [("agent", prompt), ("customer", text)]}
    flags = set(state.get("flags", [])) - {"vague_time"}

    if text == NO_ANSWER:
        return update | {"flags": sorted(flags | {"hung_up"})}

    # Safety words come first, so they work even if the model is down.
    if is_urgent(text):
        flags.add("urgent")
    if wants_no_calls(text):
        flags.add("stop_calling")
    try:
        read = understand(prompt, text)
    except Exception as error:  # model offline or unreadable output: a human takes the call
        flags.add("model_error")
        return update | {"flags": sorted(flags), "error": f"{type(error).__name__}: {error}"}

    logs.save("extracted_details", state["call_id"], visit["id"], said=text, extracted=read.model_dump())
    if read.is_urgent:
        flags.add("urgent")
    if read.intent in ("stop_calling", "not_home", "other_day"):
        flags.add(read.intent)
    if read.time_is_vague:
        flags.add("vague_time")

    details = dict(state.get("details", {}))
    for field in ("appliance", "problem", "landmark", "preferred_slot"):
        if getattr(read, field):
            details[field] = getattr(read, field)
    # The model sometimes copies the time from our own question, so check the customer's words.
    if read.preferred_slot and not names_a_time(text) or "not_home" in flags and read.preferred_slot == visit["slot"]:
        details.pop("preferred_slot")
    update["choice"] = "cancel" if read.intent == "cancel" else state["choice"]
    if read.intent == "question":
        update["question"] = read.question or text
    return update | next_question(state | update, details, flags, read)


def next_question(state: CallState, details: dict, flags: set, read: CustomerReply) -> dict:
    """Choose the next thing to ask. An empty "say" means we have everything."""
    visit, slot = state["visit"], details.get("preferred_slot")
    free = db.free_slots()
    must_move = state["choice"] == "reschedule" or "not_home" in flags
    ask = ""
    if slot and slot != visit["slot"] and slot not in free:
        details.pop("preferred_slot")
        ask = say("slot_full", visit, slot=slot, free=free)
    elif "vague_time" in flags:
        ask = say("vague_time", visit, free=free)
    elif must_move and not slot:
        ask = say("not_home" if "not_home" in flags else "vague_time", visit, free=free)
    elif not details.get("problem"):
        ask = say("ask_problem", visit)
    elif not details.get("landmark"):
        ask = say("ask_landmark", visit)
    if ask and read.intent == "unclear":
        ask = say("repeat", visit) + ask
    return {"details": details, "flags": sorted(flags), "say": ask}


def after_details(state: CallState) -> str:
    stop = {"urgent", "stop_calling", "other_day", "hung_up", "model_error"} & set(state["flags"])
    if stop or state["choice"] == "cancel":
        return "decision_agent"
    if state.get("question"):
        return "faq_agent"
    if state["say"] and state["turns"] < MAX_DETAIL_TURNS:
        return "detail_agent"
    return "decision_agent"


# ---------------------------------------------------------------- questions (RAG)
def faq_agent(state: CallState) -> dict:
    visit, question = state["visit"], state["question"]
    try:
        result = answer_question(question, visit["language"])
    except Exception as error:
        return {"flags": sorted({*state["flags"], "model_error"}), "error": f"{type(error).__name__}: {error}"}
    answer = result.answer if result.found else say("faq_unknown", visit)
    update = {} if result.found else {"unanswered": question}
    if state["say"] and state["turns"] < MAX_DETAIL_TURNS:
        return update | {"say": f"{answer} {state['say']}"}   # answer first, then our next question
    return update | {"say": "", "transcript": [("agent", answer)]}


def after_faq(state: CallState) -> str:
    return "detail_agent" if state["say"] and "model_error" not in state["flags"] else "decision_agent"


# ---------------------------------------------------------------- 3. decision agent
def decide(state: CallState) -> dict:
    """The rules, most serious first. Returns action, one-line reason, human or not, closing message."""
    visit, flags = state["visit"], set(state.get("flags", []))
    choice, details = state["choice"], state.get("details", {})
    booked, wanted = visit["slot"], details.get("preferred_slot")

    def result(action, reason, human=False, bye="bye_human"):
        return {"action": action, "reason": reason, "sent_to_human": human, "bye": bye}

    if "urgent" in flags:
        return result("hold", "Possible danger reported, so a human must call before any visit", True, "bye_urgent")
    if "stop_calling" in flags:
        return result("hold", "Customer asked for no more calls, so a human checks the visit without phoning", True, "bye_stop")
    if "model_error" in flags:
        return result("hold", "The language model failed during the call, so a human must finish it", True)
    if choice == "no_answer":
        return result("hold", f"No answer after {MAX_CALL_ATTEMPTS} calls, place kept until a human reaches them", True, None)
    if choice == "wrong_key":
        return result("hold", f"{MAX_WRONG_KEYS} wrong keys, so the wish is unknown and the place is kept", True)
    if choice == "cancel":
        return result("cancel", "Customer cancelled, so the place is free", bye="bye_cancel")
    if "other_day" in flags:
        return result("release", "Customer wants another day, so tomorrow's place is free and a human books the new day", True)
    if wanted and wanted != booked and "vague_time" not in flags:
        return result("move", f"Customer asked for {SLOTS[wanted]} and a technician was free", bye="bye_move")
    if "not_home" in flags:
        return result("release", "Customer will not be home and gave no other time, so the place is free", True)
    if choice == "spoke" and not details.get("problem"):
        return result("hold", "Customer spoke but never clearly confirmed, place kept until a human checks", True)
    if choice == "reschedule" and wanted != booked:
        return result("hold", "Customer wants a new time but did not name a clear one, place kept for now", True)
    if "vague_time" in flags:
        return result("hold", "The time stayed unclear, so the place is kept until a human confirms", True)
    if state.get("unanswered"):
        return result("keep", f"Visit confirmed, but a human must answer: {state['unanswered']}", True)
    if not details.get("problem") or not details.get("landmark"):
        return result("keep", "Visit confirmed, but the problem or landmark is missing", True)
    return result("keep", "Customer confirmed and gave all details", bye="bye_keep")


STATUS = {"keep": "confirmed", "move": "confirmed", "hold": "human_review",
          "cancel": "cancelled", "release": "rebook_later"}


def decision_agent(state: CallState) -> dict:
    """Apply the decision to PostgreSQL, offer any freed place to the waiting list, log to MongoDB."""
    visit, details = state["visit"], state.get("details", {})
    decision = decide(state)
    slot = visit["slot"]

    if decision["action"] == "move":
        if db.move_visit(visit["id"], details["preferred_slot"]):
            slot = details["preferred_slot"]
        else:  # someone else took it during this call
            decision |= {"action": "hold", "sent_to_human": True, "bye": "bye_human",
                         "reason": "The new time was taken during the call, old place kept"}
    if decision["action"] in ("cancel", "release"):
        db.release_place(visit["id"])
    if "stop_calling" in state.get("flags", []):
        db.set_do_not_call(visit["customer_id"])
    # A confirmed visit with an open question is still confirmed.
    db.update_visit(visit["id"], STATUS[decision["action"]], details, decision["reason"])

    if decision["action"] in ("cancel", "release", "move"):
        decision["filled_by"] = db.fill_from_waiting_list(visit["slot"])

    bye = decision.pop("bye")                       # None when nobody picked up
    goodbye = say(bye, visit, slot=slot) if bye else ""
    logs.save("agent_decisions", state["call_id"], visit["id"], customer=visit["name"],
              details=details, flags=state.get("flags", []), **decision)
    return {"decision": decision, "say": goodbye, "transcript": [("agent", goodbye)] if bye else []}


def after_decision(state: CallState) -> str:
    return "human_handoff" if state["decision"]["sent_to_human"] else "end"


def human_handoff(state: CallState) -> dict:
    """Open a ticket for the team. Danger goes to the top of the queue."""
    priority = "urgent" if "urgent" in state.get("flags", []) else "normal"
    logs.open_ticket(state["call_id"], priority)
    return {"decision": state["decision"] | {"ticket": priority}}
