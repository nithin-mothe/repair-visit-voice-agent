"""PostgreSQL: customers, visits, schedule, waiting list and call responses."""
import psycopg
from psycopg.rows import dict_row

from app.config import DATABASE_URL, ROOT, SLOTS


def connect():
    """Each function opens one connection. Leaving the "with" block commits, an error rolls back."""
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, options="-c timezone=Asia/Kolkata")


def reset():
    with connect() as conn:
        conn.execute((ROOT / "db/schema.sql").read_text(encoding="utf-8"))
        conn.execute((ROOT / "db/seed.sql").read_text(encoding="utf-8"))


def get_visit(visit_id: int) -> dict:
    with connect() as conn:
        return conn.execute(
            """SELECT v.id, v.appliance, v.problem, v.landmark, v.status, s.slot, t.name AS technician,
                      c.id AS customer_id, c.name, c.phone, c.language, c.do_not_call
               FROM visits v
               JOIN customers c        ON c.id = v.customer_id
               LEFT JOIN schedule s    ON s.visit_id = v.id
               LEFT JOIN technicians t ON t.id = s.technician_id
               WHERE v.id = %s""", (visit_id,)).fetchone()


def next_visit_to_call() -> int | None:
    """The next booked visit nobody has called yet. Skips customers who asked for no calls."""
    with connect() as conn:
        row = conn.execute(
            """SELECT v.id FROM visits v JOIN customers c ON c.id = v.customer_id
               WHERE v.status = 'booked' AND NOT c.do_not_call
                 AND NOT EXISTS (SELECT 1 FROM call_responses r WHERE r.visit_id = v.id)
               ORDER BY v.id LIMIT 1""").fetchone()
    return row["id"] if row else None


def free_slots() -> list[str]:
    """Slots tomorrow where at least one technician has no visit."""
    with connect() as conn:
        rows = conn.execute(
            """SELECT slot, count(*) AS taken, (SELECT count(*) FROM technicians) AS total
               FROM schedule WHERE visit_date = CURRENT_DATE + 1 GROUP BY slot""").fetchall()
    full = {r["slot"] for r in rows if r["taken"] >= r["total"]}
    return [s for s in SLOTS if s not in full]


def save_response(visit_id: int, attempt: int, raw_input: str, meaning: str):
    with connect() as conn:
        conn.execute("INSERT INTO call_responses (visit_id, attempt, raw_input, meaning) VALUES (%s, %s, %s, %s)",
                     (visit_id, attempt, raw_input, meaning))


def update_visit(visit_id: int, status: str, details: dict, reason: str):
    """Save the call result. COALESCE keeps the old value when the customer gave no new one."""
    with connect() as conn:
        conn.execute("""UPDATE visits SET status = %s, problem = COALESCE(%s, problem),
                        landmark = COALESCE(%s, landmark) WHERE id = %s""",
                     (status, details.get("problem"), details.get("landmark"), visit_id))
        conn.execute("""UPDATE schedule s
                        SET reason = CASE WHEN v.from_waiting_list THEN 'From the waiting list. ' ELSE '' END || %s
                        FROM visits v WHERE v.id = s.visit_id AND v.id = %s""", (reason, visit_id))


def set_do_not_call(customer_id: int):
    with connect() as conn:
        conn.execute("UPDATE customers SET do_not_call = TRUE WHERE id = %s", (customer_id,))


def move_visit(visit_id: int, slot: str) -> bool:
    """Try each technician in this slot. The primary key refuses one who is already busy."""
    with connect() as conn:
        technicians = conn.execute("SELECT id FROM technicians ORDER BY id").fetchall()
        for tech in technicians:
            try:
                with conn.transaction():
                    conn.execute("UPDATE schedule SET technician_id = %s, slot = %s WHERE visit_id = %s",
                                 (tech["id"], slot, visit_id))
                return True
            except psycopg.errors.UniqueViolation:
                continue
    return False


def release_place(visit_id: int):
    with connect() as conn:
        conn.execute("DELETE FROM schedule WHERE visit_id = %s", (visit_id,))


def fill_from_waiting_list(slot: str) -> dict | None:
    """Give a free place in this slot to the first waiting customer who wants it.

    Everything is one transaction: the customer is placed completely or not at all.
    SKIP LOCKED means two calls ending together can never pick the same person.
    """
    with connect() as conn:
        waiting = conn.execute(
            """SELECT w.id, w.customer_id, w.appliance, c.name
               FROM waiting_list w JOIN customers c ON c.id = w.customer_id
               WHERE w.status = 'waiting' AND w.wanted_slot = %s AND NOT c.do_not_call
               ORDER BY w.id LIMIT 1 FOR UPDATE OF w SKIP LOCKED""", (slot,)).fetchone()
        tech = conn.execute(
            """SELECT id, name FROM technicians WHERE id NOT IN
                 (SELECT technician_id FROM schedule WHERE visit_date = CURRENT_DATE + 1 AND slot = %s)
               ORDER BY id LIMIT 1""", (slot,)).fetchone()
        if not waiting or not tech:
            return None
        reason = f"First on the waiting list for {SLOTS[slot]}"
        visit_id = conn.execute(
            """INSERT INTO visits (customer_id, visit_date, appliance, from_waiting_list)
               VALUES (%s, CURRENT_DATE + 1, %s, TRUE) RETURNING id""",
            (waiting["customer_id"], waiting["appliance"])).fetchone()["id"]
        conn.execute("INSERT INTO schedule VALUES (%s, CURRENT_DATE + 1, %s, %s, %s)",
                     (tech["id"], slot, visit_id, reason))
        conn.execute("UPDATE waiting_list SET status = 'placed' WHERE id = %s", (waiting["id"],))
    return {"visit_id": visit_id, "name": waiting["name"], "technician": tech["name"], "reason": reason}


def tomorrow_schedule() -> list[dict]:
    with connect() as conn:
        return conn.execute((ROOT / "db/tomorrow.sql").read_text(encoding="utf-8")).fetchall()
