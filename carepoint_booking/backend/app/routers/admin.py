from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select

from ..auth import AdminUser, DbSession, require_admin
from ..models import Booking, BookingStatus, Slot, utcnow
from ..schemas import BookingOut, SlotIn, SlotOut

router = APIRouter(prefix="/api/admin", tags=["admin"], dependencies=[Depends(require_admin)])


def _booked_slot_ids(db: DbSession) -> set[int]:
    return set(db.scalars(select(Booking.slot_id).where(Booking.status == BookingStatus.CONFIRMED)))


def _slot_out(slot: Slot, booked_ids: set[int]) -> SlotOut:
    return SlotOut.model_validate(slot).model_copy(update={"booked": slot.id in booked_ids})


def _get_slot(db: DbSession, slot_id: int) -> Slot:
    slot = db.get(Slot, slot_id)
    if slot is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot not found")
    return slot


@router.post("/slots", status_code=status.HTTP_201_CREATED, response_model=SlotOut)
def create_slot(data: SlotIn, admin: AdminUser, db: DbSession):
    slot = Slot(starts_at=data.starts_at, ends_at=data.ends_at, service_name=data.service_name, created_by=admin.id)
    db.add(slot)
    db.commit()
    db.refresh(slot)
    return slot


@router.get("/slots", response_model=list[SlotOut])
def list_slots(db: DbSession, upcoming_only: bool = False):
    stmt = select(Slot).order_by(Slot.starts_at)
    if upcoming_only:
        stmt = stmt.where(Slot.starts_at > utcnow())
    booked = _booked_slot_ids(db)
    return [_slot_out(s, booked) for s in db.scalars(stmt)]


@router.delete("/slots/{slot_id}", response_model=SlotOut, summary="Deactivate a slot")
def deactivate_slot(slot_id: int, db: DbSession):
    slot = _get_slot(db, slot_id)
    booked = _booked_slot_ids(db)
    if slot.id in booked:
        raise HTTPException(status.HTTP_409_CONFLICT, "Slot has a confirmed booking; cancel the booking first")
    slot.active = False
    db.commit()
    db.refresh(slot)
    return _slot_out(slot, booked)


@router.patch("/slots/{slot_id}/activate", response_model=SlotOut, summary="Re-activate a slot")
def activate_slot(slot_id: int, db: DbSession):
    slot = _get_slot(db, slot_id)
    slot.active = True
    db.commit()
    db.refresh(slot)
    return _slot_out(slot, _booked_slot_ids(db))


@router.get("/bookings", response_model=list[BookingOut])
def list_bookings(db: DbSession, status_filter: Literal["confirmed", "cancelled"] | None = Query(None, alias="status")):
    stmt = select(Booking).join(Slot, Booking.slot_id == Slot.id).order_by(Slot.starts_at.desc())
    if status_filter:
        stmt = stmt.where(Booking.status == status_filter)
    return db.scalars(stmt).unique().all()
