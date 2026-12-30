from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Appointment, Doctor, Patient
from ..schemas import AppointmentOut, BookIn, CancelIn, RescheduleIn
from ..slots import now, to_utc, validate_slot

CHANGE_NOTICE = timedelta(minutes=10)

router = APIRouter(prefix="/appointments", tags=["appointments"],
                   responses={404: {"description": "Not found"},
                              409: {"description": "Conflict with current state"}})


def save(db: Session):
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "That slot is already booked")


def get_active(db: Session, appointment_id: int) -> Appointment:
    # Row lock (PostgreSQL) so a cancel and a reschedule cannot interleave
    appt = db.get(Appointment, appointment_id, with_for_update=True)
    if not appt:
        raise HTTPException(404, "Appointment not found")
    if appt.status == "cancelled":
        raise HTTPException(409, "Appointment is already cancelled")
    if appt.starts_at <= to_utc(now()):
        raise HTTPException(409, "Past appointments cannot be changed")
    return appt


def require_notice(appt: Appointment):
    if appt.starts_at - to_utc(now()) < CHANGE_NOTICE:
        raise HTTPException(409, "Changes need at least 10 minutes notice")


@router.post("", status_code=201, response_model=AppointmentOut)
def book(body: BookIn, db: Session = Depends(get_db)):
    if not db.get(Doctor, body.doctor_id):
        raise HTTPException(404, "Doctor not found")
    if not db.get(Patient, body.patient_id):
        raise HTTPException(404, "Patient not found")
    starts_at = validate_slot(db, body.doctor_id, body.starts_at)
    appt = Appointment(doctor_id=body.doctor_id, patient_id=body.patient_id, starts_at=starts_at)
    db.add(appt)
    save(db)
    return appt


@router.patch("/{appointment_id}/cancel", response_model=AppointmentOut)
def cancel(appointment_id: int, body: CancelIn, db: Session = Depends(get_db)):
    appt = get_active(db, appointment_id)
    require_notice(appt)
    appt.status, appt.cancel_reason = "cancelled", body.reason
    save(db)
    return appt


@router.patch("/{appointment_id}/reschedule", response_model=AppointmentOut)
def reschedule(appointment_id: int, body: RescheduleIn, db: Session = Depends(get_db)):
    appt = get_active(db, appointment_id)
    require_notice(appt)
    starts_at = validate_slot(db, appt.doctor_id, body.starts_at)
    if starts_at == appt.starts_at:
        raise HTTPException(409, "Appointment is already in that slot")
    appt.starts_at = starts_at
    save(db)  # one transaction: old slot freed only if the new one is taken successfully
    return appt