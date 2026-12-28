"""Create the tables and load fresh mock data. Run this before every demo."""
from app import db, logs

db.reset()
logs.reset()
print("PostgreSQL and MongoDB are ready: 10 visits, 3 technicians, 4 people waiting.")
