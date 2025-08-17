from typing import Optional
from datetime import date
from pydantic import BaseModel, EmailStr
import pydantic as _pydantic

# detect pydantic major version
_pydantic_version = getattr(_pydantic, "__version__", "1.0")
_pydantic_major = int(_pydantic_version.split(".")[0]) if _pydantic_version else 1

def _set_orm_mode(cls):
    if _pydantic_major >= 2:
        # Pydantic v2: use model_config
        cls.model_config = {"from_attributes": True}
    else:
        # Pydantic v1: use Config.orm_mode
        class Config:
            orm_mode = True
        cls.Config = Config


class UserBase(BaseModel):
    email: EmailStr

class UserCreate(UserBase):
    password: str

class UserOut(UserBase):
    id: int

# Token schema used by /auth/login and /auth/refresh
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: Optional[str] = "bearer"

class ContactBase(BaseModel):
    first_name: str
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birthday: Optional[date] = None

class ContactCreate(ContactBase):
    pass

class ContactUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    birthday: Optional[date] = None

class ContactOut(ContactBase):
    id: int
    user_id: int

# apply orm/attribute config compatibly
_set_orm_mode(UserOut)
_set_orm_mode(ContactOut)
