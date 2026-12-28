"""Call every customer for tomorrow, then print the final schedule. Customers follow a script."""
from app import db, logs
from app.call import CallFailed, run_call, scripted
from app.config import NO_ANSWER
from show_data import human_cases, schedule

CUSTOMERS = {
    "Anita Rao": ["1", "It does not spin, near City Library"],
    "Vikram Singh": ["2"],
    "Fatima Khan": ["1", "Actually, I will not be home"],
    "Suresh Kumar": [NO_ANSWER, NO_ANSWER],
    "Priya Nair": ["3", "Come sometime after lunch, maybe", "4 to 6 PM is fine", "It is not cooling", "Opposite the post office"],
    "Imran Sheikh": ["Do not call me again"],
    "Kavita Joshi": ["1", "The freezer is leaking water, next to Sunrise School"],
    "Arjun Reddy": ["1", "There is a burning smell from the washing machine"],
    "Sunita Devi": ["1", "फ्रिज ठंडा नहीं कर रहा है, शिव मंदिर के पास, वही समय ठीक है"],
    "Thomas George": ["1", "How much will the repair cost?", "The screen is black", "Behind the bus stand"],
    # These three come from the waiting list, so they are called as soon as they get a place.
    "Meena Pillai": ["1", "The fridge makes a loud noise, near Rose Garden"],
    "Geeta Kulkarni": ["1", "No hot water, near the water tank"],
    "Yusuf Ali": ["1", "No picture, only sound, next to the metro station"],
}


def main():
    db.reset(), logs.reset()
    while visit_id := db.next_visit_to_call():     # visits filled from the waiting list join this loop
        name = db.get_visit(visit_id)["name"]
        try:
            decision = run_call(visit_id, scripted(CUSTOMERS.get(name, [])))["decision"]
        except CallFailed as error:
            print(f"{name:<15} call failed, sent to a human: {error}")
            continue
        human = " [human]" if decision["sent_to_human"] else ""
        print(f"{name:<15} {decision['action']:<8} {decision['reason']}{human}", flush=True)
        if decision.get("filled_by"):
            print(f"{'':<15} filled   {decision['filled_by']['name']}: {decision['filled_by']['reason']}")
    schedule()
    human_cases()


if __name__ == "__main__":
    main()
