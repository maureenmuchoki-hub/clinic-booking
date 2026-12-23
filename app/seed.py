from datetime import time
from sqlalchemy import select
from .database import SessionLocal
from .models import Doctor, WorkingHours

DOCTORS = [("Dr. Achieng", 9, 17), ("Dr. Kamau", 8, 16), ("Dr. Mutua", 10, 18),
           ("Dr. Njeri", 9, 13), ("Dr. Otieno", 13, 17)]


def seed():
    with SessionLocal() as db:
        if db.scalar(select(Doctor).limit(1)):
            return
        for name, start, end in DOCTORS:
            doctor = Doctor(name=name)
            db.add(doctor)
            db.flush()
            db.add_all(WorkingHours(doctor_id=doctor.id, weekday=d, start=time(start), end=time(end))
                       for d in range(5))
        db.commit()
