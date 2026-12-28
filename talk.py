"""Play the customer yourself: python talk.py 3   (3 is the visit number, 1 to 10)

Type 1, 2 or 3, or a sentence in Hindi or English. Press Enter alone for no answer.
"""
import sys

from app.call import run_call

visit_id = int(sys.argv[1]) if len(sys.argv) > 1 else 1
result = run_call(visit_id, lambda prompt: input(f"\nAGENT: {prompt}\nYOU:   "))

if "blocked" in result:
    print(result["blocked"])
else:
    decision = result["decision"]
    print(f"\nAGENT: {result['say']}\n\nDECISION: {decision['action']}. {decision['reason']}.")
    print(f"HUMAN:    {'yes, ' + decision['ticket'] if decision['sent_to_human'] else 'no'}")
    if decision.get("filled_by"):
        print(f"FILLED:   the free place went to {decision['filled_by']['name']}")
