from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field, field_serializer
from .slots import CLINIC_TZ


class PatientIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    phone: str = Field(min_length=7, max_length=20)


class PatientOut(PatientIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class DoctorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str


class BookIn(BaseModel):
    doctor_id: int
    patient_id: int
    starts_at: datetime


class CancelIn(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    reason: str = Field(min_length=1, max_length=500)


class RescheduleIn(BaseModel):
    starts_at: datetime


class AppointmentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    doctor_id: int
    patient_id: int
    starts_at: datetime
    status: str
    cancel_reason: str | None

    @field_serializer("starts_at")
    def to_clinic_time(self, value: datetime) -> str:
        return value.replace(tzinfo=timezone.utc).astimezone(CLINIC_TZ).isoformat()
