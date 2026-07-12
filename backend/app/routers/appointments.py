from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.appointment import Appointment
from app.models.doctor import Doctor
from app.models.patient import Patient
from app.schemas.appointment import (
    AppointmentCreate,
    AppointmentResponse,
    AppointmentUpdate,
)

router = APIRouter(
    prefix="/appointments",
    tags=["Appointments"],
)


def check_doctor_conflict(
    db: Session,
    doctor_id: int,
    appointment_time,
    excluded_appointment_id: int | None = None,
):
    start_time = appointment_time - timedelta(minutes=29)
    end_time = appointment_time + timedelta(minutes=29)

    statement = select(Appointment).where(
        and_(
            Appointment.doctor_id == doctor_id,
            Appointment.status == "scheduled",
            Appointment.appointment_time >= start_time,
            Appointment.appointment_time <= end_time,
        )
    )

    if excluded_appointment_id is not None:
        statement = statement.where(
            Appointment.id != excluded_appointment_id
        )

    return db.scalar(statement)


@router.post(
    "/",
    response_model=AppointmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_appointment(
    appointment_data: AppointmentCreate,
    db: Session = Depends(get_db),
):
    patient = db.get(Patient, appointment_data.patient_id)

    if patient is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found.",
        )

    doctor = db.get(Doctor, appointment_data.doctor_id)

    if doctor is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found.",
        )

    conflict = check_doctor_conflict(
        db=db,
        doctor_id=appointment_data.doctor_id,
        appointment_time=appointment_data.appointment_time,
    )

    if conflict is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The doctor already has an appointment near that time.",
        )

    appointment = Appointment(
        **appointment_data.model_dump(),
        status="scheduled",
    )

    db.add(appointment)
    db.commit()
    db.refresh(appointment)

    return appointment


@router.get(
    "/",
    response_model=list[AppointmentResponse],
)
def get_appointments(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    patient_id: int | None = Query(default=None, gt=0),
    doctor_id: int | None = Query(default=None, gt=0),
    appointment_status: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    statement = select(Appointment).order_by(
        Appointment.appointment_time
    )

    if patient_id is not None:
        statement = statement.where(
            Appointment.patient_id == patient_id
        )

    if doctor_id is not None:
        statement = statement.where(
            Appointment.doctor_id == doctor_id
        )

    if appointment_status is not None:
        statement = statement.where(
            Appointment.status == appointment_status
        )

    statement = statement.offset(skip).limit(limit)

    return db.scalars(statement).all()


@router.get(
    "/{appointment_id}",
    response_model=AppointmentResponse,
)
def get_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
):
    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    return appointment


@router.patch(
    "/{appointment_id}",
    response_model=AppointmentResponse,
)
def update_appointment(
    appointment_id: int,
    appointment_data: AppointmentUpdate,
    db: Session = Depends(get_db),
):
    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    changes = appointment_data.model_dump(exclude_unset=True)

    new_doctor_id = changes.get(
        "doctor_id",
        appointment.doctor_id,
    )

    new_time = changes.get(
        "appointment_time",
        appointment.appointment_time,
    )

    if "doctor_id" in changes:
        doctor = db.get(Doctor, new_doctor_id)

        if doctor is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Doctor not found.",
            )

    scheduling_changed = (
        "doctor_id" in changes
        or "appointment_time" in changes
    )

    if scheduling_changed:
        conflict = check_doctor_conflict(
            db=db,
            doctor_id=new_doctor_id,
            appointment_time=new_time,
            excluded_appointment_id=appointment.id,
        )

        if conflict is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="The doctor already has an appointment near that time.",
            )

    for field, value in changes.items():
        setattr(appointment, field, value)

    db.commit()
    db.refresh(appointment)

    return appointment


@router.delete(
    "/{appointment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_appointment(
    appointment_id: int,
    db: Session = Depends(get_db),
):
    appointment = db.get(Appointment, appointment_id)

    if appointment is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Appointment not found.",
        )

    db.delete(appointment)
    db.commit()