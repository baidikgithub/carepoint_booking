from typing import Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ..auth import CurrentUser, DbSession
from ..models import Booking, BookingStatus, Role, Slot, User, ensure_utc, utcnow
from ..schemas import BookingIn, BookingOut, RescheduleIn

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


def _slot_conflict() -> HTTPException:
    return HTTPException(status.HTTP_409_CONFLICT, "This slot has just been booked by someone else")


def get_bookable_slot(db: Session, slot_id: int) -> Slot:
    slot = db.get(Slot, slot_id)
    if slot is None or not slot.active or ensure_utc(slot.starts_at) <= utcnow():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Slot is not available")
    taken = db.scalar(
        select(Booking.id).where(Booking.slot_id == slot.id, Booking.status == BookingStatus.CONFIRMED).limit(1)
    )
    if taken is not None:
        raise _slot_conflict()
    return slot


def ensure_no_overlap(db: Session, user_id: int, slot: Slot, exclude_booking_id: int | None = None) -> None:
    stmt = (
        select(Booking.id)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(
            Booking.user_id == user_id,
            Booking.status == BookingStatus.CONFIRMED,
            Slot.starts_at < slot.ends_at,
            Slot.ends_at > slot.starts_at,
        )
    )
    if exclude_booking_id is not None:
        stmt = stmt.where(Booking.id != exclude_booking_id)
    if db.scalar(stmt.limit(1)) is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "There is already a booking at this time")


def get_changeable_booking(db: Session, booking_id: int, user: User) -> Booking:
    booking = db.get(Booking, booking_id)
    # 404 (not 403) for other people's bookings so IDs cannot be probed.
    if booking is None or (booking.user_id != user.id and user.role != Role.ADMIN):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Booking not found")
    if booking.status != BookingStatus.CONFIRMED:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Booking is already cancelled")
    if ensure_utc(booking.slot.starts_at) <= utcnow():
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Past appointments cannot be changed")
    return booking


def commit_or_conflict(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _slot_conflict() from None


@router.post("", status_code=status.HTTP_201_CREATED, response_model=BookingOut)
def create_booking(data: BookingIn, user: CurrentUser, db: DbSession):
    slot = get_bookable_slot(db, data.slot_id)
    ensure_no_overlap(db, user.id, slot)
    booking = Booking(user_id=user.id, slot_id=slot.id, notes=data.notes, status=BookingStatus.CONFIRMED)
    db.add(booking)
    commit_or_conflict(db)
    db.refresh(booking)
    return booking


@router.get("/mine", response_model=list[BookingOut])
def my_bookings(user: CurrentUser, db: DbSession, status_filter: Literal["confirmed", "cancelled"] | None = Query(None, alias="status")):
    stmt = (
        select(Booking)
        .join(Slot, Booking.slot_id == Slot.id)
        .where(Booking.user_id == user.id)
        .order_by(Slot.starts_at.desc())
    )
    if status_filter:
        stmt = stmt.where(Booking.status == status_filter)
    return db.scalars(stmt).unique().all()


@router.patch("/{booking_id}/reschedule", response_model=BookingOut)
def reschedule_booking(booking_id: int, data: RescheduleIn, user: CurrentUser, db: DbSession):
    booking = get_changeable_booking(db, booking_id, user)
    if data.slot_id == booking.slot_id:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Booking is already in this slot")
    new_slot = get_bookable_slot(db, data.slot_id)
    ensure_no_overlap(db, booking.user_id, new_slot, exclude_booking_id=booking.id)
    booking.slot_id = new_slot.id
    commit_or_conflict(db)
    db.refresh(booking)
    return booking


@router.patch("/{booking_id}/cancel", response_model=BookingOut)
def cancel_booking(booking_id: int, user: CurrentUser, db: DbSession):
    booking = get_changeable_booking(db, booking_id, user)
    booking.status = BookingStatus.CANCELLED
    booking.cancelled_at = utcnow()
    db.commit()
    db.refresh(booking)
    return booking
