import os
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from auth import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)
from database import create_db_and_tables, get_session
from models import Parcel, User
from schemas import (
    ParcelCreate,
    ParcelStatusUpdate,
    ParcelUpdate,
    Token,
    UserCreate,
    UserPublic,
)


DEFAULT_ROLE = os.environ["DEFAULT_ROLE"]

if DEFAULT_ROLE != "student":
    raise ValueError("Set DEFAULT_ROLE=student in .env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)


@app.post("/register", response_model=UserPublic, status_code=201)
def register(data: UserCreate, session: Session = Depends(get_session)):
    user = User(
        email=data.email.strip().lower(),
        password_hash=hash_password(data.password),
        role=DEFAULT_ROLE,
    )

    session.add(user)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Email already registered")

    session.refresh(user)
    return user


@app.post("/login", response_model=Token)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    session: Session = Depends(get_session),
):
    email = form.username.strip().lower()
    user = session.exec(select(User).where(User.email == email)).first()

    if user is None or not verify_password(form.password, user.password_hash):
        raise HTTPException(
            401,
            "Invalid credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return {
        "access_token": create_access_token(user.id),
        "token_type": "bearer",
    }


@app.get("/me", response_model=UserPublic)
def read_profile(current_user: User = Depends(get_current_user)):
    return current_user


# Task A3: Create and list parcels.

@app.post("/parcels", response_model=Parcel, status_code=201)
def create_parcel(
    data: ParcelCreate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if current_user.role != "staff":
        raise HTTPException(403, "Staff only")

    recipient = session.get(User, data.recipient_id)
    if recipient is None or recipient.role != "student":
        raise HTTPException(404, "Student recipient not found")

    record = Parcel(**data.model_dump())
    session.add(record)

    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(409, "Tracking number already used")

    session.refresh(record)
    return record


@app.get("/parcels", response_model=list[Parcel])
def list_parcels(
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if current_user.role == "staff":
        return session.exec(select(Parcel)).all()

    if current_user.role == "student":
        return session.exec(
            select(Parcel).where(Parcel.recipient_id == current_user.id)
        ).all()

    raise HTTPException(403, "Forbidden")


# Task B1: View an individual parcel.

@app.get("/parcels/{parcel_id}", response_model=Parcel)
def read_parcel(
    parcel_id: int,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    record = session.get(Parcel, parcel_id)
    if record is None:
        raise HTTPException(404, "Parcel not found")

    if current_user.role == "staff":
        return record

    if current_user.role == "student" and record.recipient_id == current_user.id:
        return record

    raise HTTPException(403, "Forbidden")


# Task B2: Edit parcel details.

@app.put("/parcels/{parcel_id}", response_model=Parcel)
def update_parcel(
    parcel_id: int,
    data: ParcelUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if current_user.role != "staff":
        raise HTTPException(403, "Staff only")

    record = session.get(Parcel, parcel_id)
    if record is None:
        raise HTTPException(404, "Parcel not found")

    record.courier = data.courier
    record.description = data.description

    session.add(record)
    session.commit()
    session.refresh(record)
    return record


# Task B3: Change parcel status.

@app.post("/parcels/{parcel_id}/status", response_model=Parcel)
def update_status(
    parcel_id: int,
    data: ParcelStatusUpdate,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_session),
):
    if current_user.role != "staff":
        raise HTTPException(403, "Staff only")

    record = session.get(Parcel, parcel_id)
    if record is None:
        raise HTTPException(404, "Parcel not found")

    record.status = data.status

    session.add(record)
    session.commit()
    session.refresh(record)
    return record