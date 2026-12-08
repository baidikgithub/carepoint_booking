from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, EmailStr, Field, field_validator, model_validator

from .config import settings
from .models import ensure_utc, utcnow

UtcDatetime = Annotated[datetime, AfterValidator(ensure_utc)]


def _strip(value):
    return value.strip() if isinstance(value, str) else value


# ---------- Auth ----------

class RegisterIn(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=10, max_length=72)

    _strip_name = field_validator("name", mode="before")(_strip)

    @field_validator("password")
    @classmethod
    def _password_strength(cls, value: str) -> str:
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        if not any(c.isalpha() for c in value) or not any(c.isdigit() for c in value):
            raise ValueError("Password must contain at least one letter and one number")
        return value


class LoginIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=72)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str


class TokenOut(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: UserOut


# ---------- Slots ----------

class SlotIn(BaseModel):
    service_name: str = Field(min_length=2, max_length=120)
    starts_at: datetime
    ends_at: datetime

    @field_validator("service_name", mode="before")
    @classmethod
    def _known_service(cls, value):
        """Must be one of the SERVICES configured in .env; normalised to its configured spelling."""
        if not isinstance(value, str):
            return value
        wanted = " ".join(value.split()).lower()
        for name in settings.service_list:
            if name.lower() == wanted:
                return name
        raise ValueError(f"Unknown service. Choose one of: {', '.join(settings.service_list)}")

    @field_validator("starts_at", "ends_at")
    @classmethod
    def _timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("Must include a timezone offset, e.g. 2026-01-01T09:00:00Z")
        return ensure_utc(value)

    @model_validator(mode="after")
    def _valid_range(self):
        if self.ends_at <= self.starts_at:
            raise ValueError("End time must be after start time")
        if self.starts_at <= utcnow():
            raise ValueError("Start time must be in the future")
        return self


class SlotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    service_name: str
    starts_at: UtcDatetime
    ends_at: UtcDatetime
    active: bool
    booked: bool = False


# ---------- Bookings ----------

class BookingIn(BaseModel):
    slot_id: int = Field(gt=0)
    notes: str | None = Field(default=None, max_length=1000)

    @field_validator("notes", mode="before")
    @classmethod
    def _blank_to_none(cls, value):
        value = _strip(value)
        return value or None


class RescheduleIn(BaseModel):
    slot_id: int = Field(gt=0)


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    status: str
    notes: str | None
    created_at: UtcDatetime
    cancelled_at: UtcDatetime | None
    slot: SlotOut
    customer: CustomerOut
