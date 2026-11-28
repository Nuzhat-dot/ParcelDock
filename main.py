
from contextlib import asynccontextmanager
from datetime import datetime, timezone

from fastapi import FastAPI, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlmodel import Session, select

from database import create_db_and_tables, get_session
from models import User, Parcel, ParcelEvent


# Create database tables when the application starts
@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield


app = FastAPI(lifespan=lifespan)


# Request models
class UserCreate(BaseModel):
    name: str
    email: str


class ParcelCreate(BaseModel):
    tracking_number: str
    courier: str
    description: str
    recipient_id: int


class StatusUpdate(BaseModel):
    status: str
    actor_id: int
    note: str | None = None


# Status workflow: each status may only move to the next one
STATUS_ORDER = ["registered", "in_transit", "ready", "collected"]
NEXT_STATUS = {
    "registered": "in_transit",
    "in_transit": "ready",
    "ready": "collected",
}


# Error responses shown in /docs
class ErrorMessage(BaseModel):
    detail: str


def errors(**codes: str) -> dict:
    """Build a responses dict, e.g. errors(e404="Parcel not found")."""
    return {
        int(code[1:]): {"model": ErrorMessage, "description": text}
        for code, text in codes.items()
    }


# E1: Create a user
@app.post(
    "/users",
    response_model=User,
    status_code=201,
    responses=errors(e409="Email already exists"),
)
def create_user(
    data: UserCreate,
    session: Session = Depends(get_session)
):
    # Check duplicate email
    existing_user = session.exec(
        select(User).where(User.email == data.email)
    ).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already exists"
        )

    user = User(
        name=data.name,
        email=data.email
    )

    session.add(user)
    session.commit()
    session.refresh(user)

    return user


# E2: Create a parcel
@app.post(
    "/parcels",
    response_model=Parcel,
    status_code=201,
    responses=errors(
        e400="Required fields cannot be blank",
        e404="Recipient not found",
        e409="Tracking number already exists",
    ),
)
def create_parcel(
    data: ParcelCreate,
    session: Session = Depends(get_session)
):
    # Check whether recipient exists
    recipient = session.get(User, data.recipient_id)

    if not recipient:
        raise HTTPException(
            status_code=404,
            detail="Recipient not found"
        )

    # Check required fields
    if (
        not data.tracking_number.strip()
        or not data.courier.strip()
        or not data.description.strip()
    ):
        raise HTTPException(
            status_code=400,
            detail="Required fields cannot be blank"
        )

    # Check duplicate tracking number
    existing_parcel = session.exec(
        select(Parcel).where(
            Parcel.tracking_number == data.tracking_number
        )
    ).first()

    if existing_parcel:
        raise HTTPException(
            status_code=409,
            detail="Tracking number already exists"
        )

    # Create parcel
    parcel = Parcel(
        tracking_number=data.tracking_number,
        courier=data.courier,
        description=data.description,
        recipient_id=data.recipient_id,
        status="registered"
    )

    session.add(parcel)
    session.commit()
    session.refresh(parcel)

    return parcel


# E3: Get all parcels (optional ?status= filter)
@app.get(
    "/parcels",
    response_model=list[Parcel],
    responses=errors(e400="Invalid status filter"),
)
def list_parcels(
    status: str | None = Query(default=None),
    session: Session = Depends(get_session)
):
    query = select(Parcel)

    if status is not None:
        if status not in STATUS_ORDER:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid status. Use one of: {', '.join(STATUS_ORDER)}"
            )
        query = query.where(Parcel.status == status)

    return session.exec(query).all()


# E3: Get a parcel by ID
@app.get(
    "/parcels/{parcel_id}",
    response_model=Parcel,
    responses=errors(e404="Parcel not found"),
)
def get_parcel(
    parcel_id: int,
    session: Session = Depends(get_session)
):
    parcel = session.get(Parcel, parcel_id)

    if not parcel:
        raise HTTPException(
            status_code=404,
            detail="Parcel not found"
        )

    return parcel


