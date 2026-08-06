from datetime import datetime
from typing import Optional, Any

from pydantic import BaseModel, EmailStr, Field


# --- Auth ---

class UserCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    plan: str
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# --- Datasets ---

class DatasetListItem(BaseModel):
    id: str
    name: str
    status: str
    row_count: Optional[int] = None
    col_count: Optional[int] = None
    insights_status: str
    share_code: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class DatasetDetail(DatasetListItem):
    profile: Optional[dict[str, Any]] = None
    insights: Optional[list[dict[str, Any]]] = None
    error_message: Optional[str] = None

    class Config:
        from_attributes = True


class ShareOut(BaseModel):
    share_code: str


class UpgradeRequest(BaseModel):
    plan: str = Field(pattern="^(free|pro|team)$")


class PlanOut(BaseModel):
    id: str
    name: str
    price: str
    features: list[str]
