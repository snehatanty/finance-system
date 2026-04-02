from pydantic import BaseModel, Field, EmailStr
from datetime import date
from typing import Optional, Literal


# ─── Auth schemas ───────────────────────────────────────────────────────────

class UserCreate(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., max_length=100)
    password: str = Field(..., min_length=6)
    role: Literal["viewer", "analyst", "admin"] = "viewer"


class UserResponse(BaseModel):
    id: int
    username: str
    email: str
    role: str
    is_active: bool

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


# ─── Transaction schemas ─────────────────────────────────────────────────────

class TransactionCreate(BaseModel):
    amount:   float = Field(..., gt=0, description="Must be greater than 0")
    type:     Literal["income", "expense"]          # validated at schema level
    category: str   = Field(..., min_length=1, max_length=100)
    date:     date
    notes:    Optional[str] = Field(None, max_length=500)

    class Config:
        from_attributes = True


class TransactionResponse(TransactionCreate):
    id: int
    user_id: int

    class Config:
        from_attributes = True


# ─── Summary schemas ─────────────────────────────────────────────────────────

class CategoryBreakdown(BaseModel):
    category: str
    total: float


class MonthlySummary(BaseModel):
    month: str
    total: float


class SummaryResponse(BaseModel):
    total_income: float
    total_expense: float
    balance: float
    category_breakdown: list[CategoryBreakdown]
    monthly_summary: list[MonthlySummary]
    recent_transactions: list[TransactionResponse]