from datetime import date
from typing import Optional

from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

import models
import schemas
from auth import hash_password


# ─── Users ───────────────────────────────────────────────────────────────────

def create_user(db: Session, user: schemas.UserCreate) -> models.User:
    new_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=hash_password(user.password),
        role=user.role,
    )
    db.add(new_user)
    try:
        db.commit()
        db.refresh(new_user)
    except SQLAlchemyError:
        db.rollback()
        raise
    return new_user


def get_user_by_username(db: Session, username: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.username == username).first()


def get_all_users(db: Session) -> list[models.User]:
    return db.query(models.User).all()


# ─── Transactions ─────────────────────────────────────────────────────────────

def create_transaction(
    db: Session, txn: schemas.TransactionCreate, user_id: int
) -> models.Transaction:
    new_txn = models.Transaction(**txn.model_dump(), user_id=user_id)
    db.add(new_txn)
    try:
        db.commit()
        db.refresh(new_txn)
    except SQLAlchemyError:
        db.rollback()
        raise
    return new_txn


def get_transactions(
    db: Session,
    skip: int = 0,
    limit: int = 10,
    txn_type: Optional[str] = None,
    category: Optional[str] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> list[models.Transaction]:
    query = db.query(models.Transaction)

    if txn_type:
        query = query.filter(models.Transaction.type == txn_type)
    if category:
        query = query.filter(models.Transaction.category.ilike(f"%{category}%"))
    if start_date:
        query = query.filter(models.Transaction.date >= start_date)
    if end_date:
        query = query.filter(models.Transaction.date <= end_date)

    return query.order_by(models.Transaction.date.desc()).offset(skip).limit(limit).all()


def get_transaction_by_id(db: Session, txn_id: int) -> Optional[models.Transaction]:
    return db.query(models.Transaction).filter(models.Transaction.id == txn_id).first()


def update_transaction(
    db: Session, txn_id: int, txn: schemas.TransactionCreate
) -> Optional[models.Transaction]:
    existing = get_transaction_by_id(db, txn_id)
    if not existing:
        return None

    for field, value in txn.model_dump(exclude_unset=True).items():
        setattr(existing, field, value)

    try:
        db.commit()
        db.refresh(existing)
    except SQLAlchemyError:
        db.rollback()
        raise
    return existing


def delete_transaction(db: Session, txn_id: int) -> Optional[models.Transaction]:
    txn = get_transaction_by_id(db, txn_id)
    if not txn:
        return None
    db.delete(txn)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    return txn


# ─── Summary (DB-side aggregation) ───────────────────────────────────────────

def get_summary(db: Session) -> dict:
    # Total income and expense using DB aggregation — no Python-side looping
    totals = (
        db.query(
            models.Transaction.type,
            func.sum(models.Transaction.amount).label("total"),
        )
        .group_by(models.Transaction.type)
        .all()
    )
    total_income  = next((r.total for r in totals if r.type == "income"),  0.0)
    total_expense = next((r.total for r in totals if r.type == "expense"), 0.0)

    # Category breakdown
    category_rows = (
        db.query(
            models.Transaction.category,
            func.sum(models.Transaction.amount).label("total"),
        )
        .group_by(models.Transaction.category)
        .all()
    )

    # Monthly totals — SQLite strftime works on Date columns
    monthly_rows = (
        db.query(
            func.strftime("%Y-%m", models.Transaction.date).label("month"),
            func.sum(models.Transaction.amount).label("total"),
        )
        .group_by("month")
        .order_by("month")
        .all()
    )

    # 5 most recent transactions
    recent = (
        db.query(models.Transaction)
        .order_by(models.Transaction.date.desc())
        .limit(5)
        .all()
    )

    return {
        "total_income":        round(total_income, 2),
        "total_expense":       round(total_expense, 2),
        "balance":             round(total_income - total_expense, 2),
        "category_breakdown":  [{"category": r.category, "total": round(r.total, 2)} for r in category_rows],
        "monthly_summary":     [{"month": r.month, "total": round(r.total, 2)} for r in monthly_rows],
        "recent_transactions": recent,
    }