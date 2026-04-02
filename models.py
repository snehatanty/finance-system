from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from database import Base


class User(Base):
    __tablename__ = "users"

    id         = Column(Integer, primary_key=True, index=True)
    username   = Column(String(50), unique=True, nullable=False, index=True)
    email      = Column(String(100), unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role       = Column(String(20), nullable=False, default="viewer")  # viewer | analyst | admin
    is_active  = Column(Boolean, default=True)

    transactions = relationship("Transaction", back_populates="owner")


class Transaction(Base):
    __tablename__ = "transactions"

    id       = Column(Integer, primary_key=True, index=True)
    amount   = Column(Float, nullable=False)
    type     = Column(String(10), nullable=False)       # income | expense
    category = Column(String(100), nullable=False)
    date     = Column(Date, nullable=False)             # proper Date type, not String
    notes    = Column(String(500), nullable=True)
    user_id  = Column(Integer, ForeignKey("users.id"), nullable=False)

    owner = relationship("User", back_populates="transactions")