from fastapi import FastAPI

from app.database import Base, engine
from app.models import Appointment, Doctor, Patient
from app.routers import appointments, doctors, patients

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Hospital Management System API",
    description="API for managing hospital operations.",
    version="1.0.0",
)

app.include_router(patients.router)
app.include_router(doctors.router)
app.include_router(appointments.router)


@app.get("/", tags=["Health"])
def home():
    return {
        "message": "Hospital Management System API is running"
    }


@app.get("/health", tags=["Health"])
def health_check():
    return {"status": "healthy"}