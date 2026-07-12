from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


AppointmentStatus = Literal[
    "scheduled",
    "completed",
    "cancelled",
    "no_show",
]


class AppointmentCreate(BaseModel):
    patient_id: int = Field(gt=0)
    doctor_id: int = Field(gt=0)
    appointment_time: datetime
    reason: str = Field(min_length=1, max_length=255)
    notes: str | None = None


class AppointmentUpdate(BaseModel):
    doctor_id: int | None = Field(default=None, gt=0)
    appointment_time: datetime | None = None
    reason: str | None = Field(
        default=None,
        min_length=1,
        max_length=255,
    )
    status: AppointmentStatus | None = None
    notes: str | None = None


class AppointmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    patient_id: int
    doctor_id: int
    appointment_time: datetime
    reason: str
    status: str
    notes: str | None
    created_at: datetime