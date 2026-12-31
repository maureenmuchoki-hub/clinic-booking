from datetime import date
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from ..database import get_db
from ..models import Appointment, Doctor, Patient
from ..schemas import AppointmentOut, DoctorOut, PatientIn, PatientOut
from ..slots import MIN_NOTICE, day_slots, now, to_utc

router = APIRouter()


@router.get("/doctors", response_model=list[DoctorOut])
def doctors(db: Session = Depends(get_db)):
    return db.scalars(select(Doctor).order_by(Doctor.id)).all()


@router.get("/doctors/{doctor_id}/availability")
def availability(doctor_id: int, date: date, db: Session = Depends(get_db)):
    if not db.get(Doctor, doctor_id):
        raise HTTPException(404, "Doctor not found")
    slots = day_slots(db, doctor_id, date)
    taken = set()
    if slots:
        taken = set(db.scalars(select(Appointment.starts_at).where(
            Appointment.doctor_id == doctor_id,
            Appointment.status == "booked",
            Appointment.starts_at.between(to_utc(slots[0]), to_utc(slots[-1])))))
    earliest = now() + MIN_NOTICE
    free = [s.isoformat() for s in slots if s >= earliest and to_utc(s) not in taken]
    return {"doctor_id": doctor_id, "date": date, "available_slots": free}


@router.post("/patients", status_code=201, response_model=PatientOut,
             responses={409: {"description": "Phone number already registered"}})  # NEW
def create_patient(body: PatientIn, db: Session = Depends(get_db)):
    patient = Patient(**body.model_dump())
    db.add(patient)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "A patient with that phone number already exists")
    return patient


@router.get("/patients/{patient_id}/appointments", response_model=list[AppointmentOut])
def upcoming(patient_id: int, db: Session = Depends(get_db)):
    if not db.get(Patient, patient_id):
        raise HTTPException(404, "Patient not found")
    return db.scalars(select(Appointment).where(
        Appointment.patient_id == patient_id,
        Appointment.status == "booked",
        Appointment.starts_at > to_utc(now()),
    ).order_by(Appointment.starts_at)).all()