# E4: Update a parcel
@app.put(
    "/parcels/{parcel_id}",
    response_model=Parcel,
    responses=errors(
        e400="Required fields cannot be blank",
        e404="Parcel or recipient not found",
        e409="Tracking number already exists",
    ),
)
def update_parcel(
    parcel_id: int,
    data: ParcelCreate,
    session: Session = Depends(get_session)
):
    parcel = session.get(Parcel, parcel_id)

    if not parcel:
        raise HTTPException(
            status_code=404,
            detail="Parcel not found"
        )

    # Check required fields
    if (
        not data.tracking_number.strip()
        or not data.courier.strip()
        or not data.description.strip()
    ):
        raise HTTPException(
            status_code=400,
            detail="Required fields cannot be blank"
        )

    # Check whether new recipient exists
    recipient = session.get(User, data.recipient_id)

    if not recipient:
        raise HTTPException(
            status_code=404,
            detail="Recipient not found"
        )

    # Check whether another parcel uses this tracking number
    existing_parcel = session.exec(
        select(Parcel).where(
            Parcel.tracking_number == data.tracking_number
        )
    ).first()

    if existing_parcel and existing_parcel.id != parcel_id:
        raise HTTPException(
            status_code=409,
            detail="Tracking number already exists"
        )

    # Update allowed fields only
    parcel.tracking_number = data.tracking_number
    parcel.courier = data.courier
    parcel.description = data.description
    parcel.recipient_id = data.recipient_id
    parcel.updated_at = datetime.now(timezone.utc)

    session.add(parcel)
    session.commit()
    session.refresh(parcel)

    return parcel


# E5: Delete a parcel
@app.delete(
    "/parcels/{parcel_id}",
    responses=errors(
        e404="Parcel not found",
        e409="Parcel is collected or has event history",
    ),
)
def delete_parcel(
    parcel_id: int,
    session: Session = Depends(get_session)
):
    parcel = session.get(Parcel, parcel_id)

    if not parcel:
        raise HTTPException(
            status_code=404,
            detail="Parcel not found"
        )

    # Do not delete collected parcels
    if parcel.status == "collected":
        raise HTTPException(
            status_code=409,
            detail="Collected parcels cannot be deleted"
        )

    # Check whether parcel has event history
    event = session.exec(
        select(ParcelEvent).where(
            ParcelEvent.parcel_id == parcel_id
        )
    ).first()

    if event:
        raise HTTPException(
            status_code=409,
            detail="Parcel with event history cannot be deleted"
        )

    session.delete(parcel)
    session.commit()

    return {"message": "Parcel deleted"}


# G1 + G2: Change a parcel's status and record the event
@app.post(
    "/parcels/{parcel_id}/status",
    response_model=Parcel,
    responses=errors(
        e400="Invalid status",
        e404="Parcel or actor not found",
        e409="Skipped or backward status change",
        e500="Could not update status",
    ),
)
def update_parcel_status(
    parcel_id: int,
    data: StatusUpdate,
    session: Session = Depends(get_session)
):
    parcel = session.get(Parcel, parcel_id)

    if not parcel:
        raise HTTPException(
            status_code=404,
            detail="Parcel not found"
        )

    # Check the requested status is a known one
    if data.status not in STATUS_ORDER:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Use one of: {', '.join(STATUS_ORDER)}"
        )

    # Check the actor (staff ID) exists
    actor = session.get(User, data.actor_id)

    if not actor:
        raise HTTPException(
            status_code=404,
            detail="Actor not found"
        )

    # Allow only the next step: no skipping, no going backwards
    allowed = NEXT_STATUS.get(parcel.status)

    if data.status != allowed:
        if allowed is None:
            detail = f"Parcel is already '{parcel.status}'; no further changes allowed"
        else:
            detail = (
                f"Cannot change status from '{parcel.status}' to "
                f"'{data.status}'. Next allowed status is '{allowed}'"
            )
        raise HTTPException(status_code=409, detail=detail)

    old_status = parcel.status

    # Update the parcel and write the event in the same transaction
    parcel.status = data.status
    parcel.updated_at = datetime.now(timezone.utc)

    event = ParcelEvent(
        parcel_id=parcel.id,
        actor_id=data.actor_id,
        event_type="status_change",
        note=data.note or f"Status changed from {old_status} to {data.status}"
    )

    try:
        session.add(parcel)
        session.add(event)
        session.commit()
    except Exception:
        # Either both are saved or neither is
        session.rollback()
        raise HTTPException(
            status_code=500,
            detail="Could not update status"
        )

    session.refresh(parcel)

    return parcel


# G3: Get a parcel's event history (read-only)
@app.get(
    "/parcels/{parcel_id}/events",
    response_model=list[ParcelEvent],
    responses=errors(e404="Parcel not found"),
)
def list_parcel_events(
    parcel_id: int,
    session: Session = Depends(get_session)
):
    parcel = session.get(Parcel, parcel_id)

    if not parcel:
        raise HTTPException(
            status_code=404,
            detail="Parcel not found"
        )

    events = session.exec(
        select(ParcelEvent)
        .where(ParcelEvent.parcel_id == parcel_id)
        .order_by(ParcelEvent.created_at, ParcelEvent.id)
    ).all()

    return events
