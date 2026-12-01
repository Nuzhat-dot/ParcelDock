from pydantic import BaseModel, ConfigDict, EmailStr, Field
from typing import Literal

class UserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

class UserPublic(BaseModel):
    id: int
    email: str
    role: str

class Token(BaseModel):
    access_token: str
    token_type: str

class ParcelCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tracking_number: str
    courier: str
    description: str
    recipient_id: int


class ParcelUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    courier: str
    description: str


class ParcelStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: Literal["registered", "in_transit", "ready"]

