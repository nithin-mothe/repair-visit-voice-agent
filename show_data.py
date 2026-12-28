"""The database demo: tomorrow's schedule, one saved document and the cases sent to a human."""
import json

from rich.console import Console
from rich.table import Table

from app import db, logs

console = Console()


def schedule():
    table = Table(title="PostgreSQL: tomorrow's schedule by technician")
    for column in ("Technician", "Slot", "Customer", "Appliance", "Status", "Reason"):
        table.add_column(column)
    last = None
    for r in db.tomorrow_schedule():
        if last and r["technician"] != last:
            table.add_section()
        table.add_row(r["technician"], r["slot"], r["customer"], r["appliance"], r["status"], r["reason"])
        last = r["technician"]
    console.print(table)


def human_cases():
    table = Table(title='MongoDB: agent_decisions.find({"sent_to_human": true})')
    for column in ("Priority", "Customer", "Action", "Reason"):
        table.add_column(column)
    for d in logs.sent_to_human():
        table.add_row(d["ticket"]["priority"], d["customer"], d["action"], d["reason"])
    console.print(table)


def one_document():
    document = logs.mongo["extracted_details"].find_one({"extracted.landmark": {"$ne": None}}, {"_id": 0})
    if document:
        console.print("[bold]MongoDB: one saved document from extracted_details[/bold]")
        console.print_json(json.dumps(document, default=str, ensure_ascii=False))


if __name__ == "__main__":
    schedule()
    one_document()
    human_cases()
