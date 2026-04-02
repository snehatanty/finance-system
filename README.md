# Finance Tracking System — Python Backend

A FastAPI-based backend for managing and analysing personal financial records with JWT authentication and role-based access control.

---

## Tech Stack

| Layer | Tool |
|---|---|
| Framework | FastAPI |
| Database | SQLite via SQLAlchemy 2.0 |
| Auth | JWT (python-jose) + bcrypt (passlib) |
| Validation | Pydantic v2 |
| Config | python-dotenv |

---

## Setup

```bash
# 1. Clone / navigate to project folder
cd finance_system

# 2. Create and activate virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure environment (edit SECRET_KEY before deploying)
cp .env.example .env

# 5. Seed the database with test users and sample data
python seed.py

# 6. Run the server
uvicorn main:app --reload
```

API is now live at **http://localhost:8000**

Interactive docs: **http://localhost:8000/docs**

---

## Test Credentials

| Username | Password | Role | Access |
|---|---|---|---|
| admin | admin123 | admin | Full CRUD + analytics |
| analyst | analyst123 | analyst | Read + analytics |
| viewer | viewer123 | viewer | Read only |

---

## Role Permissions

| Endpoint | viewer | analyst | admin |
|---|---|---|---|
| GET /transactions/ | ✓ | ✓ | ✓ |
| GET /transactions/{id} | ✓ | ✓ | ✓ |
| GET /summary/ | ✗ | ✓ | ✓ |
| POST /transactions/ | ✗ | ✗ | ✓ |
| PUT /transactions/{id} | ✗ | ✗ | ✓ |
| DELETE /transactions/{id} | ✗ | ✗ | ✓ |
| GET /users/ | ✗ | ✗ | ✓ |

---

## API Reference

### Authentication

**POST /auth/register** — Register a new user
```json
{
  "username": "john",
  "email": "john@example.com",
  "password": "secret123",
  "role": "viewer"
}
```

**POST /auth/login** — Login (form data: username + password) → returns JWT token

**GET /auth/me** — Current user profile (requires token)

---

### Transactions

**POST /transactions/** *(admin only)*
```json
{
  "amount": 5000.00,
  "type": "income",
  "category": "Salary",
  "date": "2025-04-01",
  "notes": "April salary"
}
```

**GET /transactions/** — List with optional filters
```
?type=income
?category=Salary
?start_date=2025-01-01&end_date=2025-03-31
?skip=0&limit=10
```

**PUT /transactions/{id}** *(admin only)* — Update a transaction

**DELETE /transactions/{id}** *(admin only)* — Delete a transaction

---

### Analytics

**GET /summary/** *(analyst + admin)*

Returns:
```json
{
  "total_income": 15000.0,
  "total_expense": 8500.0,
  "balance": 6500.0,
  "category_breakdown": [
    { "category": "Salary", "total": 15000.0 }
  ],
  "monthly_summary": [
    { "month": "2025-03", "total": 9200.0 }
  ],
  "recent_transactions": [...]
}
```

---

## How to Use the API (step-by-step)

1. Open http://localhost:8000/docs
2. Use **POST /auth/login** with username `admin` and password `admin123`
3. Copy the `access_token` from the response
4. Click **Authorize** (top right in docs), paste the token
5. All subsequent requests will be authenticated

---

## Project Structure

```
finance_system/
├── main.py          # FastAPI app and all route definitions
├── models.py        # SQLAlchemy ORM models (User, Transaction)
├── schemas.py       # Pydantic request/response schemas
├── crud.py          # Database operations (all DB logic lives here)
├── auth.py          # JWT creation, password hashing
├── dependencies.py  # Reusable FastAPI dependencies (auth guards, role checks)
├── database.py      # Engine, session, Base
├── seed.py          # Test data seeder
├── .env             # Environment config (not committed to git)
└── requirements.txt
```

---

## Assumptions Made

- SQLite is used for simplicity; swapping to PostgreSQL only requires changing `DATABASE_URL` in `.env`.
- Each transaction is owned by the user who created it. Viewers and analysts can see all transactions (not just their own) — this matches a shared finance dashboard scenario.
- The `summary` endpoint aggregates across all transactions, not per-user, since the assignment describes a shared finance system.
- `role` can be set at registration for testing convenience. In production this would be admin-controlled only.
- Dates are stored as proper SQL `Date` columns, enabling correct range filtering and monthly grouping at the DB level.

---

## Key Design Decisions

- **Role is in the JWT token**, not a query parameter — the server reads it from the authenticated session, so it cannot be spoofed.
- **DB-side aggregation** in `/summary/` uses `func.sum()` and `group_by()` — no Python-side loops over all rows.
- **`Literal["income", "expense"]`** in the Pydantic schema catches invalid type values before they reach the route handler.
- **`try/except SQLAlchemyError` with rollback** on every commit, so DB errors return clean 500 responses instead of leaving the session in a broken state.
- **Filter route merged into `GET /transactions/`** as optional query params — avoids the FastAPI route-ordering bug where `/filter/` would match `/{id}`.
