from typing import Optional, List
from pydantic import BaseModel, EmailStr
from datetime import date


# --- USER SCHEMAS ---
class UserBase(BaseModel):
    email: EmailStr


class UserCreate(UserBase):
    password: str


class UserOut(UserBase):
    id: int
    is_verified: bool
    avatar_url: Optional[str] = None

    class Config:
        orm_mode = True


# --- TOKEN SCHEMAS ---
class Token(BaseModel):
    access_token: str
    refresh_token: str


# --- CONTACT SCHEMAS ---
class ContactBase(BaseModel):
    name: str
    surname: str
    email: EmailStr
    phone: str
    birthday: Optional[date] = None


class ContactCreate(ContactBase):
    pass


class ContactUpdate(BaseModel):
    name: Optional[str] = None
    surname: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birthday: Optional[date] = None


class ContactOut(ContactBase):
    id: int

    class Config:
        orm_mode = True
