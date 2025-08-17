import os
import secrets
from typing import List

from fastapi import FastAPI, Depends, HTTPException, Query, UploadFile, File
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi_limiter.depends import RateLimiter
from sqlalchemy.orm import Session

import cloudinary
import cloudinary.uploader

from app import models, schemas, crud, utils, auth
from app.database import SessionLocal, init_db
from app.mail import send_verification_email


# --- INIT ---
init_db()
app = FastAPI(title="Contacts API", version="2.0")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],   # ⚠️ замініть на потрібні домени
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cloudinary setup
cloudinary.config(
    cloud_name=os.getenv("CLOUDINARY_CLOUD_NAME"),
    api_key=os.getenv("CLOUDINARY_API_KEY"),
    api_secret=os.getenv("CLOUDINARY_API_SECRET"),
    secure=True
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# --- AUTH ---
@app.post("/auth/signup", response_model=schemas.UserOut, status_code=201)
def signup(user_in: schemas.UserCreate, db: Session = Depends(get_db)):
    existing = db.query(models.User).filter(models.User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="User already exists")
    hashed = auth.get_password_hash(user_in.password)
    verification_token = secrets.token_urlsafe(32)
    user = models.User(
        email=user_in.email,
        hashed_password=hashed,
        is_verified=False,
        verification_token=verification_token
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    send_verification_email(user.email, verification_token)
    return user


@app.get("/auth/verify/{token}")
def verify_email(token: str, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.verification_token == token).first()
    if not user:
        raise HTTPException(status_code=400, detail="Invalid verification token")
    user.is_verified = True
    user.verification_token = None
    db.commit()
    return {"message": "Email verified successfully"}


@app.post("/auth/login", response_model=schemas.Token)
def login(form_data: schemas.UserCreate, db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.email).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    if not user.is_verified:
        raise HTTPException(status_code=403, detail="Email not verified")
    access_token = auth.create_access_token({"sub": str(user.id)})
    refresh_token = auth.create_refresh_token({"sub": str(user.id)})
    return schemas.Token(access_token=access_token, refresh_token=refresh_token)


@app.post("/auth/refresh", response_model=schemas.Token)
def refresh_token(refresh_token: str):
    try:
        payload = auth.jwt.decode(refresh_token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        if payload.get("scope") != "refresh_token":
            raise HTTPException(status_code=401, detail="Invalid refresh token")
        user_id = payload.get("sub")
        access_token = auth.create_access_token({"sub": str(user_id)})
        new_refresh_token = auth.create_refresh_token({"sub": str(user_id)})
        return schemas.Token(access_token=access_token, refresh_token=new_refresh_token)
    except auth.JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")


# --- CONTACTS (з Rate Limiter) ---
@app.post(
    "/contacts/",
    response_model=schemas.ContactOut,
    status_code=201,
    dependencies=[Depends(RateLimiter(times=3, seconds=60))],  # макс. 3 створення/хв
)
def create_contact(contact_in: schemas.ContactCreate,
                   db: Session = Depends(get_db),
                   current_user: models.User = Depends(auth.get_current_user)):
    return crud.create_contact(db, contact_in, current_user)


@app.get("/contacts/", response_model=List[schemas.ContactOut])
def list_contacts(q: str = Query(None),
                  db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    return crud.get_contacts(db, current_user, q=q)


@app.get("/contacts/{contact_id}", response_model=schemas.ContactOut)
def get_contact(contact_id: int, db: Session = Depends(get_db),
                current_user: models.User = Depends(auth.get_current_user)):
    contact = crud.get_contact(db, contact_id, current_user)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@app.put("/contacts/{contact_id}", response_model=schemas.ContactOut)
def update_contact(contact_id: int, contact_in: schemas.ContactUpdate, db: Session = Depends(get_db)):
    if contact_in.email:
        existing = db.query(models.Contact).filter(
            models.Contact.email == contact_in.email,
            models.Contact.id != contact_id
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Another contact with this email already exists")
    contact = crud.update_contact(db, contact_id, contact_in)
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    return contact


@app.delete("/contacts/{contact_id}", status_code=204)
def delete_contact(contact_id: int, db: Session = Depends(get_db)):
    ok = crud.delete_contact(db, contact_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Contact not found")
    return JSONResponse(status_code=204, content=None)


@app.get("/contacts/birthdays/", response_model=List[schemas.ContactOut])
def upcoming_birthdays(days: int = Query(7, ge=1, le=365), db: Session = Depends(get_db)):
    contacts = crud.get_contacts(db, skip=0, limit=10000)
    results = utils.contacts_within_days(contacts, days)
    return [c for c, nb in results]


# --- Avatar upload ---
@app.post("/users/avatar")
def upload_avatar(file: UploadFile = File(...),
                  db: Session = Depends(get_db),
                  current_user: models.User = Depends(auth.get_current_user)):
    upload_result = cloudinary.uploader.upload(file.file, folder="avatars")
    url = upload_result.get("secure_url")
    current_user.avatar_url = url
    db.commit()
    return {"avatar_url": url}
