"""
Pydantic schemas for request and response bodies.

FastAPI uses these schemas to validate and serialize data moving between
clients and the backend. These models also document the API in the
automatically generated OpenAPI spec.
"""

from datetime import date, datetime
from enum import Enum
from typing import Optional, List
from pydantic import BaseModel, EmailStr


class Role(str, Enum):
    donor = "donor"
    ngo = "ngo"
    volunteer = "volunteer"


class UserBase(BaseModel):
    """Common attributes shared by all users."""

    username: str
    email: EmailStr
    state: str
    district: str
    role: Role


class UserCreate(UserBase):
    """User registration model.

    The password is only sent from the client to the server and never
    returned back to the client.
    """

    password: str


class UserOut(UserBase):
    """Public representation of a user.

    Password and sensitive fields are omitted. The ``id`` and
    ``available`` fields are included so that callers can uniquely
    identify and filter volunteers.
    """

    id: int
    available: bool
    created_at: datetime

    class Config:
        # In Pydantic v2, orm_mode has been renamed to from_attributes
        # to indicate that models are created from ORM objects
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class FoodBase(BaseModel):
    description: str
    quantity: str
    expiry_date: date


class FoodCreate(FoodBase):
    """Schema used when donors create or update food items."""

    pass


class FoodOut(FoodBase):
    id: int
    donor_id: int
    state: str
    district: str
    available: bool
    created_at: datetime

    class Config:
        from_attributes = True


class RequestCreate(BaseModel):
    food_id: int


class RequestOut(BaseModel):
    id: int
    food_id: int
    ngo_id: int
    status: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class VolunteerAssignmentCreate(BaseModel):
    request_id: int
    volunteer_id: int


class VolunteerAssignmentOut(BaseModel):
    id: int
    request_id: int
    volunteer_id: int
    status: str
    assigned_at: datetime
    collected_at: Optional[datetime]
    delivered_at: Optional[datetime]

    class Config:
        from_attributes = True