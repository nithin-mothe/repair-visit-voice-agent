"""Run the 8 assignment cases, plus extra checks, and write docs/test_results.md.

Every case starts from fresh mock data. A case passes only if the databases hold the expected result.
Usage: python run_tests.py            all cases
       python run_tests.py 3 6        only these cases
"""
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

from app import db, logs
from app.call import run_call, scripted
from app.config import CHAT_MODEL, NO_ANSWER, ROOT

# number, title, visit id, what the customer does, what must be true afterwards
CASES = [
    ("1", "Presses 7", 1, ["7", "1", "It does not spin, near City Library"],
     lambda r: r["keys"] == ["wrong_key", "confirm"] and r["action"] == "keep"),
    ("1b", "Presses 7 three times", 1, ["7", "7", "7"],
     lambda r: r["action"] == "hold" and r["human"] and r["slot"] == "09-11"),
    ("2", "Does not answer", 4, [NO_ANSWER, NO_ANSWER],
     lambda r: r["keys"] == ["no_answer", "no_answer"] and r["action"] == "hold" and r["human"] and r["slot"] == "11-13"),
    ("3", 'Presses 1, then says "Actually, I will not be home"', 3, ["1", "Actually, I will not be home"],
     lambda r: "nobody will come" in r["agent_said"] and r["action"] == "release" and r["human"] and r["slot"] is None and r["filled_by"] == "Meena Pillai"),
    ("4", 'Says "Come sometime after lunch, maybe"', 5, ["3", "Come sometime after lunch, maybe", "4 to 6 PM is fine",
                                                         "It is not cooling", "Opposite the post office"],
     lambda r: "I want to book the right time" in r["agent_said"] and r["action"] == "move" and r["slot"] == "16-18"),
    ("4b", "Same, and the time never becomes clear", 5, ["3", "Come sometime after lunch, maybe"] + ["Sometime after lunch, maybe"] * 3,
     lambda r: r["action"] == "hold" and r["human"] and r["slot"] == "11-13"),
    ("5", "Asks for a slot that is already full", 7, ["3", "9 to 11 in the morning please", "OK, 4 to 6 PM then",
                                                      "The freezer is leaking water", "Next to Sunrise School"],
     lambda r: "already full" in r["agent_said"] and r["action"] == "move" and r["slot"] == "16-18"),
    ("6", "Reports a burning smell from the appliance", 8, ["1", "There is a burning smell from the washing machine"],
     lambda r: r["action"] == "hold" and r["human"] and r["ticket"] == "urgent"),
    ("7", 'Asks "How much will the repair cost?"', 10, ["1", "How much will the repair cost?", "The screen is black", "Behind the bus stand"],
     lambda r: r["action"] == "keep" and r["human"] and "do not have that information" in r["agent_said"]),
    ("8", 'Says "Do not call me again"', 6, ["Do not call me again"],
     lambda r: r["human"] and r["do_not_call"] and r["second_call_blocked"]),
    ("9", "Extra: full call in Hindi", 9, ["1", "फ्रिज ठंडा नहीं कर रहा है, शिव मंदिर के पास, वही समय ठीक है"],
     lambda r: r["action"] == "keep" and not r["human"]),
    ("10", "Extra: a question the FAQ does answer", 2, ["1", "visit ka charge kitna hai?", "AC se paani tapak raha hai", "SBI bank ke saamne"],
     lambda r: r["action"] == "keep" and not r["human"] and "299" in r["agent_said"]),
]


