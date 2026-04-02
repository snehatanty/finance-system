"""
Run this once to seed the database with test users and sample transactions.
    python seed.py
"""
from datetime import date, timedelta
import random
from database import SessionLocal, Base, engine
import models
import crud
import schemas

Base.metadata.create_all(bind=engine)

db = SessionLocal()

CATEGORIES = ["Food", "Rent", "Salary", "Freelance", "Utilities", "Transport", "Entertainment", "Healthcare"]

def seed():
    # ── Create users for each role ──────────────────────────────────────────
    users_data = [
        schemas.UserCreate(username="admin",    email="admin@finance.com",    password="admin123",    role="admin"),
        schemas.UserCreate(username="analyst",  email="analyst@finance.com",  password="analyst123",  role="analyst"),
        schemas.UserCreate(username="viewer",   email="viewer@finance.com",   password="viewer123",   role="viewer"),
    ]

    created_users = []
    for u in users_data:
        existing = crud.get_user_by_username(db, u.username)
        if existing:
            print(f"User '{u.username}' already exists, skipping.")
            created_users.append(existing)
        else:
            user = crud.create_user(db, u)
            print(f"Created user: {user.username} ({user.role})")
            created_users.append(user)

    admin_user = created_users[0]

    # ── Seed 30 sample transactions ─────────────────────────────────────────
    today = date.today()
    txn_count = db.query(models.Transaction).count()

    if txn_count > 0:
        print(f"Transactions already seeded ({txn_count} found), skipping.")
    else:
        for i in range(30):
            txn_date = today - timedelta(days=random.randint(0, 90))
            txn_type = random.choice(["income", "expense"])
            category = random.choice(CATEGORIES[:2] if txn_type == "income" else CATEGORIES[2:])
            amount   = round(random.uniform(100, 5000), 2)

            txn = schemas.TransactionCreate(
                amount=amount,
                type=txn_type,
                category=category,
                date=txn_date,
                notes=f"Sample {txn_type} for {category}",
            )
            crud.create_transaction(db, txn, admin_user.id)

        print("Seeded 30 transactions.")

    db.close()
    print("\nDone! Test credentials:")
    print("  admin   / admin123   → full access")
    print("  analyst / analyst123 → read + analytics")
    print("  viewer  / viewer123  → read only")

if __name__ == "__main__":
    seed()