from sqlalchemy.orm import Session
from typing import List, Optional
from sqlalchemy import or_
from app import models, schemas

def create_contact(db: Session, contact_in: schemas.ContactCreate, user: models.User) -> models.Contact:
    contact = models.Contact(**contact_in.dict(), user_id=user.id)
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

def get_contact(db: Session, contact_id: int, user: models.User) -> Optional[models.Contact]:
    return db.query(models.Contact).filter(models.Contact.id == contact_id, models.Contact.user_id == user.id).first()

def get_contacts(db: Session, user: models.User, q: Optional[str] = None, skip: int = 0, limit: int = 100) -> List[models.Contact]:
    query = db.query(models.Contact).filter(models.Contact.user_id == user.id)
    if q:
        q_like = f"%{q}%"
        query = query.filter(
            or_(
                models.Contact.first_name.ilike(q_like),
                models.Contact.last_name.ilike(q_like),
                models.Contact.email.ilike(q_like),
            )
        )
    return query.offset(skip).limit(limit).all()

def update_contact(db: Session, contact_id: int, contact_in: schemas.ContactUpdate, user: models.User) -> Optional[models.Contact]:
    contact = get_contact(db, contact_id, user)
    if not contact:
        return None
    for field, value in contact_in.dict(exclude_unset=True).items():
        setattr(contact, field, value)
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact

def delete_contact(db: Session, contact_id: int, user: models.User) -> bool:
    contact = get_contact(db, contact_id, user)
    if not contact:
        return False
    db.delete(contact)
    db.commit()
    return True

def search_contacts(db: Session, q: str, user: models.User, skip: int = 0, limit: int = 100):
    q_like = f"%{q}%"
    return (
        db.query(models.Contact)
        .filter(models.Contact.user_id == user.id)
        .filter(
            or_(
                models.Contact.first_name.ilike(q_like),
                models.Contact.last_name.ilike(q_like),
                models.Contact.email.ilike(q_like),
            )
        )
        .offset(skip)
        .limit(limit)
        .all()
    )
