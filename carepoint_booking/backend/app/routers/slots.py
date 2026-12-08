from fastapi import APIRouter, Query
from sqlalchemy import select

from ..auth import DbSession
from ..models import Booking, BookingStatus, Slot, utcnow
from ..schemas import SlotOut

router = APIRouter(prefix="/api/slots", tags=["slots"])


def has_confirmed_booking():
    """Correlated EXISTS: true when the slot already has a confirmed booking."""
    return (
        select(Booking.id)
        .where(Booking.slot_id == Slot.id, Booking.status == BookingStatus.CONFIRMED)
        .exists()
    )


@router.get("", response_model=list[SlotOut])
def list_available_slots(db: DbSession, service: str | None = Query(None, max_length=120)):
    """Future, active slots that are not booked yet."""
    stmt = (
        select(Slot)
        .where(Slot.active.is_(True), Slot.starts_at > utcnow(), ~has_confirmed_booking())
        .order_by(Slot.starts_at)
    )
    if service and service.strip():
        stmt = stmt.where(Slot.service_name.icontains(service.strip(), autoescape=True))
    return db.scalars(stmt).all()
