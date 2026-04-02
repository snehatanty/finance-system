from datetime import date
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import crud
import models
import schemas
from auth import create_access_token, verify_password
from database import Base, engine
from dependencies import get_db, get_current_user, require_viewer, require_analyst, require_admin

# Create all tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Finance Tracking System",
    description="A backend API for managing personal financial records with role-based access.",
    version="1.0.0",
)


# ─── Auth Routes ─────────────────────────────────────────────────────────────

@app.post("/auth/register", response_model=schemas.UserResponse, status_code=201, tags=["Auth"])
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    """Register a new user. Role defaults to 'viewer'."""
    existing = crud.get_user_by_username(db, user.username)
    if existing:
        raise HTTPException(status_code=400, detail="Username already taken")
    try:
        return crud.create_user(db, user)
    except IntegrityError:
        raise HTTPException(status_code=400, detail="Email already registered")


@app.post("/auth/login", response_model=schemas.Token, tags=["Auth"])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Login and receive a JWT access token."""
    user = crud.get_user_by_username(db, form.username)
    if not user or not verify_password(form.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": user.username, "role": user.role})
    return {"access_token": token, "token_type": "bearer"}


@app.get("/auth/me", response_model=schemas.UserResponse, tags=["Auth"])
def me(current_user: models.User = Depends(get_current_user)):
    """Return the currently authenticated user's profile."""
    return current_user


# ─── Admin: User Management ───────────────────────────────────────────────────

@app.get("/users/", response_model=list[schemas.UserResponse], tags=["Admin"])
def list_users(
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    """Admin only: list all users."""
    return crud.get_all_users(db)


# ─── Transaction Routes ───────────────────────────────────────────────────────

@app.post("/transactions/", response_model=schemas.TransactionResponse, status_code=201, tags=["Transactions"])
def create(
    txn: schemas.TransactionCreate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_admin),
):
    """Admin only: create a new transaction."""
    return crud.create_transaction(db, txn, current_user.id)


@app.get("/transactions/", response_model=list[schemas.TransactionResponse], tags=["Transactions"])
def list_transactions(
    skip: int = 0,
    limit: int = 10,
    type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_viewer),
):
    """
    All roles: list transactions with optional filters.
    - Filter by type (income/expense), category, start_date, end_date.
    - Supports pagination via skip and limit.
    """
    return crud.get_transactions(db, skip, limit, type, category, start_date, end_date)


@app.get("/transactions/{txn_id}", response_model=schemas.TransactionResponse, tags=["Transactions"])
def get_one(
    txn_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_viewer),
):
    """All roles: get a single transaction by ID."""
    txn = crud.get_transaction_by_id(db, txn_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn


@app.put("/transactions/{txn_id}", response_model=schemas.TransactionResponse, tags=["Transactions"])
def update(
    txn_id: int,
    txn: schemas.TransactionCreate,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    """Admin only: update an existing transaction."""
    updated = crud.update_transaction(db, txn_id, txn)
    if not updated:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return updated


@app.delete("/transactions/{txn_id}", response_model=schemas.TransactionResponse, tags=["Transactions"])
def delete(
    txn_id: int,
    db: Session = Depends(get_db),
    _: models.User = Depends(require_admin),
):
    """Admin only: delete a transaction."""
    txn = crud.delete_transaction(db, txn_id)
    if not txn:
        raise HTTPException(status_code=404, detail="Transaction not found")
    return txn


# ─── Summary Route ────────────────────────────────────────────────────────────

@app.get("/summary/", response_model=schemas.SummaryResponse, tags=["Analytics"])
def summary(
    db: Session = Depends(get_db),
    current_user: models.User = Depends(require_analyst),
):
    """
    Analyst and Admin: financial summary.
    Returns total income, expenses, balance, category breakdown,
    monthly totals, and 5 most recent transactions.
    """
    return crud.get_summary(db)