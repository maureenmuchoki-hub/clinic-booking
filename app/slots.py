"""Booking rules: slot generation and validation."""
from datetime import date, datetime, time, timedelta, timezone  # NEW: added time
from zoneinfo import ZoneInfo
from fastapi import HTTPException
from sqlalchemy.orm import Session
from .models import WorkingHours

CLINIC_TZ = ZoneInfo("Africa/Nairobi")
SLOT = timedelta(minutes=30)
MIN_NOTICE = timedelta(hours=1)
LUNCH_START, LUNCH_END = time(13), time(14)  # NEW


def now() -> datetime:
    return datetime.now(CLINIC_TZ)


def to_utc(value: datetime) -> datetime:
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def day_slots(db: Session, doctor_id: int, day: date) -> list[datetime]:
    hours = db.get(WorkingHours, (doctor_id, day.weekday()))
    if not hours:
        return []
    current = datetime.combine(day, hours.start, CLINIC_TZ)
    end = datetime.combine(day, hours.end, CLINIC_TZ)
    slots = []
    while current + SLOT <= end:
        if not LUNCH_START <= current.time() < LUNCH_END:  # NEW: skip lunch
            slots.append(current)
        current += SLOT
    return slots


def validate_slot(db: Session, doctor_id: int, starts_at: datetime) -> datetime:
    """Return the slot as naive UTC, or raise 422. 'Taken' is checked by the database."""
    # A time without an offset is read as clinic time
    local = (starts_at.replace(tzinfo=CLINIC_TZ) if starts_at.tzinfo is None
             else starts_at.astimezone(CLINIC_TZ))
    if local <= now():
        raise HTTPException(422, "Appointment time is in the past")
    if local < now() + MIN_NOTICE:
        raise HTTPException(422, "Appointments need at least 1 hour notice")
    if local not in day_slots(db, doctor_id, local.date()):
        raise HTTPException(422, "Not a valid 30-minute slot within the doctor's working hours")
    return to_utc(local)