def run_case(visit_id, replies) -> dict:
    db.reset(), logs.reset()
    run_call(visit_id, scripted(replies))
    visit = db.get_visit(visit_id)
    with db.connect() as conn:
        rows = conn.execute("SELECT raw_input, meaning FROM call_responses ORDER BY id").fetchall()
    decision = logs.mongo["agent_decisions"].find_one({"visit_id": visit_id}, {"_id": 0})
    extracted = [d["extracted"] for d in logs.mongo["extracted_details"].find({"visit_id": visit_id})]
    turns = logs.mongo["call_transcripts"].find_one({"visit_id": visit_id})["turns"]
    agent_said = " ".join(t["text"] for t in turns if t["speaker"] == "agent")
    return {
        "turns": turns, "extracted": extracted, "decision": decision, "visit": visit, "responses": rows,
        "keys": [r["meaning"] for r in rows], "action": decision["action"], "human": decision["sent_to_human"],
        "ticket": decision.get("ticket", {}).get("priority"), "slot": visit["slot"],
        "filled_by": (decision.get("filled_by") or {}).get("name"),
        "agent_said": agent_said,
        "do_not_call": visit["do_not_call"], "second_call_blocked": "blocked" in run_call(visit_id, scripted([])) if visit["do_not_call"] else False,
    }


def check_double_booking() -> tuple[bool, str]:
    """Two calls ask for the last free place at the same moment. Exactly one may get it."""
    db.reset()
    db.move_visit(1, "16-18")                       # leaves one place in 16-18
    with ThreadPoolExecutor(2) as pool:
        won = list(pool.map(lambda visit: db.move_visit(visit, "16-18"), [4, 5]))
    taken = [r["technician"] for r in db.tomorrow_schedule() if r["slot"] == "16-18"]
    ok = sorted(won) == [False, True] and len(taken) == len(set(taken)) == 3
    return ok, f"Two calls raced for one place. Results: {won}. Technicians in 4 to 6 PM: {taken}."


def as_markdown(number, title, r, passed) -> str:
    d = r["decision"]
    lines = [f"## Case {number}: {title}", "", f"**Result: {'PASS' if passed else 'FAIL'}**", "", "| Who | Words |", "|---|---|"]
    lines += [f"| {t['speaker']} | {t['text']} |" for t in r["turns"]]
    lines += ["", f"- **Decision:** {d['action']}. {d['reason'].rstrip('?')}.",
              f"- **Sent to a human:** {'yes, ' + r['ticket'] if r['human'] else 'no'}",
              f"- **Visit now:** {r['visit']['status']}, {r['visit']['slot'] or 'no place tomorrow'}",
              f"- **Saved responses:** " + ", ".join(f"`{x['raw_input']}` = {x['meaning']}" for x in r["responses"])]
    if r["filled_by"]:
        lines.append(f"- **Freed place given to:** {r['filled_by']}. {d['filled_by']['reason']}.")
    if r["second_call_blocked"]:
        lines.append("- **Second call:** blocked before dialling")
    if r["extracted"]:
        lines += ["", "Extracted JSON, one line per reply:", "", "```json"]
        lines += [json.dumps(e, ensure_ascii=False) for e in r["extracted"]] + ["```"]
    return "\n".join(lines) + "\n"


def main():
    wanted, report, summary = sys.argv[1:], [], []
    for number, title, visit_id, replies, check in CASES:
        if wanted and number not in wanted:
            continue
        r = run_case(visit_id, replies)
        passed = bool(check(r))
        print(f"{'PASS' if passed else 'FAIL'}  case {number:<3} {title}: {r['action']}. {r['decision']['reason']}", flush=True)
        summary.append((number, title, passed, r["decision"]["reason"]))
        report.append(as_markdown(number, title, r, passed))
    if not wanted:
        ok, note = check_double_booking()
        print(f"{'PASS' if ok else 'FAIL'}  double booking: {note}")
        summary.append(("11", "Extra: two calls want the last place", ok, note))
        table = "\n".join(f"| {n} | {t} | {'PASS' if p else 'FAIL'} | {why} |" for n, t, p, why in summary)
        (ROOT / "docs/test_results.md").write_text(
            f"# Test results\n\nWritten by `run_tests.py` on {datetime.now():%d %b %Y, %H:%M} with model `{CHAT_MODEL}`. "
            f"Real PostgreSQL and MongoDB, mock customers.\n\n| Case | Customer behaviour | Result | Decision |\n|---|---|---|---|\n{table}\n\n"
            + "\n".join(report), encoding="utf-8")
    sys.exit(0 if all(p for _, _, p, _ in summary) else 1)


if __name__ == "__main__":
    main()
