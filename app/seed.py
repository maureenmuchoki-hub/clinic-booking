from datetime import time
from sqlalchemy import select
from .database import SessionLocal
from .models import Doctor, WorkingHours

DOCTORS = [("Dr. Achieng", 9, 17), ("Dr. Kamau", 8, 16), ("Dr. Mutua", 10, 18),
           ("Dr. Njeri", 9, 13), ("Dr. Otieno", 13, 17)]


def seed():
    """Add any missing doctors and hours. Safe to run on every startup."""
    with SessionLocal() as db:
        for name, start, end in DOCTORS:
            doctor = db.scalar(select(Doctor).where(Doctor.name == name))
            if not doctor:
                doctor = Doctor(name=name)
                db.add(doctor)
                db.flush()
            for day in range(7):  # every day, including weekends
                if not db.get(WorkingHours, (doctor.id, day)):
                    db.add(WorkingHours(doctor_id=doctor.id, weekday=day,
                                        start=time(start), end=time(end)))
        db.commit()