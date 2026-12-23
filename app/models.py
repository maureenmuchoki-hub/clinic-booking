from datetime import datetime, time
from sqlalchemy import ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column
from .database import Base


class Doctor(Base):
    __tablename__ = "doctors"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))


class WorkingHours(Base):
    """One shift per doctor per weekday (0 = Monday), in clinic local time."""
    __tablename__ = "working_hours"
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"), primary_key=True)
    weekday: Mapped[int] = mapped_column(primary_key=True)
    start: Mapped[time]
    end: Mapped[time]


class Patient(Base):
    __tablename__ = "patients"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    phone: Mapped[str] = mapped_column(String(20), unique=True)


class Appointment(Base):
    __tablename__ = "appointments"
    id: Mapped[int] = mapped_column(primary_key=True)
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"), index=True)
    starts_at: Mapped[datetime]  # naive UTC
    status: Mapped[str] = mapped_column(String(10), default="booked")
    cancel_reason: Mapped[str | None] = mapped_column(String(500))

    # The database itself forbids double booking. Cancelled rows are ignored.
    __table_args__ = (
        Index("uq_active_slot", "doctor_id", "starts_at", unique=True,
              sqlite_where=text("status = 'booked'"),
              postgresql_where=text("status = 'booked'")),
    )
